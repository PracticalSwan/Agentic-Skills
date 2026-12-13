#!/usr/bin/env node
'use strict';

/**
 * List likely VS Code Copilot and Claude Code custom-agent files.
 *
 * Usage: node agent-finder.js [additional-root ...]
 * Run from a workspace root to inspect workspace and user-level defaults.
 * This dependency-free helper reads only simple YAML scalar frontmatter; it is
 * an inventory aid, not a YAML validator or a client's invocation authority.
 */

const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const SKIPPED_DIRECTORIES = new Set(['.git', 'build', 'dist', 'node_modules']);

function getDefaultSearchRoots(cwd = process.cwd(), home = os.homedir()) {
  return [
    {
      label: 'Copilot workspace agents',
      client: 'Copilot',
      dir: path.resolve(cwd, '.github', 'agents'),
      extensions: ['.agent.md', '.md']
    },
    {
      label: 'Claude Code workspace agents',
      client: 'Claude Code',
      dir: path.resolve(cwd, '.claude', 'agents'),
      extensions: ['.md']
    },
    {
      label: 'Copilot user agents',
      client: 'Copilot',
      dir: path.resolve(home, '.copilot', 'agents'),
      extensions: ['.agent.md', '.md']
    },
    {
      label: 'Claude Code user agents',
      client: 'Claude Code',
      dir: path.resolve(home, '.claude', 'agents'),
      extensions: ['.md']
    }
  ];
}

function getSearchRoots(extraDirectories = process.argv.slice(2), options = {}) {
  const roots = getDefaultSearchRoots(options.cwd, options.home);
  for (const directory of extraDirectories) {
    roots.push({
      label: 'Additional root',
      client: 'Unknown client',
      dir: path.resolve(directory),
      extensions: ['.agent.md', '.md']
    });
  }
  return roots;
}

function isMissingError(error) {
  return error && error.code === 'ENOENT';
}

function addError(errors, location, message, code) {
  errors.push({ location, message, code: code || 'ERROR' });
}

/** Reject symlinks/junctions at any component of a search root. */
function inspectRootPath(rootPath, errors) {
  const absolutePath = path.resolve(rootPath);
  const parsed = path.parse(absolutePath);
  const components = absolutePath.slice(parsed.root.length)
    .split(path.sep)
    .filter(Boolean);
  let current = parsed.root;

  for (const component of components) {
    current = path.join(current, component);
    let stat;
    try {
      stat = fs.lstatSync(current);
    } catch (error) {
      if (isMissingError(error)) return { exists: false, path: absolutePath };
      addError(errors, current, `Cannot inspect root path: ${error.message}`, error.code);
      return { exists: true, invalid: true, path: absolutePath };
    }

    if (stat.isSymbolicLink()) {
      addError(errors, current, 'Search roots through symlinks or junctions are skipped.', 'SYMLINK_ROOT');
      return { exists: true, invalid: true, path: absolutePath };
    }
  }

  let stat;
  try {
    stat = fs.lstatSync(absolutePath);
  } catch (error) {
    if (isMissingError(error)) return { exists: false, path: absolutePath };
    addError(errors, absolutePath, `Cannot inspect root: ${error.message}`, error.code);
    return { exists: true, invalid: true, path: absolutePath };
  }

  if (!stat.isDirectory()) {
    addError(errors, absolutePath, 'Search root is not a directory.', 'NOT_DIRECTORY');
    return { exists: true, invalid: true, path: absolutePath };
  }

  return { exists: true, invalid: false, path: absolutePath };
}

function supportedFile(name, extensions) {
  const lowerName = name.toLowerCase();
  return extensions.some((extension) => lowerName.endsWith(extension.toLowerCase()));
}

function canonicalPath(filePath) {
  const realPath = fs.realpathSync(filePath);
  const normalized = path.normalize(realPath);
  return process.platform === 'win32' ? normalized.toLowerCase() : normalized;
}

