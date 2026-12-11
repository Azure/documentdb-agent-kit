// Offline boundary harness: execute the exact Markdown snippet supplied on stdin.
// Only built-in modules; no database driver, embedding SDK, network, or credentials.
"use strict";
const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

const input = JSON.parse(fs.readFileSync(0, "utf8"));
const events = [];
const resultRows = [{ _id: "fixture", title: "Offline result", price: 42, score: 0.9 }];
const failures = Object.fromEntries(
  ["embed", "createIndex", "aggregate", "toArray"].map(
    (boundary) => [boundary, new Error(`${boundary} boundary failure`)]
  )
);
const vector = vm.runInNewContext(input.vectorExpression || "[0.25, -0.5, 0.75]");
const expectedDimensions = vm.runInNewContext(input.dimensionsExpression || "3");
const failAt = input.failAt;
const collection = {
  async createIndex(key) {
    events.push({ boundary: "createIndex", key });
    if (failAt === "createIndex") throw failures.createIndex;
    return Object.keys(key).map((field) => `${field}_1`).join("_");
  },
  aggregate(pipeline) {
    events.push({ boundary: "aggregate", pipeline });
    // Assert in JavaScript before serialization, which would mask NaN/Infinity.
    assert.strictEqual(pipeline[0].$search.cosmosSearch.vector, vector);
    if (failAt === "aggregate") throw failures.aggregate;
    return {
      async toArray() {
        events.push({ boundary: "toArray" });
        if (failAt === "toArray") throw failures.toArray;
        return resultRows;
      },
    };
  },
};
const db = {
  collection(name) {
    events.push({ boundary: "collection", name });
    assert.equal(name, "products");
    return collection;
  },
};
async function embed(text) {
  events.push({ boundary: "embed", text });
  if (failAt === "embed") throw failures.embed;
  return vector;
}

(async () => {
  const context = vm.createContext({ db, embed, expectedDimensions, userQuery: "rain jacket" });
  // Wrapping permits top-level await and exposes the documented local `hits`.
  // The actual snippet is otherwise unchanged. The sandbox has no process,
  // require, fetch, SDK, or other application globals.
  const suffix = input.kind === "query" ? "\nreturn hits;" : "";
  try {
    const result = await vm.runInContext(`(async () => {\n${input.source}\n${suffix}\n})()`, context);
    if (input.kind === "query") assert.strictEqual(result, resultRows);
    console.log(JSON.stringify({ ok: true, events, result }));
  } catch (error) {
    console.log(JSON.stringify({
      ok: false,
      events,
      error: { name: error.name, message: error.message },
      sameBoundaryError: error === failures[failAt],
    }));
  }
})().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
