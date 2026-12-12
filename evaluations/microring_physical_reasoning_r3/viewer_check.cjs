// Offline acceptance test. Requires Chrome and a Node-resolvable Playwright.
// node viewer_check.cjs [index.html] [showcase.jsonl.gz]
const {chromium} = require("playwright");
const assert = require("node:assert/strict");
const {readFileSync} = require("node:fs");
const {createHash} = require("node:crypto");
const {pathToFileURL} = require("node:url");
const {join, basename} = require("node:path");
const {gunzipSync} = require("node:zlib");

const widths = [1440, 1024, 820, 390, 320];
const file = process.argv[2] || join(__dirname,"results/index.html");
const showcase = process.argv[3] || join(__dirname,"results/showcase.jsonl.gz");
const digest = data => createHash("sha256").update(data).digest("hex");

function verifyRecords(html) {
  const rows = JSON.parse(html.split('id="cases" type="application/json">')[1].split("</script>")[0]);
  const simulations = rows.filter(row => row.origin === "sim");
  const real = rows.filter(row => row.origin === "real");
  assert.equal(real.length,3);
  for (const row of real) {
    const path = join(__dirname, "../microring_real_chips/results/examples", row.historic.key + ".json");
    const original = readFileSync(path);
    assert.equal(row.historic.hash,digest(original));
    const saved = JSON.parse(original);
    assert.deepEqual(row.public.x, saved.input.start.initial.x);
    assert.deepEqual(row.public.y, saved.input.start.initial.values);
    assert.deepEqual(row.public.monitor.y, saved.input.start.normalization_monitor.values);
    assert.equal(row.arms.length,5);
    for (const arm of row.arms) {
      const result = saved.group.arms[arm.id].answer;
      assert.equal(arm.original.verdict, result.verdict);
      assert.equal(arm.original.model, result.model);
      assert.equal(arm.original.p_under, result.p_under);
      if (arm.id.startsWith("Q")) {
        const reply = JSON.parse(saved.wire[arm.id+".json"].raw).message.content;
        assert.equal(arm.raw,reply);
      }
    }
  }
  if (simulations.length) {
    const expected = gunzipSync(readFileSync(showcase)).toString().trim().split("\n").map(line => {
      const obj = JSON.parse(line);
      delete obj.judge.power;
      delete obj.judge.complex;
      return {...obj, origin:"sim"};
    });
    assert.equal(simulations.length,expected.length);
    for (const [i,row] of simulations.entries()) assert.deepEqual(row,expected[i]);
  }
  return {
    real_windows:real.length, simulated_groups:new Set(simulations.map(row => row.group)).size,
    paired_plans:rows.length, terminals:rows.reduce((n,r) => n+r.arms.length,0),
    archived_replies:rows.reduce((n,r) => n+new Set(r.arms.filter(arm => arm.raw).map(arm =>
      arm.request_hash || arm.packet || arm.name)).size,0)
  };
}

