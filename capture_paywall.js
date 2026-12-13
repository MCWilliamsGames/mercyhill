#!/usr/bin/env node
/* Capture the unlock paywall of the Mercy Hill Sanatorium STORE build exactly
   as a player (or App Review) meets it: end of Chapter 1 -> blackout's final
   "…" tap -> paywall. iPhone size 430x932 @3x = 1290x2796 (pack standard).
   Output: ../mercyhill-apple-pack/iap-review.png */
"use strict";
const { launch, CDP, openPage, evaluate, sleep } = require("/home/hatch/workspace/your_files/could-i-be-next/build/cdp.js");
const fs = require("fs");
const path = require("path");

const FILE = process.env.HOME + "/workspace/your_files/games-store/mercyhill-build/www/index.html";
const URL = "file://" + FILE;
const OUT = process.env.HOME + "/workspace/your_files/games-store/mercyhill-apple-pack/iap-review.png";
const PROFILE = "/tmp/mh-paywall-profile";
fs.rmSync(PROFILE, { recursive: true, force: true });

(async () => {
  const { proc, wsUrl } = await launch(PROFILE);
  const cdp = new CDP(wsUrl);
  await cdp.connect();
  const { sessionId, errors } = await openPage(cdp, URL);
  const ev = (expr) => evaluate(cdp, sessionId, expr);
  await cdp.send("Emulation.setDeviceMetricsOverride",
    { width: 430, height: 932, deviceScaleFactor: 3, mobile: true }, sessionId);
  await cdp.send("Page.navigate", { url: URL }, sessionId);
  await sleep(900);
  await ev(`S = freshState(); S.screen = 'dark'; S.step = BLACKOUT.length - 1; showTitle = false; render(); true`);
  await sleep(300);
  await ev(`document.querySelector('[data-act="goend"]').click(); true`);
  await sleep(600);
  const open = await ev(`document.getElementById('mh-paywall').style.display === 'flex'`);
  if (!open) { console.error("PAYWALL DID NOT OPEN"); process.exit(1); }
  const r = await cdp.send("Page.captureScreenshot", { format: "png", fromSurface: true }, sessionId);
  fs.writeFileSync(OUT, Buffer.from(r.data, "base64"));
  const jsErrors = (errors || []).filter(e => /error/i.test(e));
  console.log("wrote", OUT, fs.statSync(OUT).size, "bytes; js errors:", jsErrors.length);
  try { proc.kill("SIGKILL"); } catch (e) {}
  fs.rmSync(PROFILE, { recursive: true, force: true });
})().catch(e => { console.error("DRIVER ERROR", e); process.exit(2); });
