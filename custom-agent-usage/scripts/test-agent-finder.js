'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { spawnSync } = require('node:child_process');
const finder = require('./agent-finder');

const scratchRoot = process.argv[2];
if (!scratchRoot || !path.isAbsolute(scratchRoot) || !fs.statSync(scratchRoot).isDirectory()) {
  throw new Error('Pass an existing absolute scratch directory created for this test run.');
}

const workspace = path.join(scratchRoot, 'workspace');
const userHome = path.join(scratchRoot, 'user-home');
const copilotRoot = path.join(workspace, '.github', 'agents');
const claudeRoot = path.join(workspace, '.claude', 'agents');
const nestedClaudeRoot = path.join(claudeRoot, 'research');
const copilotAgent = path.join(copilotRoot, 'Line-Reader.agent.md');
const copilotMarkdown = path.join(copilotRoot, 'Filename-Default.MD');
const claudeAgent = path.join(nestedClaudeRoot, 'reviewer.Md');
const badRoot = path.join(workspace, 'not-a-directory');

fs.mkdirSync(copilotRoot, { recursive: true });
fs.mkdirSync(nestedClaudeRoot, { recursive: true });
fs.mkdirSync(userHome, { recursive: true });
fs.writeFileSync(copilotAgent,
  '\uFEFF---\r\nname: "Line Reader"\r\ndescription: "Finds lines"\r\ndisable-model-invocation: true\r\ntools: [read, search]\r\n---\r\nPrompt\r\n',
  'utf8');
fs.writeFileSync(copilotMarkdown,
  '---\n' +
  'description: Works with a default filename # comment\n' +
  'user-invocable: false\n' +
  'disable-model-invocation: false\n' +
  '---\nPrompt\n',
  'utf8');
fs.writeFileSync(claudeAgent,
  '---\r\n' +
  'name: reviewer\r\n' +
  'description: Reviews code\r\n' +
  'tools:\r\n' +
  '  - Read\r\n' +
  '  - Grep\r\n' +
  'model: sonnet\r\n' +
  '---\r\nPrompt\r\n',
  'utf8');
fs.writeFileSync(badRoot, 'This file cannot be a directory.\n', 'utf8');

function test(name, callback) {
  callback();
  console.log(`PASS ${name}`);
}

test('BOM and CRLF frontmatter with quoted and boolean scalars', () => {
  const frontmatter = finder.extractFrontmatter(copilotAgent);
  assert.equal(frontmatter.name, 'Line Reader');
  assert.equal(frontmatter['disable-model-invocation'], true);
});

test('unknown YAML lists are ignored without pretending to parse them', () => {
  const frontmatter = finder.extractFrontmatter(claudeAgent);
  assert.equal(frontmatter.name, 'reviewer');
  assert.equal(frontmatter.description, 'Reviews code');
  assert.equal(frontmatter.model, 'sonnet');
  assert.equal(Object.hasOwn(frontmatter, 'tools'), false);
});

test('client defaults and missing roots are represented accurately', () => {
  const roots = finder.getDefaultSearchRoots(workspace, userHome);
  assert.equal(roots.length, 4);
  assert.equal(roots[0].dir, path.resolve(workspace, '.github', 'agents'));
  assert.deepEqual(roots[0].extensions, ['.agent.md', '.md']);
  assert.equal(roots[1].client, 'Claude Code');
  assert.deepEqual(roots[1].extensions, ['.md']);
  const inventory = finder.findAgentFiles(roots);
  assert.equal(inventory.errors.length, 0);
  assert.equal(inventory.results.find((root) => root.label === 'Claude Code user agents').exists, false);
});

test('mixed-case markdown extensions and overlapping roots do not duplicate agents', () => {
  const roots = finder.getSearchRoots([copilotRoot], { cwd: workspace, home: userHome });
  const inventory = finder.findAgentFiles(roots);
  assert.equal(inventory.errors.length, 0);
  assert.equal(inventory.agents.length, 3);
  assert.equal(inventory.agents.filter((agent) => agent.name === 'Filename-Default').length, 1);
  const defaulted = inventory.agents.find((agent) => agent.name === 'Filename-Default');
  assert.equal(defaulted.invocationStatus.startsWith('Not blocked'), true);
  assert.deepEqual(defaulted.problems, []);
});

