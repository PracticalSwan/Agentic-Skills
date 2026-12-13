'use strict';

const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { createTestScratch } = require('./test-scratch.js');

const scratch = createTestScratch('aaw-scratch-test-');
try {
  const owned = scratch.writeFile('sample.txt', 'before');
  scratch.rewriteFile('sample.txt', 'after');
  assert.equal(fs.readFileSync(owned, 'utf8'), 'after');
  assert.throws(() => scratch.pathFor('../outside'), /single safe path component/);

  // An unexpected entry must make cleanup fail closed and leave both files.
  const unexpected = path.join(scratch.directory, 'unexpected.txt');
  fs.writeFileSync(unexpected, 'owned by this test');
  assert.throws(() => scratch.cleanup(), /unexpected scratch contents/);
  assert.equal(fs.readFileSync(owned, 'utf8'), 'after');
  scratch.registerCreatedFile('unexpected.txt');
} finally {
  scratch.cleanup();
}
assert.equal(fs.existsSync(scratch.directory), false);
console.log('Test scratch cleanup checks passed.');
