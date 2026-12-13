#!/usr/bin/env python3
"""Build the App Store copy of "Mercy Hill Sanatorium" (www/index.html) from

STATUS: the full-game master LANDED Dec 12, 2026 and MASTER_SHA256 below
is set to its verified hash. This game's engine mirrors Murder in One
Night's: there is no goChapter/startScript and no data-xact anywhere in
it. The gate below is anchored to THIS game's real doors, all verified
in the master (see ~/workspace/your_files/mercy-hill-sanatorium/build-report.md):
  - the blackout sequence at the end of Chapter 1 ends on a button
    labeled "…" with data-act="goend", whose handler calls
    startChapter(2) — that tap is the door into Chapter 2;
  - chapter replay on the final end card uses data-act="replay" with
    data-ch="<n>";
  - the title-screen Continue button is data-act="continue" and the
    save (loadSave()) carries .chapter;
  - every later chapter door funnels through startChapter(n), which is
    wrapped as the defense-in-depth net.
After running: verify_gate.js (real save key
mercyhill_full_save_v1 — the full build's SAVE_KEY; the Ch1-only file
used mercyhill_ch1_save_v1) must pass before any upload.
the web master.

The web master (mercy-hill-sanatorium-full.html — the complete game
Matthew approved Dec 12, 2026) is NEVER edited for store changes. This script
applies the store-only patch, sha256-GUARDED: it refuses to run if the
master drifts from the recorded hash.

Patch contents (the game's story content is NOT touched):
  1. UNLOCK GATE + PAYWALL + PURCHASE BRIDGE inserted before </body>:
     - Chapter 1 plays fully free. Every door into Chapters 2–6 is
       gated by ONE non-consumable purchase, "Full Game Unlock"
       (com.mcwilliamsgames.mercyhill.unlock, $5.99):
         a. the final "…" button of the blackout sequence that ends
            Chapter 1 (data-act="goend" — its tap begins Chapter 2),
         b. chapter-replay buttons for Chapters 2–6 on the final end
            card (data-act="replay", data-ch>=2),
         c. the title-screen Continue button when the saved game is
            already in Chapter 2+ (checked via the game's own
            loadSave()),
         d. defense in depth: startChapter(n>=2) itself is wrapped, so
            every chapter door (theory boards, the proof gate) is
            covered even if a tap slips past the interceptor; a blocked
            call simply returns, so a transition can never half-fire.
       A capture-phase click interceptor stops the gated tap, opens
       the paywall (Buy / Restore Purchases / Not Now), and — after a
       successful purchase or restore — re-clicks the very button the
       player tapped, so the night continues exactly where they were.
     - The bridge is cordova-plugin-purchase (fleet pattern, adapted
       from unearth-build): entitlement persists in localStorage
       (mercyhill_unlocked). In a plain browser the bridge is inert: buys
       report "not available", nothing unlocks, no errors.
"""
import hashlib, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
MASTER = "/home/hatch/workspace/your_files/mercy-hill-sanatorium/mercy-hill-sanatorium-full.html"
MASTER_SHA256 = "0078417c201a116c9f5c70a2ad5e791325ccd3e4ff9ddaac0f9937859fe328d6"
OUT = os.path.join(HERE, "www", "index.html")

if MASTER_SHA256.startswith("PENDING"):
    print("REFUSING: the full-game master (mercy-hill-sanatorium-full.html) has not "
          "landed yet, or its sha256 has not been set in this script. See the header.")
    sys.exit(1)
if not os.path.exists(MASTER):
    print(f"REFUSING: master not found at {MASTER}")
    sys.exit(1)
src = open(MASTER, "rb").read()
sha = hashlib.sha256(src).hexdigest()
if sha != MASTER_SHA256:
    print(f"REFUSING: master drifted (sha256 {sha} != {MASTER_SHA256})")
    sys.exit(1)
html = src.decode("utf-8")

# The gate anchors must exist in the master or the patch is meaningless.
# (Adapted to this game's real engine — see the header note.)
for anchor in ['data-act="goend"', 'function startChapter',
               'data-act="replay"', 'data-act="continue"', 'function loadSave']:
    assert anchor in html, f"gate anchor missing from master: {anchor}"

