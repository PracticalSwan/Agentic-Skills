import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import test from 'node:test';
import {
  colorSchemeForBackground,
  launchBrowser,
  loadPuppeteer,
  luminanceOf,
  normalizeColor,
  parseArgs,
  saveScreenshot,
  screenshotPathFor,
  validateUrl,
} from './extract-live-url.mjs';

test('parses the required URL and keeps an omitted screenshot path unique', () => {
  assert.deepEqual(parseArgs(['--url', 'https://example.com']), {
    url: 'https://example.com',
    screenshot: null,
  });
  assert.deepEqual(parseArgs(['--screenshot', 'capture.png', '--url', 'http://example.com']), {
    url: 'http://example.com',
    screenshot: 'capture.png',
  });
  assert.throws(() => parseArgs([]), /--url is required/);
  assert.throws(() => parseArgs(['--url', 'https://example.com', '--screenshot']), /--screenshot requires a path/);
  assert.throws(() => parseArgs(['--url', 'https://example.com', '--unknown']), /Unknown argument/);
  assert.match(screenshotPathFor(null), /^\.stitch[\\/]live-url-screenshot-[0-9a-f-]+\.png$/);
  assert.notEqual(screenshotPathFor(null), screenshotPathFor(null));
  assert.equal(screenshotPathFor('custom.png'), 'custom.png');
});

test('accepts HTTP(S) and rejects unsafe schemes and embedded credentials', () => {
  assert.equal(validateUrl('https://example.com/path').hostname, 'example.com');
  assert.equal(validateUrl('http://localhost:3000').protocol, 'http:');
  assert.throws(() => validateUrl('file:///etc/passwd'), /non-http\(s\)/);
  assert.throws(() => validateUrl('https://user:secret@example.com'), /embedded credentials/);
  assert.throws(() => validateUrl('https://user:secret@example.com'), (error) => !error.message.includes('secret'));
  assert.throws(() => validateUrl('not a URL'), /Invalid URL/);
});

test('normalizes common CSS color syntax and classifies colors by relative luminance', () => {
  assert.equal(normalizeColor('#abc'), '#aabbcc');
  assert.equal(normalizeColor('rgb(100% 0% 0%)'), '#ff0000');
  assert.equal(normalizeColor('rgba(0, 0, 0, 0.5)'), '#808080');
  assert.ok(luminanceOf('#808080') < 0.5);
  assert.equal(colorSchemeForBackground('#808080'), 'dark');
  assert.equal(colorSchemeForBackground('#ffffff'), 'light');
});

test('keeps Chromium sandbox enabled and refuses unsafe fallback', async () => {
  const calls = [];
  const browser = { close() {} };
  assert.equal(
    await launchBrowser(async (args) => {
      calls.push(args);
      return browser;
    }),
    browser,
  );
  assert.deepEqual(calls, [['--disable-dev-shm-usage']]);

  const failure = new Error('Failed to move to new namespace: operation not permitted');
  await assert.rejects(
    launchBrowser(async (args) => {
      calls.push(args);
      throw failure;
    }),
    /refusing to retry with --no-sandbox/,
  );
  assert.deepEqual(calls.at(-1), ['--disable-dev-shm-usage']);

  await assert.rejects(launchBrowser(async () => { throw new Error('browser binary missing'); }), /browser binary missing/);
});

test('resolves Puppeteer installed in a temporary working directory', async (t) => {
  const tempRoot = fs.mkdtempSync(path.join(os.tmpdir(), 'extract-live-url-modules-'));
  t.after(() => {
    const info = fs.lstatSync(tempRoot);
    assert.ok(info.isDirectory() && !info.isSymbolicLink(), 'module test root must remain the created directory');
    fs.rmSync(tempRoot, { recursive: true });
  });

  const packageDir = path.join(tempRoot, 'node_modules', 'puppeteer');
  fs.mkdirSync(packageDir, { recursive: true });
  fs.writeFileSync(
    path.join(packageDir, 'package.json'),
    JSON.stringify({ name: 'puppeteer', type: 'module', exports: './index.js' }),
  );
  fs.writeFileSync(path.join(packageDir, 'index.js'), "export default { name: 'temporary-puppeteer' };\n");

  const puppeteer = await loadPuppeteer(tempRoot);
  assert.equal(puppeteer.default.name, 'temporary-puppeteer');
});

test('saves screenshots to new paths and preserves existing outputs', (t) => {
  const tempRoot = fs.mkdtempSync(path.join(os.tmpdir(), 'extract-live-url-test-'));
  t.after(() => {
    const info = fs.lstatSync(tempRoot);
    assert.ok(info.isDirectory() && !info.isSymbolicLink(), 'test temporary root must remain the created directory');
    fs.rmSync(tempRoot, { recursive: true });
  });

  const screenshot = path.join(tempRoot, 'nested', 'capture.png');
  const bytes = Buffer.from([0x89, 0x50, 0x4e, 0x47]);
  assert.equal(saveScreenshot(screenshot, bytes), screenshot);
  assert.deepEqual(fs.readFileSync(screenshot), bytes);
  assert.throws(() => saveScreenshot(screenshot, Buffer.from('replacement')), { code: 'EEXIST' });
  assert.deepEqual(fs.readFileSync(screenshot), bytes);
});