async function checkControls(page) {
  await page.locator("#origins button").first().click();
  assert.match(await page.textContent("#plotTitle"),/Twayana/);
  assert.match(await page.textContent("#why"),/绕行/);
  assert.match(await page.textContent("#left"),/方向与独立干涉证据不符/);
  await page.click("#isolate");
  assert.equal(await page.isChecked("#show-archive"),false);
  await page.click("#next");
  assert.match(await page.textContent("#plotTitle"),/Ulanov/);
  assert.equal(await page.isChecked("#show-alternative"),true);
  await page.check("#show-mask");
  await page.check("#show-monitor");
  await page.locator("#plot").hover();
  await page.waitForSelector("#tip",{state:"visible"});
  await page.locator("#plot").press("ArrowRight");
  await page.locator("#plot").press("Escape");
  const box = await page.locator("#plot").boundingBox();
  await page.mouse.move(box.x+160,box.y+60);
  await page.mouse.down();
  await page.mouse.move(box.x+520,box.y+65,{steps:5});
  await page.mouse.up();
  await page.waitForFunction(() => !document.getElementById("reset").disabled);
  await page.click("#reset");
  await page.click("#next");
  assert.match(await page.textContent("#plotTitle"),/Xiang/);
  await page.selectOption("#one","Qwen · 扩展表");
  await page.selectOption("#two","阈值规则 · 扩展表");
  assert.match(await page.textContent("#candidates"),/折外/);
  const [download] = await Promise.all([page.waitForEvent("download"),page.click("#download")]);
  const rows = readFileSync(await download.path(),"utf8").trim().split("\n");
  assert.equal(rows.filter(r=>r.startsWith("power,")).length,49);
  assert.equal(rows.filter(r=>r.startsWith("monitor,")).length,16);
  for (const button of await page.locator("#origins button").all()) {
    if (await button.isDisabled()) continue;
    await button.click();
    for (const width of widths) {
      await page.setViewportSize({width,height:900});
      await page.evaluate(() => new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r))));
      assert.equal(await page.evaluate(() => document.documentElement.scrollWidth-innerWidth),0);
    }
  }
}

// Browser context. Render a representative of every observed plan / terminal pair.
function checkPanels() {
  const tested = new Set();
  for (const [key,value] of Object.entries(examples)) {
    if (!(value.k<=value.valid && value.valid<=value.n && Boolean(value.k)===Boolean(value.first)))
      throw Error("Inconsistent example count "+key);
    if (!value.first) continue;
    $("example").value=key;
    $("example").onchange();
    const ref=value.first;
    if (current.group!==ref.group || current.plan!==ref.plan || a.name!==ref.left || b.name!==ref.right)
      throw Error("Broken example anchor "+key);
  }
  for (const row of json) {
    for (const arm of row.arms) {
      const key = [row.origin,row.plan,arm.name].join("/");
      if (tested.has(key)) continue;
      select(row.origin,row.group,row.plan,arm.name);
      if (current !== row || a !== arm || layers[0].points !== row.public)
        throw Error("Incorrect dispatch: "+key);
      if (arm.raw && $("left").querySelector("pre").textContent !== arm.raw)
        throw Error("Altered reply: "+key);
      if (!$("answers").children.length || !$("candidates").querySelector("table"))
        throw Error("Empty panel: "+key);
      if (/\b(NaN|undefined)\b/.test($("scores").textContent + $("basis").textContent))
        throw Error("Invalid presentation: "+key);
      tested.add(key);
    }
  }
  return [...tested];
}

async function main() {
  const html = readFileSync(file);
  const stats = verifyRecords(html.toString());
  const browser = await chromium.launch({channel:"chrome",headless:true});
  try {
    const page = await browser.newPage({viewport:{width:1440,height:1000}});
    const errors = [], online = [];
    page.on("pageerror",e => errors.push(e.message));
    page.on("console",m => {if(m.type()==="error") errors.push(m.text());});
    page.on("request",r => {if(/^https?:/.test(r.url())) online.push(r.url());});
    await page.goto(pathToFileURL(file).href);
    await page.waitForSelector("#answers tr");
    await checkControls(page);
    const rendered = await page.evaluate(checkPanels);
    assert.deepEqual(errors,[]);
    assert.deepEqual(online,[]);
    const receipt = {
      file:basename(file),sha256:digest(html),...stats,chrome:browser.version(),node:process.version,
      playwright:require("playwright/package.json").version,widths,
      checks:["original R1 decisions and replies","public power/monitor values","showcase replay",
              "zoom","hover","keyboard","overlay","CSV","responsive width","terminal switching"],
      distinct_rendered_plan_terminals:rendered.length,rendered,
      http_requests:online.length,browser_errors:errors.length
    };
    console.log(JSON.stringify(receipt,null,2));
  } finally {
    await browser.close();
  }
}
main().catch(error=>{console.error(error);process.exitCode=1});
