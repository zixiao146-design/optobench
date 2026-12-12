// Browser acceptance only. Requires an installed Chrome and Node-resolvable Playwright.
// node evaluations/microring_observability_r2/viewer_check.cjs [--all-windows]
const { chromium } = require("playwright");
const { createHash } = require("node:crypto");
const { readFileSync } = require("node:fs");
const { join, basename, dirname } = require("node:path");
const { pathToFileURL } = require("node:url");
const assert = require("node:assert/strict");

const widths = [1440, 1024, 820, 390, 320];
const methodsToTest = ["M0", "M1", "M2", "M3", "M4", "M5", "M7"];
const sha256 = path => createHash("sha256").update(readFileSync(path)).digest("hex");

async function checkControls(page) {
  const wait = id => page.waitForFunction(expected =>
    document.getElementById("title").textContent.startsWith(expected + " · "), id);
  const legend = () => page.textContent("#sampleLegend");
  await wait("Wang-049");
  assert.equal(await page.textContent("#status"), "新增");
  assert.match(await page.textContent("#tests"), /8\/49/);
  await page.check("#highlight");
  for (const id of ["showMask", "showGuard", "showSample", "showFull"]) {
    await page.uncheck("#" + id);
    await page.check("#" + id);
  }
  await page.locator("#plot").hover();
  await page.waitForSelector("#tooltip", {state: "visible"});
  await page.locator("#plot").press("ArrowRight");
  await page.locator("#plot").press("Escape");
  const box = await page.locator("#plot").boundingBox();
  await page.mouse.move(box.x + 210, box.y + 100);
  await page.mouse.down();
  await page.mouse.move(box.x + 510, box.y + 100, {steps: 3});
  await page.mouse.up();
  await page.waitForFunction(() => !document.getElementById("reset").disabled);
  await page.click("#reset");
  await page.click("#next");
  await wait("Wang-050");
  await page.click("#prev");
  await wait("Wang-049");
  await page.click('[data-budget="97"]');
  assert.match(await legend(), /M5 采样 97 点/);
  for (const method of methodsToTest) {
    await page.selectOption("#method", method);
    assert.match(await legend(), new RegExp("^" + method + " "));
    if (method === "M1") await page.click('[data-budget="25"]');
  }
  await page.click('[data-id="Ulanov-00-000"]');
  await wait("Ulanov-00-000");
  assert.match(await page.textContent("#evidence"), /工程化正对照/);
  await page.selectOption("#method", "M4");
  for (const n of [193, 385]) {
    await page.click('[data-budget="' + n + '"]');
    assert.match(await legend(), new RegExp(n + " 点"));
  }
  await page.selectOption("#source", "Luo");
  await wait("A-res20");
  await page.selectOption("#window", "A-res60");
  await wait("A-res60");
  assert.match(await page.textContent("#evidence"), /作者解释欠耦合、分裂/);
  await page.click('[data-id="Xu-cold"]');
  await wait("Xu-cold");
  const [download] = await Promise.all([page.waitForEvent("download"), page.click("#download")]);
  const csv = readFileSync(await download.path(), "utf8").trim().split("\n");
  assert.equal(csv.length, 50);
  assert(csv.slice(1).every(row => row.endsWith(",0")));
  for (const width of widths) {
    await page.setViewportSize({width, height: 900});
    await page.evaluate(() => new Promise(resolve => requestAnimationFrame(() => requestAnimationFrame(resolve))));
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth - innerWidth), 0);
  }
}

// Browser context. Reconstruct every plotted series directly from the compressed
// measurements and validate the lookup table, numerical minimum and R1 masks.
async function checkRecords() {
  const stats = {windows: 0, plans: 0, native_points: 0, checked_r1_points: 0};
  const ids = new Set();
  for (const [i, meta] of windows.entries()) {
    const stream = await getStream(i);
    const bytes = Uint8Array.from(atob(stream), ch => ch.charCodeAt(0));
    const raw = new Blob([bytes]).stream().pipeThrough(new DecompressionStream("gzip"));
    const obj = await new Response(raw).json();
    if (meta.id !== obj.id || ids.has(obj.id)) throw new Error("ID mismatch " + meta.id);
    ids.add(obj.id);
    const scouts = new Set(obj.scout);
    const x = obj.x || obj.full_x.filter((_, j) => !scouts.has(j));
    const p = obj.p || obj.full_p.filter((_, j) => !scouts.has(j));
    const nativeX = obj.full_x || x;
    if (nativeX.some((v, j) => j > 0 && v < nativeX[j - 1])) throw new Error("Order " + meta.id);
    for (const cfg of obj.plans) {
      const key = cfg.method + "/" + cfg.budget;
      const samples = cfg.indices ? cfg.indices.map(j => p[j]) : obj.full_p || p;
      const minimum = samples.reduce((m, v) => Math.min(v, m), Infinity) / cfg.scale;
      if (samples.length !== cfg.n || !Number.isFinite(minimum) ||
          Math.abs(minimum - cfg.power_min) > 1e-11 || meta.shapes[key] !== cfg.two_valleys)
        throw new Error("Plot/score mismatch " + meta.id + " " + key);
      if (["M0", "M5"].includes(cfg.method)) {
        for (const j of cfg.indices) {
          if (masks.some(([a, b]) => x[j] >= a - obj.guard && x[j] <= b + obj.guard))
            throw new Error("R1 mask " + meta.id + " " + key);
        }
        stats.checked_r1_points += cfg.n;
      }
      stats.plans++;
    }
    stats.windows++;
    stats.native_points += nativeX.length;
  }
  return {stats, shards: pages};
}

async function review(browser, file) {
  const page = await browser.newPage({viewport: {width: 1440, height: 1000}});
  const errors = [], online = [];
  page.on("pageerror", e => errors.push(e.message));
  page.on("request", r => { if (/^https?:/.test(r.url())) online.push(r.url()); });
  page.on("console", m => { if (m.type() === "error") errors.push(m.text()); });
  await page.goto(pathToFileURL(file).href);
  await page.waitForFunction(() => document.getElementById("metrics").children.length === 9);
  await checkControls(page);
  const {stats, shards} = await page.evaluate(checkRecords);
  for (const name of shards) {
    assert.equal(sha256(join(dirname(file), name)), basename(name, ".js"));
  }
  assert.deepEqual(online, []);
  assert.deepEqual(errors, []);
  await page.close();
  return {file: basename(file), sha256: sha256(file), shards: shards.length, ...stats,
          http_requests: online.length, browser_errors: errors.length};
}

async function main() {
  const browser = await chromium.launch({channel: "chrome", headless: true});
  try {
    const portable = await review(browser, join(__dirname, "results/index.html"));
    assert.equal(portable.windows, 524);
    const results = [portable];
    if (process.argv.includes("--all-windows")) {
      const full = await review(browser, join(__dirname, "../../.optobench-real-chips/r2/all-windows.html"));
      assert.equal(full.windows, 3598);
      results.push(full);
    }
    const receipt = {chrome: browser.version(), node: process.version,
      playwright: require("playwright/package.json").version, widths, methods: methodsToTest,
      checks: ["local file", "Wang-049 flips", "engineered control", "author attribution",
               "budget selectors", "zoom", "hover", "keyboard", "CSV", "responsive width",
               "every count and power minimum", "R1 masks and guards", "all local shard hashes"],
      results};
    console.log(JSON.stringify(receipt, null, 2));
  } finally {
    await browser.close();
  }
}
main().catch(error => { console.error(error); process.exitCode = 1; });
