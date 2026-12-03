// Exercise the HTML editor against the exact sidecar used by the generator.
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
const { chromium } = require("playwright");

for (const source of ["new workspace", "sparse example"]) {
  test("save and reopen the issue ledger of a " + source, async t => {
    const skill = path.resolve(__dirname, "..");
    const project = fs.mkdtempSync(path.join(os.tmpdir(), "atlas-save-"));
    t.after(() => fs.rmSync(project, { recursive: true, force: true }));
    const render = (...args) => execFileSync(process.env.PYTHON || "python",
      ["-B", "-X", "utf8", path.join(skill, "scripts", "validate_atlas.py"), ...args]);
    if (source === "new workspace") render("--init", project);
    else fs.cpSync(path.join(skill, "examples", "sparse-attention-sim"), project, { recursive: true });

    const dir = path.join(project, ".research-map");
    const file = path.join(dir, "issues.json");
    const html = path.join(project, "atlas.html");
    const before = fs.readFileSync(file, "utf8");
    const original = JSON.parse(before);
    render(project, "--strict", "--render", html);
    const browser = await chromium.launch({ executablePath: process.env.CHROME_BIN });
    t.after(() => browser.close());
    const page = await browser.newPage({ reducedMotion: "reduce" });
    page.setDefaultTimeout(6000);
    const errors = [];
    page.on("pageerror", e => errors.push(e.message));
    // The browser's private filesystem provides a real FileSystemFileHandle
    // without an OS dialog. Fulfil the secure origin locally; no server is used.
    const url = "http://localhost/atlas.html";
    await page.route(url, route => route.fulfill({
      contentType: "text/html; charset=utf-8", body: fs.readFileSync(html),
    }));
    await page.goto(url);
    await page.waitForSelector("[data-overview-node]");
    await page.evaluate(async bytes => {
      const root = await navigator.storage.getDirectory();
      window.testHandle = await root.getFileHandle("issues.json", { create: true });
      const stream = await window.testHandle.createWritable();
      await stream.write(bytes);
      await stream.close();
      window.showSaveFilePicker = async () => window.testHandle;
    }, before);
    await page.locator("#issue-list-btn").click();
    await page.getByText("＋ 记录问题", { exact: true }).click();
    await page.locator("#issue-field-node").selectOption({ index: 1 });
    await page.fill("#issue-field-title", "样本覆盖检查");
    await page.fill("#issue-field-question", "评估是否覆盖新增条件？");
    await page.fill("#issue-field-source", "复核记录");
    await page.click("#issue-save");
    await page.waitForFunction(() => document.getElementById("issue-notice")?.textContent.includes("已写入"));
    const saved = await page.evaluate(async () => (await window.testHandle.getFile()).text());
    const revised = JSON.parse(saved);
    assert.deepEqual(revised.issues.slice(0, -1), original.issues);
    assert.equal(revised.issues.at(-1).title, "样本覆盖检查");
    // A later revision on disk must still be protected.
    await page.getByText("记进展", { exact: true }).click();
    await page.fill("#issue-field-note", "复核样本");
    await page.evaluate(async bytes => {
      const stream = await window.testHandle.createWritable();
      await stream.write(bytes);
      await stream.close();
    }, before);
    await page.click("#issue-save");
    await page.waitForFunction(() => document.getElementById("issue-save-message").textContent.includes("不同"));
    assert.equal(await page.evaluate(async () => (await window.testHandle.getFile()).text()), before);
    fs.writeFileSync(file, saved, "utf8");
    render(project, "--strict", "--render", html);
    await page.reload();
    await page.locator("#focus-drawer.open .fd-title").filter({ hasText:"样本覆盖检查" }).waitFor();
    await page.locator('[data-overview-issue="' + revised.issues.at(-1).id + '"]').waitFor({state:"attached"});
    assert.deepEqual(errors, []);
  });
}
