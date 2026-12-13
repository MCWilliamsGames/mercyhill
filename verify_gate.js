#!/usr/bin/env node
/* Gate verification for the Mercy Hill Sanatorium STORE build (www/index.html).
   Adapted from couldibenext-build/verify_gate.js to this game's real engine
   (the full build does NOT mirror the sister game):
     - the door into Chapter 2 is the blackout sequence's final "…" button,
       [data-act="goend"], whose handler calls startChapter(2);
     - chapter replay uses [data-act="replay"][data-ch];
     - the title Continue is [data-act="continue"], save carries .chapter;
     - every chapter door funnels through startChapter(n) (the wrapped net).
   Save key is the full build's own SAVE_KEY: mercyhill_full_save_v1.
   Proves: goend gated, Buy inert in a plain browser, Not Now closes, a
   (simulated) purchase lets the very same tap through, Continue-restore
   into Ch2+ is gated, replay of Ch2+ is gated, and the startChapter net
   holds without half-firing. Zero JS errors required. */
"use strict";
const { launch, CDP, openPage, evaluate, sleep } = require("/home/hatch/workspace/your_files/could-i-be-next/build/cdp.js");
const fs = require("fs");

const FILE = process.env.HOME + "/workspace/your_files/games-store/mercyhill-build/www/index.html";
const URL = "file://" + FILE;
const PROFILE = "/tmp/mh-gate-profile";
fs.rmSync(PROFILE, { recursive: true, force: true });

const results = [];
function check(name, ok, extra) {
  results.push({ name, ok: !!ok, extra: extra || "" });
  console.log((ok ? "PASS" : "FAIL") + "  " + name + (extra ? "  — " + extra : ""));
}

async function main() {
  const { proc, wsUrl } = await launch(PROFILE);
  const cdp = new CDP(wsUrl);
  await cdp.connect();
  const { sessionId, errors } = await openPage(cdp, URL);
  const ev = (expr) => evaluate(cdp, sessionId, expr);
  await sleep(600);

  check("T1 title loads", await ev(`document.body.innerText.indexOf('MERCY HILL SANATORIUM') >= 0`));

  // T2: render the blackout's final step (end of Ch1) and tap the "…" door
  await ev(`S = freshState(); S.screen = 'dark'; S.step = BLACKOUT.length - 1; showTitle = false; render(); true`);
  await sleep(200);
  check("T2a blackout final step shows the goend door", await ev(`!!document.querySelector('[data-act="goend"]')`));
  await ev(`document.querySelector('[data-act="goend"]').click(); true`);
  await sleep(200);
  check("T2b paywall opened", await ev(`document.getElementById('mh-paywall').style.display === 'flex'`));
  check("T2c still in chapter 1", await ev(`S.chapter === 1 && S.screen === 'dark'`));

  // T3: Buy in a plain browser is inert
  await ev(`document.getElementById('mh-buy').click(); true`);
  await sleep(300);
  check("T3a buy reports unavailable in browser", await ev(`document.getElementById('mh-status').textContent.indexOf('not available') >= 0`));
  check("T3b still locked", await ev(`localStorage.getItem('mercyhill_unlocked') !== 'true'`));

  // T4: Not Now closes the paywall
  await ev(`document.getElementById('mh-notnow').click(); true`);
  await sleep(150);
  check("T4 paywall closed", await ev(`document.getElementById('mh-paywall').style.display === 'none'`));

  // T5: simulate the purchase entitlement, re-tap the same door -> Ch2 begins
  await ev(`localStorage.setItem('mercyhill_unlocked', 'true'); true`);
  await ev(`document.querySelector('[data-act="goend"]').click(); true`);
  await sleep(300);
  check("T5 unlocked tap reaches chapter 2", await ev(`S.chapter === 2`), await ev(`'chapter=' + S.chapter + ' screen=' + S.screen`));

  // T6: Continue-restore into a later chapter is gated while locked.
  // Seed a REAL chapter-3 save via the game's own startChapter, then reload.
  await ev(`localStorage.setItem('mercyhill_unlocked', 'true'); S = freshState(); showTitle = false; startChapter(2); startChapter(3); render(); true`);
  await sleep(200);
  check("T6a real ch3 save seeded", await ev(`loadSave() && loadSave().chapter === 3`));
  await cdp.send("Page.navigate", { url: URL }, sessionId);
  await sleep(800);
  await ev(`localStorage.removeItem('mercyhill_unlocked'); true`);
  check("T6b title offers Continue", await ev(`!!document.querySelector('[data-act="continue"]')`));
  await ev(`document.querySelector('[data-act="continue"]').click(); true`);
  await sleep(200);
  check("T6c restore gated by paywall", await ev(`document.getElementById('mh-paywall').style.display === 'flex' && showTitle === true`));
  await ev(`localStorage.setItem('mercyhill_unlocked', 'true'); document.getElementById('mh-notnow').click(); true`);
  await sleep(150);
  await ev(`document.querySelector('[data-act="continue"]').click(); true`);
  await sleep(300);
  check("T6d after unlock, Continue restores ch3", await ev(`S.chapter === 3`), await ev(`'chapter=' + S.chapter`));

  // T7: replay of a later chapter from the final end card is gated
  await ev(`S = freshState(); showTitle = false; startChapter(2); startChapter(3); S.screen = 'fullend'; S.done = true; render(); true`);
  await sleep(200);
  await ev(`localStorage.removeItem('mercyhill_unlocked'); true`);
  check("T7a final end card renders replay buttons", await ev(`!!document.querySelector('[data-act="replay"][data-ch="3"]')`));
  await ev(`document.querySelector('[data-act="replay"][data-ch="3"]').click(); true`);
  await sleep(200);
  check("T7b replay gated by paywall", await ev(`document.getElementById('mh-paywall').style.display === 'flex'`));
  await ev(`document.getElementById('mh-notnow').click(); true`);

  // T8: defense-in-depth net — direct startChapter(4) while locked
  await ev(`S = freshState(); showTitle = false; render(); true`);
  await sleep(150);
  await ev(`startChapter(4); true`);
  await sleep(150);
  check("T8a startChapter(4) blocked, paywall open", await ev(`S.chapter === 1 && document.getElementById('mh-paywall').style.display === 'flex'`));
  check("T8b blocked call did not half-fire", await ev(`S.screen === 'arrival' && S.cut === null`));

  const jsErrors = (errors || []).filter(e => /error/i.test(e));
  check("T9 zero JS errors", jsErrors.length === 0, jsErrors.slice(0, 3).join(" | "));

  const failed = results.filter(r => !r.ok);
  console.log(`\n${results.length - failed.length}/${results.length} checks passed`);
  try { proc.kill("SIGKILL"); } catch (e) {}
  process.exit(failed.length ? 1 : 0);
}
main().catch(e => { console.error("DRIVER ERROR", e); process.exit(2); });
