'use strict';

const fs = require('node:fs');
const os = require('node:os');
const path = require('node:path');

const identity = (stat) => `${stat.dev}:${stat.ino}`;

function createTestScratch(prefix) {
  if (typeof prefix !== 'string' || !/^[a-z0-9-]+-$/.test(prefix)) {
    throw new TypeError('scratch prefix must be a lowercase name ending in a hyphen');
  }
  const tempRoot = fs.realpathSync(os.tmpdir());
  const directory = fs.mkdtempSync(path.join(tempRoot, prefix));
  const created = fs.lstatSync(directory);
  if (!created.isDirectory() || created.isSymbolicLink()) throw new Error('scratch directory is not an ordinary directory');
  const realDirectory = fs.realpathSync(directory);
  if (path.dirname(realDirectory) !== tempRoot || path.basename(realDirectory) !== path.basename(directory)) {
    throw new Error('scratch directory escaped the operating-system temp directory');
  }
  const directoryIdentity = identity(created);
  const files = new Map();
  let cleaned = false;

  function fileName(name) {
    if (typeof name !== 'string' || !/^[A-Za-z0-9][A-Za-z0-9._-]*$/.test(name) || name === '.' || name === '..') {
      throw new TypeError('scratch files must have a single safe path component');
    }
    const target = path.join(directory, name);
    if (path.dirname(target) !== directory) throw new Error('scratch file escaped its directory');
    return target;
  }

  function assertDirectory() {
    const current = fs.lstatSync(directory);
    if (!current.isDirectory() || current.isSymbolicLink() || identity(current) !== directoryIdentity) {
      throw new Error('scratch directory identity changed; preserving evidence');
    }
    const resolved = fs.realpathSync(directory);
    if (resolved !== realDirectory || path.dirname(resolved) !== tempRoot) {
      throw new Error('scratch directory path changed; preserving evidence');
    }
  }

  function assertOwnedFile(name) {
    assertDirectory();
    const target = fileName(name);
    const expected = files.get(name);
    if (!expected) throw new Error(`scratch file is not registered as task-owned: ${name}`);
    const current = fs.lstatSync(target);
    if (!current.isFile() || current.isSymbolicLink() || identity(current) !== expected) {
      throw new Error(`scratch file identity changed; preserving evidence: ${name}`);
    }
    return target;
  }

  function registerCreatedFile(name) {
    assertDirectory();
    if (files.has(name)) throw new Error(`scratch file is already registered: ${name}`);
    const target = fileName(name);
    const stat = fs.lstatSync(target);
    if (!stat.isFile() || stat.isSymbolicLink()) throw new Error(`scratch output is not an ordinary file: ${name}`);
    files.set(name, identity(stat));
    return target;
  }

  function registerIfCreatedFile(name) {
    const target = fileName(name);
    try {
      fs.lstatSync(target);
    } catch (error) {
      if (error.code === 'ENOENT') return false;
      throw error;
    }
    registerCreatedFile(name);
    return true;
  }

  function writeFile(name, data) {
    assertDirectory();
    if (files.has(name)) throw new Error(`scratch file already exists: ${name}`);
    const target = fileName(name);
    fs.writeFileSync(target, data, { flag: 'wx' });
    registerCreatedFile(name);
    return target;
  }

  function rewriteFile(name, data) {
    const target = assertOwnedFile(name);
    fs.writeFileSync(target, data);
    const stat = fs.lstatSync(target);
    if (!stat.isFile() || stat.isSymbolicLink()) throw new Error(`rewritten scratch output is not an ordinary file: ${name}`);
    files.set(name, identity(stat));
    return target;
  }

  function pathFor(name) {
    assertDirectory();
    return fileName(name);
  }

  function cleanup() {
    if (cleaned) return;
    assertDirectory();
    const actual = fs.readdirSync(directory).sort();
    const expected = [...files.keys()].sort();
    if (actual.length !== expected.length || actual.some((name, index) => name !== expected[index])) {
      throw new Error('unexpected scratch contents; preserving evidence');
    }
    for (const name of expected) {
      const target = assertOwnedFile(name);
      fs.unlinkSync(target);
      try {
        fs.lstatSync(target);
        throw new Error(`scratch file remains after removal: ${name}`);
      } catch (error) {
        if (error.code !== 'ENOENT') throw error;
      }
    }
    assertDirectory();
    if (fs.readdirSync(directory).length !== 0) throw new Error('scratch directory is not empty; preserving evidence');
    fs.rmdirSync(directory);
    try {
      fs.lstatSync(directory);
      throw new Error('scratch directory remains after removal');
    } catch (error) {
      if (error.code !== 'ENOENT') throw error;
    }
    cleaned = true;
  }

  return { directory, pathFor, writeFile, rewriteFile, registerCreatedFile, registerIfCreatedFile, cleanup };
}

module.exports = { createTestScratch };