GATE = r"""<style>
.mh-pw{position:fixed;inset:0;z-index:9998;background:rgba(6,8,14,.88);
 display:flex;align-items:center;justify-content:center;padding:20px}
.mh-sheet{background:#141a29;border:1.5px solid #c9a227;border-radius:18px;
 max-width:520px;width:100%;padding:30px 26px;color:#f3ead2;text-align:center;
 box-shadow:0 24px 60px rgba(0,0,0,.6);max-height:92vh;overflow:auto}
.mh-sheet h2{color:#e8c766;margin:0 0 12px;font-size:27px;letter-spacing:.4px}
.mh-sheet p{font-size:16.5px;line-height:1.55;margin:10px 0;color:#e9e0c8}
.mh-sheet .mh-fair{border:1px solid rgba(201,162,39,.55);border-radius:12px;
 padding:10px 14px;font-size:15px;color:#d9c98f;background:rgba(201,162,39,.08)}
.mh-btn{display:block;width:100%;margin:14px 0 0;padding:16px 14px;border-radius:14px;
 border:1.5px solid #c9a227;background:#1d2740;color:#f3ead2;font-size:17.5px;
 font-weight:700;cursor:pointer}
.mh-btn.primary{background:linear-gradient(180deg,#d9ae3a,#b98a1d);color:#191204;border-color:#e8c766}
.mh-btn.ghost{background:transparent;border-color:rgba(201,162,39,.4);font-weight:600}
.mh-status{min-height:22px;font-size:15px;color:#e8c766;margin-top:14px}
</style>
<div class="mh-pw" id="mh-paywall" style="display:none" role="dialog" aria-modal="true" aria-labelledby="mh-pw-title">
  <div class="mh-sheet">
    <h2 id="mh-pw-title">The Night Is Not Over</h2>
    <p>Chapter 1 was the free taste — the storm, the bell, and a good man dead at his desk.
       The rest of the night is waiting: five more chapters, the whole story, and a liar whose story has already moved once.</p>
    <div class="mh-fair">One fair price, the whole story, nothing else to buy. No timers. No ads. Ever.</div>
    <button class="mh-btn primary" id="mh-buy" type="button">Unlock the Full Game — $5.99</button>
    <button class="mh-btn" id="mh-restore" type="button">Restore Purchases</button>
    <button class="mh-btn ghost" id="mh-notnow" type="button">Not Now</button>
    <div class="mh-status" id="mh-status" role="status"></div>
  </div>
</div>
<script>
/* ============ STORE UNLOCK GATE + PURCHASE BRIDGE (store build only) ============
   One non-consumable product: com.mcwilliamsgames.mercyhill.unlock
   ("Full Game Unlock", $5.99). Chapter 1 is fully free; the gate sits
   on the chapter boundary only — the game's story content is untouched.
   Entitlement persists in localStorage (mercyhill_unlocked). In a plain
   browser the bridge is inert — no unlock, no errors. */
(function () {
  var PID = 'com.mcwilliamsgames.mercyhill.unlock';
  var LSKEY = 'mercyhill_unlocked';
  var store = null, APPLE = null, ready = false;
  var pendingBtn = null;

  function lsGet(k, d) { try { var v = localStorage.getItem(k); return v === null ? d : v; } catch (e) { return d; } }
  function lsSet(k, v) { try { localStorage.setItem(k, v); } catch (e) {} }
  function unlocked() { return lsGet(LSKEY, 'false') === 'true'; }

  var pw = document.getElementById('mh-paywall');
  var statusEl = document.getElementById('mh-status');
  function setStatus(msg) { if (statusEl) statusEl.textContent = msg || ''; }
  function openPaywall(btn) { pendingBtn = btn || null; setStatus(''); if (pw) pw.style.display = 'flex'; }
  function closePaywall() { if (pw) pw.style.display = 'none'; }
  function runPending() {
    var b = pendingBtn; pendingBtn = null; closePaywall();
    if (b) setTimeout(function () { b.click(); }, 80);
  }
  function applyUnlock(fromUser) {
    var wasLocked = !unlocked();
    lsSet(LSKEY, 'true');
    if (pw && pw.style.display !== 'none') {
      setStatus('The full game is yours — the night continues.');
      setTimeout(runPending, 900);
    } else if (fromUser && wasLocked) {
      /* silent: ownership found at init/restore with no paywall open */
    }
  }

  /* ---------- the gate: capture-phase click interception ---------- */
  document.addEventListener('click', function (ev) {
    if (unlocked()) return;
    var t = ev.target;
    if (!t || !t.closest) return;
    var hit = null;
    var b1 = t.closest('[data-act="goend"]');
    if (b1) hit = b1;
    if (!hit) {
      var b2 = t.closest('[data-act="replay"]');
      if (b2 && parseInt(b2.getAttribute('data-ch'), 10) >= 2) hit = b2;
    }
    if (!hit) {
      var b3 = t.closest('[data-act="continue"]');
      if (b3) {
        try {
          var s = (typeof loadSave === 'function') ? loadSave() : null;
          if (s && s.chapter >= 2) hit = b3;
        } catch (e) {}
      }
    }
    if (hit) { ev.stopPropagation(); ev.preventDefault(); openPaywall(hit); }
  }, true);

  /* ---------- defense in depth: wrap the chapter door itself ----------
     Every chapter transition in this game funnels through startChapter(n)
     (the goend tap, the theory boards, the proof gate). Blocking n>=2 here
     covers them all; a blocked call returns without touching state, so a
     transition can never half-fire. */
  if (typeof window.startChapter === 'function') {
    var origSC = window.startChapter;
    window.startChapter = function (n) {
      if (n >= 2 && !unlocked()) { openPaywall(null); return; }
      return origSC.apply(this, arguments);
    };
  }

  /* ---------- CdvPurchase bridge (fleet pattern) ---------- */
  var TXT = {
    opening: 'Opening the App Store…', checking: 'Checking with the App Store…',
    none: 'No previous purchase was found on this Apple ID.',
    error: 'The App Store reported a problem. Please try again.',
    startFail: 'The purchase could not be started. Please try again.',
    unavailable: 'Purchases are not available right now.'
  };
  function product() { try { return store.get(PID, APPLE) || store.get(PID); } catch (e) { return null; } }
  function owned() {
    try { if (store.owned && store.owned(PID)) return true; } catch (e) {}
    var p = product();
    return !!(p && p.owned);
  }
  function initStore() {
    if (store) return true;
    if (!window.CdvPurchase) return false;
    var CP = window.CdvPurchase;
    store = CP.store;
    APPLE = CP.Platform.APPLE_APPSTORE;
    try { store.register([{ id: PID, type: CP.ProductType.NON_CONSUMABLE, platform: APPLE }]); } catch (e) {}
    try {
      var w = store.when();
      w.approved(function (tr) {
        try { if (tr.verify) tr.verify(); } catch (e) {}
        try { tr.finish(); } catch (e) {}
        if (owned()) applyUnlock(true);
      });
      if (w.verified) w.verified(function (r) { try { r.finish(); } catch (e) {} if (owned()) applyUnlock(true); });
      if (w.finished) w.finished(function () { if (owned()) applyUnlock(true); });
      if (w.productUpdated) w.productUpdated(function () { if (owned()) applyUnlock(true); });
      if (w.error) w.error(function () { setStatus(TXT.error); });
    } catch (e) {}
    try { if (store.error) store.error(function () { setStatus(TXT.error); }); } catch (e) {}
    try {
      var pr = store.initialize([APPLE]);
      if (pr && pr.then) pr.then(function () { ready = true; if (owned()) applyUnlock(false); }, function () {});
      else { ready = true; }
    } catch (e) { ready = true; }
    try { if (store.ready) store.ready(function () { ready = true; if (owned()) applyUnlock(false); }); } catch (e) {}
    try { store.update(); } catch (e) {}
    return true;
  }
  window.__mhBuy = function () {
    if (!initStore()) { setStatus(TXT.unavailable); return; }
    var p = product();
    var offer = null;
    try { offer = p && p.getOffer ? p.getOffer() : null; } catch (e) {}
    try {
      if (offer && offer.order) { setStatus(TXT.opening); offer.order(); return; }
      if (p && store.order) { setStatus(TXT.opening); store.order(p); return; }
    } catch (e) { setStatus(TXT.startFail); return; }
    try { store.update(); } catch (e) {}
    setStatus(TXT.checking);
    setTimeout(function () {
      var p2 = product();
      try {
        var o2 = p2 && p2.getOffer ? p2.getOffer() : null;
        if (o2 && o2.order) { setStatus(TXT.opening); o2.order(); }
        else setStatus(TXT.startFail);
      } catch (e) { setStatus(TXT.startFail); }
    }, 1600);
  };
  window.__mhRestore = function () {
    if (!initStore()) { setStatus(TXT.unavailable); return; }
    try {
      if (store.restorePurchases) { setStatus(TXT.checking); store.restorePurchases(); }
      else if (store.refresh) { setStatus(TXT.checking); store.refresh(); }
      else { setStatus(TXT.unavailable); return; }
    } catch (e) { setStatus(TXT.error); return; }
    setTimeout(function () { if (owned() || unlocked()) applyUnlock(true); else setStatus(TXT.none); }, 3000);
  };

  var bB = document.getElementById('mh-buy');
  if (bB) bB.addEventListener('click', function () { window.__mhBuy(); });
  var bR = document.getElementById('mh-restore');
  if (bR) bR.addEventListener('click', function () { window.__mhRestore(); });
  var bN = document.getElementById('mh-notnow');
  if (bN) bN.addEventListener('click', function () { pendingBtn = null; closePaywall(); });

  var tries = 0;
  var iv = setInterval(function () { tries++; if (initStore() || tries > 20) clearInterval(iv); }, 300);
  document.addEventListener('deviceready', function () { initStore(); }, false);
  initStore();
})();
</script>
</body>"""

n = html.count("</body>")
assert n == 1, f"</body> count {n} != 1"
html = html.replace("</body>", GATE, 1)

os.makedirs(os.path.dirname(OUT), exist_ok=True)
open(OUT, "w").write(html)
print(f"wrote {OUT} ({len(html)} bytes) sha256 {hashlib.sha256(html.encode()).hexdigest()}")