test('Claude requirements and invocation semantics are separate from Copilot fields', () => {
  const roots = finder.getDefaultSearchRoots(workspace, userHome);
  const inventory = finder.findAgentFiles(roots);
  const claude = inventory.agents.find((agent) => agent.name === 'reviewer');
  assert.equal(claude.client, 'Claude Code');
  assert.match(claude.invocationStatus, /Claude uses name\/description/);
  assert.deepEqual(claude.problems, []);
  const blockedCopilot = inventory.agents.find((agent) => agent.name === 'Line Reader');
  assert.match(blockedCopilot.invocationStatus, /Blocked/);
});

test('malformed frontmatter is not treated as non-invocable', () => {
  const frontmatter = finder.parseFrontmatter('\uFEFF---\r\nname: broken\r\n---oops\r\n');
  assert.equal(frontmatter, null);
  const info = finder.getAgentInfo(copilotMarkdown, { client: 'Copilot', label: 'test' });
  assert.equal(info.invocationStatus.startsWith('Not blocked'), true);
});

test('file roots produce a partial error while other roots still scan', () => {
  const roots = [
    { label: 'good', client: 'Copilot', dir: copilotRoot, extensions: ['.agent.md', '.md'] },
    { label: 'bad', client: 'Claude Code', dir: badRoot, extensions: ['.md'] }
  ];
  const inventory = finder.findAgentFiles(roots);
  assert.equal(inventory.agents.length, 2);
  assert.equal(inventory.errors.some((error) => error.code === 'NOT_DIRECTORY'), true);
  assert.equal(finder.main([badRoot], { log() {}, error() {} }, { cwd: workspace, home: userHome }), 1);
  const child = spawnSync(process.execPath, [
    path.join(__dirname, 'agent-finder.js'), badRoot
  ], {
    cwd: workspace,
    encoding: 'utf8',
    env: { ...process.env, HOME: userHome, USERPROFILE: userHome }
  });
  assert.equal(child.status, 1, child.stderr);
  assert.match(child.stderr, /SEARCH ERRORS/);
});

test('unreadable roots are reported without hiding other roots', () => {
  const deniedRoot = path.join(workspace, 'unreadable');
  fs.mkdirSync(deniedRoot, { recursive: true });
  const originalReadDirectory = fs.readdirSync;
  fs.readdirSync = function (directory, options) {
    if (path.resolve(directory) === path.resolve(deniedRoot)) {
      const error = new Error('synthetic read denial');
      error.code = 'EACCES';
      throw error;
    }
    return originalReadDirectory.call(this, directory, options);
  };
  try {
    const inventory = finder.findAgentFiles([
      { label: 'denied', client: 'Copilot', dir: deniedRoot, extensions: ['.md'] },
      { label: 'good', client: 'Copilot', dir: copilotRoot, extensions: ['.agent.md', '.md'] }
    ]);
    assert.equal(inventory.agents.length, 2);
    assert.equal(inventory.errors.some((error) => error.code === 'EACCES'), true);
  } finally {
    fs.readdirSync = originalReadDirectory;
  }
});

test('missing or malformed frontmatter yields no parsed fields', () => {
  assert.equal(finder.parseFrontmatter('# no frontmatter\n'), null);
  assert.equal(finder.supportedFile('UPPER.MD', ['.md']), true);
  assert.equal(finder.supportedFile('not-agent.prompt.md', ['.agent.md']), false);
});

test('symbolic-link roots are rejected without following them', () => {
  const symlinkRoot = path.join(scratchRoot, 'synthetic-link-root');
  const originalLstat = fs.lstatSync;
  fs.lstatSync = function (target, ...args) {
    if (path.resolve(target) === path.resolve(symlinkRoot)) {
      return { isSymbolicLink: () => true };
    }
    return originalLstat.call(this, target, ...args);
  };
  try {
    const inventory = finder.findAgentFiles([{
      label: 'linked', client: 'Copilot', dir: symlinkRoot, extensions: ['.md']
    }]);
    assert.equal(inventory.agents.length, 0);
    assert.equal(inventory.errors.some((error) => error.code === 'SYMLINK_ROOT'), true);
  } finally {
    fs.lstatSync = originalLstat;
  }
});

console.log('All agent-finder edge tests passed.');
