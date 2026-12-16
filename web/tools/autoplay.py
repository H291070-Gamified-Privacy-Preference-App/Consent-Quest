#!/usr/bin/env python3
"""Bot playtest for the web build (the twin of tools/autoplay.py).

A headless Chrome opens the built game, a bot plays a mode end to end, and every
observation and profile it saved is written to disk so the contract's validate.py
can check it.

    npm run build
    python tools/autoplay.py shift --shots shots/ --out test-output/
    python tools/autoplay.py shift --nights skip
    python tools/autoplay.py education --chapter level4.json --banner accept
    python tools/autoplay.py calibrate

Needs: pip install playwright && playwright install chromium   (or a local Chrome: --chrome)
"""
import argparse
import functools
import http.server
import json
import socketserver
import sys
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent.parent

BOT_JS = r"""
async ({mode, chapter, nights, seed, maxSteps, shots}) => {
  const images = [];
  const app = window.__cq.app;
  let s = seed >>> 0;
  const rnd = () => { s = (s * 1664525 + 1013904223) >>> 0; return s / 4294967296; };
  const tick = (n=1) => { for (let i=0;i<n;i++) app.step(1/60); };
  const wait = () => new Promise(r => setTimeout(r, 0));
  const kinds = [];
  const click = (b) => app.dispatch({type:'mousedown', pos:[b.rect.x + Math.floor(b.rect.w/2), b.rect.y + Math.floor(b.rect.h/2)], button:0});
  const items = (sc) => { const b = sc.buttons; if (!b) return []; return (b.items ?? b).filter(x => x.enabled); };
  // enter the mode from the title screen
  const pick = (value) => { const b = items(app.scene).find(x => x.value === value); click(b); };
  pick(mode === 'education' ? 'learn' : mode);
  for (let i=0;i<20;i++) { await wait(); tick(); }
  if (mode === 'education') {
    const b = items(app.scene).find(x => x.value === chapter);
    click(b);
    for (let i=0;i<20;i++) { await wait(); tick(); }
  }
  const stop = mode === 'education' ? ['ChapterSelect'] : ['ResultsScene', 'TitleScene'];
  let last = '';
  for (let step=0; step<maxSteps; step++) {
    const sc = app.scene;
    const state = sc.state ?? sc.mode ?? sc.page ?? '';
    const kind = `${sc.id}_${state}`;
    if (kind !== last) {
      kinds.push(kind); last = kind;
      if (shots && !['arrive', 'leave', 'leaving'].includes(sc.state)) {
        for (let k = 0; k < 400 && sc.box && !sc.box.done; k++) tick();
        tick(20);
        images.push([kind, app.canvas.toDataURL('image/png')]);
      }
    }
    if (stop.includes(sc.id) && step > 0) return {finished: true, steps: step, kinds, images};
    let live = items(sc);
    if (sc.id === 'GateLogScene' && live.length === 2) {
      const want = nights === 'skip' ? 'skip' : nights === 'walk' ? 'night' : (rnd() < 0.5 ? 'skip' : 'night');
      live = live.filter(x => x.value === want);
    }
    if (sc.id === 'ResultsScene') live = live.filter(x => x.value === 'menu');
    if (live.length) click(live[Math.floor(rnd() * live.length)]);
    else if (sc.state === 'walk' && sc.autopilot) sc.autopilot();
    else app.dispatch({type:'keydown', key:'z'});
    tick(4);
    if (step % 5 === 0) await wait();
  }
  return {finished: false, kinds, images};
}
"""


def serve(directory, port):
    class Quiet(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a):
            pass
    handler = functools.partial(Quiet, directory=str(directory))
    socketserver.TCPServer.allow_reuse_address = True
    httpd = socketserver.TCPServer(("127.0.0.1", port), handler)
    threading.Thread(target=httpd.serve_forever, daemon=True).start()
    return httpd


def dump_storage(page):
    return page.evaluate("""() => { const o = {}; for (let i=0;i<localStorage.length;i++) { const k = localStorage.key(i); o[k] = JSON.parse(localStorage.getItem(k)); } return o; }""")


