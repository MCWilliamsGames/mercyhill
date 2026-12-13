#!/usr/bin/env node
/* Capture the 5+5 store screenshots for Mercy Hill Sanatorium from the
   gated store build (Chapter 1 content identical to the master).
   iPhone: 430x932 @3x = 1290x2796. iPad: 1024x1366 @2x = 2048x2732. */
"use strict";
const { launch, CDP, openPage, evaluate, sleep } = require("/home/hatch/workspace/your_files/mercy-hill-sanatorium/build/cdp.js");
const fs = require("fs");
const FILE = process.env.HOME + "/workspace/your_files/games-store/mercyhill-build/www/index.html";
const URL = "file://" + FILE;
const PACK = process.env.HOME + "/workspace/your_files/games-store/mercyhill-apple-pack";
const PROFILE = "/tmp/mh-shots-profile";
fs.rmSync(PROFILE, { recursive: true, force: true });

const SHOTS = [
  ["shot-1", `showTitle = true; S = null; render(); true`],                                            // title / cover
  ["shot-2", `S = freshState(); showTitle = false; S.screen = 'meet'; render(); true`],                 // meet the household
  ["shot-3", `S = freshState(); showTitle = false; S.screen = 'search'; S.room = 'office'; render(); true`], // search the office
  ["shot-4", `S = freshState(); showTitle = false; S.screen = 'search'; S.room = 'dispensary'; ov = 'notebook'; render(); true`], // notebook
  ["shot-5", `localStorage.setItem('mercyhill_unlocked','true'); S = freshState(); showTitle = false; startChapter(2); S.screen='hub'; S.cut=null; ov=null; render(); true`], // chapter 2 hub
];

(async () => {
  const { proc, wsUrl } = await launch(PROFILE);
  const cdp = new CDP(wsUrl);
  await cdp.connect();
  const { sessionId, errors } = await openPage(cdp, URL);
  const ev = (expr) => evaluate(cdp, sessionId, expr);
  async function shoot(name, w, h, sf) {
    await cdp.send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: sf, mobile: true }, sessionId);
    await cdp.send("Page.navigate", { url: URL }, sessionId);
    await sleep(900);
    for (const [n, setup] of SHOTS) {
      if (n !== name && !name.startsWith("ipad")) continue;
    }
  }
  async function runSet(prefix, w, h, sf) {
    await cdp.send("Emulation.setDeviceMetricsOverride", { width: w, height: h, deviceScaleFactor: sf, mobile: true }, sessionId);
    await cdp.send("Page.navigate", { url: URL }, sessionId);
    await sleep(900);
    for (const [n, setup] of SHOTS) {
      await ev(`localStorage.removeItem('mercyhill_unlocked'); true`);
      await ev(setup);
      await sleep(450);
      const r = await cdp.send("Page.captureScreenshot", { format: "png", fromSurface: true }, sessionId);
      const out = PACK + "/" + (prefix === "ipad" ? n.replace("shot", "ipad-shot") : n) + ".png";
      fs.writeFileSync(out, Buffer.from(r.data, "base64"));
      console.log("wrote", out, fs.statSync(out).size);
    }
  }
  await runSet("iphone", 430, 932, 3);
  await runSet("ipad", 1024, 1366, 2);
  const jsErrors = (errors || []).filter(e => /error/i.test(e));
  console.log("js errors:", jsErrors.length, jsErrors.slice(0,2));
  try { proc.kill("SIGKILL"); } catch (e) {}
  fs.rmSync(PROFILE, { recursive: true, force: true });
})().catch(e => { console.error("DRIVER ERROR", e); process.exit(2); });