function scanRoot(root, errors) {
  const checked = inspectRootPath(root.dir, errors);
  const result = { ...root, dir: checked.path, exists: checked.exists, files: [] };
  if (!checked.exists || checked.invalid) return result;

  const found = new Set();
  function walk(directory) {
    let entries;
    try {
      entries = fs.readdirSync(directory, { withFileTypes: true });
    } catch (error) {
      addError(errors, directory, `Cannot scan directory: ${error.message}`, error.code);
      return;
    }

    for (const entry of entries) {
      const fullPath = path.join(directory, entry.name);
      if (entry.isSymbolicLink()) continue;

      if (entry.isDirectory()) {
        if (!SKIPPED_DIRECTORIES.has(entry.name.toLowerCase())) walk(fullPath);
        continue;
      }

      if (!entry.isFile() || !supportedFile(entry.name, root.extensions)) continue;
      try {
        const key = canonicalPath(fullPath);
        if (!found.has(key)) {
          found.add(key);
          result.files.push(fullPath);
        }
      } catch (error) {
        addError(errors, fullPath, `Cannot resolve file path: ${error.message}`, error.code);
      }
    }
  }

  walk(checked.path);
  result.files.sort((left, right) => left.localeCompare(right));
  return result;
}

function parseSimpleScalar(value) {
  let text = value.trim();
  if (!text || text === '|' || text === '>' || text.startsWith('[') || text.startsWith('{')) {
    return { supported: false };
  }

  if (text.startsWith('"')) {
    try {
      const parsed = JSON.parse(text);
      return typeof parsed === 'string' ? { supported: true, value: parsed } : { supported: false };
    } catch (_) {
      return { supported: false };
    }
  }

  if (text.startsWith("'")) {
    if (!text.endsWith("'") || text.length < 2) return { supported: false };
    text = text.slice(1, -1).replace(/''/g, "'");
    return { supported: true, value: text };
  }

  text = text.replace(/\s+#.*$/, '').trim();
  if (!text) return { supported: false };
  return { supported: true, value: text };
}

/** Parse only known, single-line scalar fields; ignore other YAML constructs. */
function parseFrontmatter(content) {
  const normalized = content.replace(/^\uFEFF/, '').replace(/\r\n?/g, '\n');
  const match = normalized.match(/^---\n([\s\S]*?)\n---(?:\n|$)/);
  if (!match) return null;

  const stringFields = new Set(['name', 'description', 'model', 'target']);
  const booleanFields = new Set(['user-invocable', 'disable-model-invocation']);
  const values = {};

  for (const line of match[1].split('\n')) {
    const field = line.match(/^([A-Za-z0-9_-]+):(?:\s+|$)(.*)$/);
    if (!field) continue;
    const key = field[1];
    if (!stringFields.has(key) && !booleanFields.has(key)) continue;
    const parsed = parseSimpleScalar(field[2]);
    if (!parsed.supported) continue;

    if (booleanFields.has(key)) {
      if (parsed.value === 'true') values[key] = true;
      if (parsed.value === 'false') values[key] = false;
    } else {
      values[key] = parsed.value;
    }
  }

  return values;
}

function extractFrontmatter(filePath) {
  return parseFrontmatter(fs.readFileSync(filePath, 'utf8'));
}

function defaultFileName(filePath) {
  const basename = path.basename(filePath);
  return basename.replace(/\.agent\.md$/i, '').replace(/\.md$/i, '');
}

function getAgentInfo(filePath, source, errors = []) {
  let frontmatter;
  try {
    frontmatter = extractFrontmatter(filePath);
  } catch (error) {
    addError(errors, filePath, `Cannot read candidate file: ${error.message}`, error.code);
    return null;
  }

  const client = source.client || 'Unknown client';
  const name = frontmatter && frontmatter.name;
  const description = frontmatter && frontmatter.description;
  const isClaude = client === 'Claude Code';
  const invocationStatus = isClaude
    ? 'Client-specific: Claude uses name/description; confirm delegation in its transcript.'
    : client === 'Copilot'
      ? (frontmatter && frontmatter['disable-model-invocation'] === true
        ? 'Blocked by disable-model-invocation: true.'
        : 'Not blocked by the documented default; confirm the active harness and tools.')
      : 'Unknown: confirm the active client, configuration, and tool activity.';

  const problems = [];
  if (isClaude && !name) problems.push('Claude requires name');
  if ((isClaude || client === 'Copilot') && !description) problems.push('description missing');

  return {
    client,
    source: source.label,
    path: filePath,
    name: name || (isClaude ? null : defaultFileName(filePath)),
    description: description || null,
    target: (frontmatter && frontmatter.target) || null,
    model: (frontmatter && frontmatter.model) || null,
    userInvocable: frontmatter && frontmatter['user-invocable'],
    disableModelInvocation: frontmatter && frontmatter['disable-model-invocation'],
    invocationStatus,
    problems
  };
}

function findAgentFiles(searchRoots) {
  const errors = [];
  const results = searchRoots.map((root) => scanRoot(root, errors));
  const entriesByPath = new Map();

  for (const result of results) {
    for (const filePath of result.files) {
      let key;
      try {
        key = canonicalPath(filePath);
      } catch (error) {
        addError(errors, filePath, `Cannot resolve candidate file: ${error.message}`, error.code);
        continue;
      }
      const existing = entriesByPath.get(key);
      if (existing) {
        if (!existing.sources.some((source) => source.label === result.label && source.client === result.client)) {
          existing.sources.push(result);
        }
      } else {
        entriesByPath.set(key, { filePath, sources: [result] });
      }
    }
  }

  const agents = [];
  for (const entry of entriesByPath.values()) {
    const source = entry.sources.find((item) => item.client !== 'Unknown client') || entry.sources[0];
    const info = getAgentInfo(entry.filePath, source, errors);
    if (info) {
      info.alsoFoundIn = entry.sources.slice(1).map((item) => item.label);
      agents.push(info);
    }
  }
  agents.sort((left, right) => String(left.name || '').localeCompare(String(right.name || '')));
  return { results, agents, errors };
}

function displayResults(inventory, output = console) {
  output.log('CUSTOM AGENT SEARCH ROOTS');
  for (const root of inventory.results) {
    const status = root.exists ? `${root.files.length} candidate file(s)` : 'missing';
    output.log(`- ${root.label}: ${root.dir} (${status})`);
  }

  if (inventory.agents.length === 0) {
    output.log('\nNo candidate agent files found.');
  } else {
    output.log('\nCANDIDATES');
    for (const agent of inventory.agents) {
      output.log(`- ${agent.name || '(missing required name)'} [${agent.client}]`);
      output.log(`  Path: ${agent.path}`);
      output.log(`  Description: ${agent.description || '(not parsed)'}`);
      output.log(`  Invocation: ${agent.invocationStatus}`);
      if (agent.problems.length) output.log(`  Check: ${agent.problems.join('; ')}`);
      if (agent.alsoFoundIn.length) output.log(`  Also found in: ${agent.alsoFoundIn.join(', ')}`);
    }
  }

  if (inventory.errors.length) {
    output.error('\nSEARCH ERRORS');
    for (const error of inventory.errors) {
      output.error(`- ${error.location} [${error.code}]: ${error.message}`);
    }
  }
}

function main(args = process.argv.slice(2), output = console, options = {}) {
  if (args.includes('--help') || args.includes('-h')) {
    output.log('Usage: node agent-finder.js [additional-root ...]');
    output.log('Run from a workspace root. Missing defaults are normal; scan errors return exit code 1.');
    return 0;
  }

  const inventory = findAgentFiles(getSearchRoots(args, options));
  displayResults(inventory, output);
  return inventory.errors.length ? 1 : 0;
}

if (require.main === module) {
  try {
    process.exitCode = main();
  } catch (error) {
    console.error(`Agent discovery failed: ${error.stack || error.message}`);
    process.exitCode = 1;
  }
}

module.exports = {
  extractFrontmatter,
  findAgentFiles,
  getAgentInfo,
  getDefaultSearchRoots,
  getSearchRoots,
  inspectRootPath,
  main,
  parseFrontmatter,
  scanRoot,
  supportedFile
};
