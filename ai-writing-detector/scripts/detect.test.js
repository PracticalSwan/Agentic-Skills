"use strict";

const assert = require("node:assert/strict");
const { spawnSync } = require("node:child_process");
const path = require("node:path");

const CLI = path.join(__dirname, "detect.js");
const PROSE = "The release pipeline now caches dependencies across every runner, so a cold build finishes in under four minutes on the smallest instance size. We measured the change over two weeks of merged pull requests and saw no regression in flaky-test rates, which was the risk we cared about most when we approved the rollout. The team will keep the cache warm by scheduling a nightly priming job that walks the lockfile and pre-fetches every pinned artifact before the first developer pushes a commit. Once that job has run for a full month we will decide whether the savings justify keeping the larger runner pool in production.";

function wrapAt(text, width) {
  const lines = [];
  let line = "";
  for (const word of text.split(/\s+/)) {
    if (line && line.length + 1 + word.length > width) {
      lines.push(line);
      line = word;
    } else {
      line = line ? `${line} ${word}` : word;
    }
  }
  if (line) lines.push(line);
  return lines.join("\n");
}

function run(args, input = "") {
  return spawnSync(process.execPath, [CLI, ...args], { input, encoding: "utf8" });
}

const wrapped = wrapAt(PROSE, 66);
const baseline = run([], wrapped);
assert.strictEqual(baseline.status, 0, baseline.stderr);
const baselineJson = JSON.parse(baseline.stdout);
assert.strictEqual(baselineJson.issues.some((issue) => issue.type === "hard-wrap-artifact"), false);

const destination = run(["--destination", "literal-newlines"], wrapped);
assert.strictEqual(destination.status, 0, destination.stderr);
const destinationJson = JSON.parse(destination.stdout);
assert.strictEqual(destinationJson.stats.destination, "literal-newlines");
assert.ok(destinationJson.issues.some((issue) => issue.type === "hard-wrap-artifact"));
assert.strictEqual(destinationJson.score, baselineJson.score);
assert.strictEqual(destinationJson.label, baselineJson.label);

for (const args of [["--destination"], ["--destination", "unknown"]]) {
  const invalid = run(args, wrapped);
  assert.strictEqual(invalid.status, 2);
  assert.strictEqual(invalid.stdout, "");
  assert.match(invalid.stderr, /destination/);
}

const emptyDestination = run(["--destination", "literal-newlines"], "");
assert.strictEqual(emptyDestination.status, 0, emptyDestination.stderr);
assert.strictEqual(JSON.parse(emptyDestination.stdout).stats.destination, "literal-newlines");

console.log("ai-writing-detector detect cli: ok");