def write_output(store, out: Path):
    out.mkdir(parents=True, exist_ok=True)
    files = []
    for s in store.get("cq.sessions", []):
        sid = s["session_id"]
        obs = store.get(f"cq.obs.{sid}", [])
        if not obs:
            continue
        d = out / sid
        d.mkdir(exist_ok=True)
        p = d / "observations.jsonl"
        p.write_text("".join(json.dumps(o, ensure_ascii=False) + "\n" for o in obs))
        files.append(p)
        prof = store.get(f"cq.profile.{sid}")
        if prof:
            q = d / "profile.json"
            q.write_text(json.dumps(prof, indent=2, ensure_ascii=False))
            files.append(q)
    if store.get("cq.education_log"):
        (out / "education_log.jsonl").write_text("".join(json.dumps(r) + "\n" for r in store["cq.education_log"]))
    if store.get("cq.banner"):
        (out / "consent_banner.json").write_text(json.dumps(store["cq.banner"], indent=2))
    return files


def main():
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=["education", "shift", "calibrate"])
    p.add_argument("--chapter", default="level1.json")
    p.add_argument("--nights", choices=["walk", "skip", "random"], default="walk")
    p.add_argument("--banner", choices=["none", "accept", "reject", "custom"], default="none",
                   help="answer the opening banner first (default: skip it, like ?test)")
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--shots", default=None)
    p.add_argument("--out", default="test-output")
    p.add_argument("--chrome", default=None, help="path to a Chrome/Chromium binary")
    p.add_argument("--port", type=int, default=4173)
    p.add_argument("--max-steps", type=int, default=6000)
    a = p.parse_args()

    dist = ROOT / "dist"
    if not (dist / "index.html").exists():
        sys.exit("Build first: npm run build")
    httpd = serve(dist, a.port)
    url = f"http://127.0.0.1:{a.port}/index.html?test&seed={a.seed}" + ("&banner" if a.banner != "none" else "")
    shots = Path(a.shots) if a.shots else None
    if shots:
        shots.mkdir(parents=True, exist_ok=True)
    errors = []
    with sync_playwright() as pw:
        kw = {"executable_path": a.chrome} if a.chrome else {}
        browser = pw.chromium.launch(**kw)
        page = browser.new_page(viewport={"width": 1280, "height": 720})
        page.on("console", lambda m: errors.append(m.text) if m.type == "error" and "favicon" not in m.text else None)
        page.on("response", lambda r: errors.append(f"404 {r.url}") if r.status == 404 and "favicon" not in r.url else None)
        page.on("pageerror", lambda e: errors.append(str(e)))
        page.goto(url)
        page.wait_for_function("window.__cq && window.__cq.app")
        if a.banner != "none":
            page.wait_for_selector(".qb-bar")
            if shots:
                page.screenshot(path=str(shots / "banner_0_bar.png"))
            if a.banner == "accept":
                page.click(".qb-bar .qb-primary")
            else:
                page.click("text=Manage options")
                if shots:
                    page.screenshot(path=str(shots / "banner_1_manage.png"))
                if a.banner == "reject":
                    page.click("[data-tab=terms]")
                    page.eval_on_selector(".qb-body", "el => el.scrollTop = el.scrollHeight / 3")
                    page.wait_for_timeout(1200)
                    if shots:
                        page.screenshot(path=str(shots / "banner_2_terms.png"))
                    page.click(".qb-reject")
                else:
                    page.uncheck("[data-purpose=p_ads]")
                    page.click("[data-tab=li]")
                    page.click("[data-li=li_contacts]")
                    page.click("text=Save my choices")
            page.wait_for_function("!document.querySelector('#qb-root')")
        page.wait_for_timeout(300)
        if shots:
            page.screenshot(path=str(shots / f"{a.mode}_000_title.png"))
        res = page.evaluate(BOT_JS, {"mode": a.mode, "chapter": a.chapter, "nights": a.nights,
                                     "seed": a.seed, "maxSteps": a.max_steps, "shots": bool(shots)})
        if shots:
            import base64
            for i, (kind, url) in enumerate(res["images"]):
                (shots / f"{a.mode}_{i + 1:03d}_{kind}.png").write_bytes(base64.b64decode(url.split(",", 1)[1]))
        store = dump_storage(page)
        browser.close()
    httpd.shutdown()
    files = write_output(store, Path(a.out))
    print(f"{a.mode}: {'finished' if res['finished'] else 'DID NOT FINISH'} after {res.get('steps')} steps")
    print("  scenes:", " > ".join(dict.fromkeys(res["kinds"])))
    print("  wrote:", ", ".join(str(f) for f in files) or "(nothing)")
    if errors:
        print("  browser errors:\n   ", "\n    ".join(errors[:10]))
    if not res["finished"] or errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
