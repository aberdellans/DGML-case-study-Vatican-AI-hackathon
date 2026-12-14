// Render a motion page to numbered frames, deterministically.
//   node frames.mjs <index.html> <outdir> [fps] [scenes,comma] [maxFramesPerScene]
// Each scene is played from 0 to its duration on a frozen clock: every frame sets all
// animations to the frame's time, fires the page's timed callbacks, and catches the
// CSS transitions those callbacks start. Scenes change by a hard cut, as in the page.
import { spawn } from "node:child_process";
import { mkdtempSync, mkdirSync, readFileSync, writeFileSync, existsSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join, resolve } from "node:path";
import { pathToFileURL } from "node:url";

const [html, out, fpsArg, scenesArg, maxArg] = process.argv.slice(2);
const FPS = +(fpsArg || 30);
const MAX = maxArg ? +maxArg : Infinity;
mkdirSync(out, { recursive: true });

const CHROME = "/Applications/Google Chrome.app/Contents/MacOS/Google Chrome";
const prof = mkdtempSync(join(process.env.TMPDIR || tmpdir(), "chrome-frames-"));
const chrome = spawn(CHROME, ["--headless=new", "--remote-debugging-port=0", `--user-data-dir=${prof}`,
  "--window-size=1920,1080", "--hide-scrollbars", "--force-device-scale-factor=1", "--disable-gpu",
  "--no-first-run", "--no-default-browser-check", "about:blank"], { stdio: "ignore" });

const sleep = ms => new Promise(r => setTimeout(r, ms));
let port;
for (let i = 0; i < 100 && !port; i++) {
  const f = join(prof, "DevToolsActivePort");
  if (existsSync(f)) port = readFileSync(f, "utf8").split("\n")[0];
  else await sleep(100);
}
if (!port) throw new Error("Chrome did not start");
const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
const ws = new WebSocket(targets.find(t => t.type === "page").webSocketDebuggerUrl);
await new Promise((r, j) => { ws.onopen = r; ws.onerror = j; });

let seq = 0; const waiting = new Map(); const events = [];
ws.onmessage = m => { const d = JSON.parse(m.data);
  if (d.id && waiting.has(d.id)) { const { res, rej } = waiting.get(d.id); waiting.delete(d.id);
    d.error ? rej(new Error(JSON.stringify(d.error))) : res(d.result); }
  else if (d.method) events.push(d); };
const cdp = (method, params = {}) => new Promise((res, rej) => { const id = ++seq; waiting.set(id, { res, rej });
  ws.send(JSON.stringify({ id, method, params })); });
async function ev(expr) {
  const r = await cdp("Runtime.evaluate", { expression: expr, awaitPromise: true, returnByValue: true });
  if (r.exceptionDetails) throw new Error(r.exceptionDetails.exception?.description || r.exceptionDetails.text);
  return r.result.value;
}

await cdp("Page.enable"); await cdp("Runtime.enable");
await cdp("Emulation.setDeviceMetricsOverride", { width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false });
await cdp("Page.navigate", { url: pathToFileURL(resolve(html)).href + "?hold#1" });
for (let i = 0; i < 100 && !events.some(e => e.method === "Page.loadEventFired"); i++) await sleep(100);
await ev("document.fonts.ready.then(()=>true)");

// The frozen clock, injected into the page.
await ev(`(()=>{
  document.getElementById("hint").style.display="none";
  const raf2=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(r)));
  let own=new Set(), born=new Map(), fired=new Set(), t0=0;
  window.__begin=i=>{ show(i); anims.forEach(a=>a.pause()); own=new Set(anims); fired=new Set(); born=new Map(); t0=0;
    return SC.map(s=>s.dur); };
  window.__seek=async t=>{
    // timed callbacks, in order, once each
    const due=anims.filter(a=>a.onfinish&&!fired.has(a)&&a.effect.getTiming().duration<=t)
      .sort((x,y)=>x.effect.getTiming().duration-y.effect.getTiming().duration);
    for(const a of due){fired.add(a); t0=a.effect.getTiming().duration; a.onfinish.call(a);}
    anims.forEach(a=>{a.pause(); a.currentTime=t;});
    // CSS transitions started by those callbacks, or by show() itself
    document.getAnimations().forEach(a=>{ if(own.has(a))return;
      if(!born.has(a))born.set(a,Math.min(t0,t)); a.pause(); a.currentTime=Math.max(0,t-born.get(a)); });
    await raf2(); return true; };
  return true; })()`);

const durs = await ev("SC.map(s=>s.dur)");
const scenes = scenesArg ? scenesArg.split(",").map(Number) : durs.map((_, i) => i + 1);
let n = 0; const t0 = Date.now();
for (const sn of scenes) {
  await ev(`(__begin(${sn - 1}),true)`);
  const frames = Math.min(MAX, Math.round(durs[sn - 1] * FPS / 1000));
  for (let f = 0; f < frames; f++) {
    await ev(`__seek(${(f * 1000 / FPS).toFixed(3)})`);
    const shot = await cdp("Page.captureScreenshot", { format: "jpeg", quality: 95, optimizeForSpeed: true });
    writeFileSync(join(out, `f${String(n).padStart(5, "0")}.jpg`), Buffer.from(shot.data, "base64"));
    n++;
  }
  console.log(`scene ${sn}: ${frames} frames, ${n} total, ${((Date.now() - t0) / 1000).toFixed(0)} s`);
}
writeFileSync(join(out, "meta.json"), JSON.stringify({ fps: FPS, frames: n, scenes, durs }));
ws.close(); chrome.kill();
await sleep(300); try { rmSync(prof, { recursive: true, force: true }); } catch {}
console.log("done", n, "frames");
