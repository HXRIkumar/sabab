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
export function wire(root, v, from = v.at, to = null, done = null) {
  const btn = $(`[data-play="${v.call}"]`, root), strip = $("[data-bars]", root), all = strip ? [...strip.children] : [];
  const me = {
    paint() { const k = (audio.currentTime / v.seconds) * all.length; all.forEach((b, i) => b.classList.toggle("past", i <= k)); },
    idle() { $(".btn", btn).innerHTML = PLAY; all.forEach((b) => b.classList.remove("past")); },
  };
  const start = (sec, end = null) => {
    me.to = end;
    if (current && current !== me) current.idle();
    current = me;
    const src = new URL(`audio/${v.call}.m4a`, location.href).href;
    const go = () => {
      $(".btn", btn).innerHTML = STOP;
      audio.addEventListener("seeked", () => audio.play().catch(() => {}), { once: true });
      audio.currentTime = Math.max(0, sec);
    };
    if (audio.src !== src) { audio.src = src; audio.addEventListener("loadedmetadata", go, { once: true }); audio.load(); } else go();
  };
  btn.onclick = () => (current === me && !audio.paused ? stopSound() : start(from, to));
  me.done = done;
  if (strip) strip.onclick = (e) => { const r = strip.getBoundingClientRect(); start(((e.clientX - r.left) / r.width) * v.seconds); };
}
audio.ontimeupdate = () => {
  current?.paint?.();
  if (current?.to && !audio.paused && audio.currentTime >= current.to) { const { done } = current; stopSound(); done?.(); }
};
audio.onended = () => stopSound();
export const say = (src) => new Promise((done) => { stopSound(); audio.src = src; audio.onended = () => { audio.onended = () => stopSound(); done(); }; audio.play().catch(() => done()); });

export function line(rows, usual) {
  // the score, week by week, up to the week we look at. Drawn for the width it gets, so it stays readable on a phone.
  const w = Math.min(1180, innerWidth - 44), h = Math.max(210, Math.min(330, innerHeight * 0.34)), R = w < 600 ? 62 : 100, big = w < 600 ? 40 : 64;
  const lo = Math.min(...rows.map((r) => r.score)) - 3, hi = Math.max(...rows.map((r) => r.score), usual) + 3;
  const x = (i) => 4 + (i * (w - 4 - R)) / (rows.length - 1), y = (v) => h - 12 - ((v - lo) * (h - 40)) / (hi - lo), n = rows.length - 1, pts = rows.map((r, i) => `${x(i)},${y(r.score)}`);
  return `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="The weekly score. It is usually ${Math.round(usual)}, and fell to ${Math.round(rows[n].score)} this week.">
  <polyline points="${pts.slice(0, -1).join(" ")}" fill="none" stroke="#fff" stroke-width="4" stroke-linejoin="round" stroke-linecap="round"/>
  <polyline points="${pts.slice(-2).join(" ")}" fill="none" stroke="#ffd02e" stroke-width="6" stroke-linecap="round"/>
  ${rows.slice(0, -1).map((r, i) => `<circle cx="${x(i)}" cy="${y(r.score)}" r="5" fill="#fff"/><text x="${x(i)}" y="${y(r.score) - 16}" fill="#b9d3c8" font-size="${w < 600 ? 15 : 20}" text-anchor="${i ? "middle" : "start"}">${Math.round(r.score)}</text>`).join("")}
  <circle cx="${x(n)}" cy="${y(rows[n].score)}" r="11" fill="#ffd02e"/>
  <text x="${x(n) + 20}" y="${y(rows[n].score) + big / 3}" fill="#ffd02e" font-size="${big}" font-weight="600" letter-spacing="-2">${Math.round(rows[n].score)}</text></svg>`;
}
