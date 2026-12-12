import assert from "node:assert/strict";
import { onRequest } from "../functions/_middleware.js";

async function call(url) {
  let nextCalled = false;
  const res = await onRequest({
    request: new Request(url),
    next: async () => {
      nextCalled = true;
      return new Response("asset", { status: 200 });
    },
  });
  return { res, nextCalled };
}

const cases = [
  "https://www.potatoesflakes.com/es/blog/how-to-make-potato-and-salted-pork-cakes/",
  "https://www.potatoesflakes.com/es/blog/potato-flakes-vs-potato-flour-what-are-the-differences-and-uses/?utm_source=x",
  "https://www.potatoesflakes.com/",
];

for (const url of cases) {
  const { res, nextCalled } = await call(url);
  assert.equal(res.status, 301, `expected 301 for ${url}`);
  assert.equal(nextCalled, false, `next() must not run for ${url}`);
  const loc = res.headers.get("location");
  assert.ok(loc && !loc.includes("//www."), `www must be removed: ${loc}`);
  assert.ok(loc.startsWith("https://potatoesflakes.com/"), `apex expected: ${loc}`);
  const wantPath = new URL(url).pathname + new URL(url).search;
  assert.equal(new URL(loc).pathname + new URL(loc).search, wantPath, "path/query preserved");
  console.log("PASS www ->", loc);
}

for (const url of [
  "https://potatoesflakes.com/es/blog/potato-flakes-vs-potato-flour-what-are-the-differences-and-uses/",
  "https://potatoesflakes.com/",
]) {
  const { res, nextCalled } = await call(url);
  assert.equal(res.status, 200);
  assert.equal(nextCalled, true, "apex must pass through");
  assert.equal(await res.text(), "asset");
  console.log("PASS apex passthrough", url);
}

console.log("all host-redirect assertions passed");
