// Lab-only organiser bot: logs into the pretalx backend and opens one proposal, like an organiser would.
// Prints whether the lab proof script ran (html[data-lab-proof]) and which /media/ URLs the page loaded.
// Usage: node organiser_bot.js --base http://127.0.0.1:8101 --code ABC123 [--screenshot out.png]
const { chromium } = require("playwright");
const arg = (k, d) => { const i = process.argv.indexOf(k); return i > 0 ? process.argv[i + 1] : d; };
const base = arg("--base"), code = arg("--code"), event = arg("--event", "labcon"), shot = arg("--screenshot");
const ALLOWED = new Set(["127.0.0.1", "localhost", "pretalx-vulnerable", "pretalx-patched"]);
if (!ALLOWED.has(new URL(base).hostname)) { console.error("refusing non-lab target"); process.exit(2); }

(async () => {
  const browser = await chromium.launch();
  const page = await browser.newPage();
  const media = [], csp = [];
  page.on("request", (r) => { if (r.url().includes("/media/")) media.push(new URL(r.url()).pathname); });
  page.on("console", (m) => { if (m.text().includes("Content Security Policy")) csp.push(m.text()); });
  await page.goto(`${base}/orga/login/`);
  await page.fill("input[name=login_email]", "organiser@lab.test");
  await page.fill("input[name=login_password]", "lab-organiser-pw");
  await Promise.all([page.waitForNavigation(), page.locator("button.btn-success").first().click()]);
  await page.goto(`${base}/orga/event/${event}/submissions/${code}/`, { waitUntil: "networkidle" });
  await page.waitForTimeout(1500);
  const proof = await page.evaluate(() => document.documentElement.getAttribute("data-lab-proof"));
  const gadgets = await page.evaluate(() => document.querySelectorAll("[data-hx-get]").length);
  if (shot) await page.screenshot({ path: shot, fullPage: true });
  console.log(`[organiser] opened ${new URL(page.url()).pathname} title=${JSON.stringify(await page.title())}`);
  console.log(`[organiser] data-hx-get elements in DOM: ${gadgets}`);
  console.log(`[organiser] media requests: ${JSON.stringify(media)}`);
  for (const c of csp) console.log(`[organiser] CSP: ${c.slice(0, 160)}`);
  console.log("RESULT:", proof ? "SCRIPT EXECUTED in organiser session" : "no script execution");
  await browser.close();
})();
