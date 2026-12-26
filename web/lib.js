export const $ = (s, el = document) => el.querySelector(s);
export const esc = (s) => String(s ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
export const load = (f) => fetch(`data/${f}.json`).then((r) => r.json());
export const mmss = (s) => `${Math.floor(s / 60)}:${String(Math.floor(s % 60)).padStart(2, "0")}`;
const PLAY = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M5 2.5v15l12.5-7.5z"/></svg>';
const STOP = '<svg viewBox="0 0 20 20" aria-hidden="true"><path d="M4 3h4.4v14H4zM11.6 3H16v14h-4.4z"/></svg>';

// One player for the whole page. It starts at the second the claim points to.
const audio = new Audio();
audio.preload = "none";
let current = null;
export function stopSound() { audio.pause(); current?.idle(); current = null; }
export const nowPlaying = () => ({ src: audio.src, at: audio.currentTime, paused: audio.paused });
window.__player = audio;

export function bars(v) {
  const n = v.bars.length, step = v.seconds / n;
  return `<div class="bars" data-bars aria-hidden="true">${v.bars.map((h, i) => {
    const t = i * step, hot = t + step > v.at && t < v.until;
    return `<i class="${hot ? "hot" : ""}" style="height:${Math.max(5, h * 100)}%"></i>`;
  }).join("")}</div>`;
}
export function player(v, label, small) {
  return `<button class="play" data-play="${esc(v.call)}"><span class="btn">${PLAY}</span><span>${label}<small>${small ?? `opens at ${mmss(v.at)}`}</small></span></button>`;
}
export function wire(root, v, from = v.at) {
  const btn = $(`[data-play="${v.call}"]`, root), strip = $("[data-bars]", root), all = strip ? [...strip.children] : [];
  const me = {
    paint() { const k = (audio.currentTime / v.seconds) * all.length; all.forEach((b, i) => b.classList.toggle("past", i <= k)); },
    idle() { $(".btn", btn).innerHTML = PLAY; all.forEach((b) => b.classList.remove("past")); },
  };
  const start = (sec) => {
    if (current && current !== me) current.idle();
    current = me;
    const src = new URL(`audio/${v.call}.m4a`, location.href).href;
    const go = () => { audio.currentTime = Math.max(0, sec); audio.play().catch(() => {}); $(".btn", btn).innerHTML = STOP; };
    if (audio.src !== src) { audio.src = src; audio.addEventListener("loadedmetadata", go, { once: true }); audio.load(); } else go();
  };
  btn.onclick = () => (current === me && !audio.paused ? stopSound() : start(from));
  if (strip) strip.onclick = (e) => { const r = strip.getBoundingClientRect(); start(((e.clientX - r.left) / r.width) * v.seconds); };
}
audio.ontimeupdate = () => current?.paint?.();
audio.onended = () => stopSound();
export const say = (src) => new Promise((done) => { stopSound(); audio.src = src; audio.onended = () => { audio.onended = () => stopSound(); done(); }; audio.play().catch(() => done()); });

export function line(rows, mark, usual, w = 1060, h = 330) {
  // the score, week by week. One yellow point: the week we look at.
  const lo = Math.min(...rows.map((r) => r.score)) - 4, hi = Math.max(...rows.map((r) => r.score)) + 5, L = 6, R = 74;
  const x = (i) => L + (i * (w - L - R)) / (rows.length - 1), y = (v) => h - 34 - ((v - lo) * (h - 70)) / (hi - lo);
  const at = rows.findIndex((r) => r.week === mark), pts = rows.slice(0, at + 1).map((r, i) => `${x(i)},${y(r.score)}`);
  return `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="The weekly score. It usually is ${Math.round(usual)}, and fell to ${Math.round(rows[at].score)} this week.">
  <line x1="${L}" x2="${w - R + 20}" y1="${y(usual)}" y2="${y(usual)}" stroke="#fff" stroke-opacity=".3" stroke-dasharray="2 7"/>
  <polyline points="${pts.slice(0, -1).join(" ")}" fill="none" stroke="#fff" stroke-width="3.5" stroke-linejoin="round" stroke-linecap="round"/>
  <polyline points="${pts.slice(-2).join(" ")}" fill="none" stroke="#ffd02e" stroke-width="5" stroke-linecap="round"/>
  <circle cx="${x(at)}" cy="${y(rows[at].score)}" r="10" fill="#ffd02e"/>
  <text x="${x(at) + 22}" y="${y(rows[at].score) + 14}" fill="#ffd02e" font-size="42" font-weight="600" letter-spacing="-1.5">${Math.round(rows[at].score)}</text>
  <text x="${L}" y="${y(usual) - 14}" fill="#b9d3c8" font-size="19">usually ${Math.round(usual)}</text></svg>`;
}
