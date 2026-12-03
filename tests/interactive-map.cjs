// Optional browser regression. Run with Node, Playwright and Python available.
const { test } = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
const { pathToFileURL } = require("node:url");
const { chromium } = require("playwright");

test("standalone export preserves research and question links across camera moves", async t => {
  const skill = path.resolve(__dirname, "..");
  const example = path.join(skill, "examples", "sparse-attention-sim");
  const work = fs.mkdtempSync(path.join(os.tmpdir(), "research-map-test-"));
  t.after(() => fs.rmSync(work, { recursive: true, force: true }));
  const output = path.join(work, "map.html");
  execFileSync(process.env.PYTHON || "python", ["-B", "-X", "utf8", path.join(skill, "scripts", "validate_atlas.py"),
    example, "--strict", "--render", output]);

  const browser = await chromium.launch({ executablePath: process.env.CHROME_BIN });
  t.after(() => browser.close());
  const page = await browser.newPage({ viewport: { width: 1050, height: 800 } });
  const errors = [], dependencies = [];
  page.on("pageerror", error => errors.push(error.message));
  page.on("request", request => { if (request.resourceType() !== "document") dependencies.push(request.url()); });
  await page.goto(pathToFileURL(output).href);
  const overview = page.locator("#map-overview");
  const question = overview.locator("[data-overview-issue]").first();
  await question.waitFor();
  const initial = await overview.evaluate(el => ({
    nodes: [...el.querySelectorAll("[data-overview-node]")].map(n => n.dataset.overviewNode).sort(),
    edges: [...el.querySelectorAll(".overview-main-edge")].map(e => e.dataset.fromNode + ">" + e.dataset.toNode).sort(),
    issues: [...el.querySelectorAll("[data-question-id]")].map(e => e.dataset.parentNode + ">" + e.dataset.questionId).sort(),
  }));
  assert.ok(initial.issues.length >= 2 && initial.edges.length >= 1);
  const id = await question.getAttribute("data-overview-issue");
  await question.hover();
  await page.mouse.wheel(0, -400);
  await overview.waitFor({ state: "hidden" });
  await page.waitForFunction(() => !document.querySelector("[data-atlas-ghost]"));
  const detail = await page.evaluate(() => ({
    nodes: [...document.querySelectorAll("#nodes-layer [data-node-id]")].map(n => n.dataset.nodeId).sort(),
    edges: [...document.querySelectorAll("#edges-layer [data-from]")].map(e => e.dataset.from + ">" + e.dataset.to).sort(),
    issues: [...document.querySelectorAll("#issue-edges-layer [data-issue-id]")].map(e => e.dataset.parentId + ">" + e.dataset.issueId).sort(),
  }));
  assert.deepEqual(detail, initial);

  const card = page.locator('.atlas-issue-card[data-issue-id="' + id + '"]');
  const box = await card.boundingBox();
  const x = box.x + box.width/2, y = box.y + box.height/2;
  await page.mouse.move(x, y);
  await page.mouse.down();
  await page.mouse.move(x + 64, y, { steps: 8 });
  await page.mouse.up();
  assert.ok(Math.abs((await card.boundingBox()).x - box.x - 64) < 2);
  assert.equal(await page.locator("#focus-drawer.open").count(), 0);
  await card.click();
  await page.locator("#focus-drawer.open").waitFor();
  assert.deepEqual(errors, []);
  assert.deepEqual(dependencies, []);
});
