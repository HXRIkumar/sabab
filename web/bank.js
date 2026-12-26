import { $, bars, esc, load, mmss, player, wire } from "./lib.js";
const B = await load("bank");
$("#intro").textContent = `${B.calls.toLocaleString("en")} calls at Nakhla Bank, a made-up bank. Tap a week.`;
const found = B.weeks.filter((w) => w.verdict === "cause").length, calm = B.weeks.length - found;
$("#head").innerHTML = `${B.weeks.length} weeks. ${found} reasons.<br>${calm} times: leave it alone.`;
const top = Math.max(...B.weeks.map((w) => w.score));
$("#weeks").innerHTML = B.weeks.map((w) => `<button class="${w.verdict === "cause" ? "cause" : "calm"}" data-w="${w.week}" aria-label="Week ${w.n}, score ${Math.round(w.score)}, ${w.verdict === "cause" ? "something broke" : "quiet"}"><span>${Math.round(w.score)}</span><i style="height:${30 + (w.score / top) * 130}px"></i><span>${w.n}</span></button>`).join("");
const box = $("#week");
function show(n) {
  const w = B.weeks.find((w) => w.week === n);
  document.querySelectorAll("#weeks button").forEach((b) => b.setAttribute("aria-pressed", +b.dataset.w === n));
  if (w.verdict !== "cause") {
    box.innerHTML = `<h2>${w.verdict === "unsure" ? "Not sure." : "Nothing broke. Leave it."}</h2><p class="lead">${esc(w.text)}</p>${free(w)}`;
    return;
  }
  box.innerHTML = `<h2>${esc(w.title)}</h2><p class="lead">${esc(w.text)}</p>
    <div class="tests">${w.tests.map((t) => `<div><b>${esc(t.big)}</b><span>${esc(t.text)}</span></div>`).join("")}</div>
    ${w.voice ? `<div class="call" data-voice="${w.voice.call}"><p class="said" lang="${w.voice.lang}">${esc(w.voice.quote)}</p>${bars(w.voice)}${player(w.voice, "Hear this second", `${esc(w.voice.label)}, ${mmss(w.voice.at)}`)}</div>` : ""}${free(w)}`;
  if (w.voice) wire($(`[data-voice]`, box), w.voice);
}
const free = (w) => `<div class="sus">${w.free.map((s) => `<div class="row free"><strong>${esc(s.name)}</strong><span>${esc(s.why)}</span><em>${esc(s.count)}</em></div>`).join("")}</div>`;
$("#weeks").onclick = (e) => { const b = e.target.closest("button"); if (b) show(+b.dataset.w); };
show(B.story);

const P = B.promises;
$("#ph").textContent = `${P.all.toLocaleString("en")} promises. ${P.broken.toLocaleString("en")} were forgotten.`;
$("#pn").innerHTML = [[P.kept, "kept"], [P.broken, "forgotten, and nobody noticed"], [P.tomorrow, "break on the next day, if nobody acts"]].map(([b, t]) => `<div><b>${b.toLocaleString("en")}</b><span>${t}</span></div>`).join("");
$("#pl").innerHTML = P.next.map((p) => `<div class="row"><strong lang="${p.lang}">${esc(p.quote)}</strong><span>${esc(p.agent)} to ${esc(p.customer)}, ${esc(p.said)}</span><em>${esc(p.due)}</em></div>`).join("");

// the engine only exists when a server runs behind the page
fetch("api/health").then((r) => { if (r.ok) engine(); }).catch(() => {});
function engine() {
  $("#live").hidden = false;
  const post = (u) => fetch(`api/live/${u}`, { method: "POST" }).then((r) => r.json());
  let es;
  const paint = (s) => {
    if (!s.on) return;
    $("#n").textContent = s.read.toLocaleString("en"); $("#w").textContent = `${Object.keys(s.weeks).length} of 16`; $("#k").textContent = s.kills; $("#d").textContent = s.twice;
    $("#m").style.width = `${(100 * s.read) / s.total}%`; $("#pids").innerHTML = s.workers.map((p) => `<span>worker ${p}</span>`).join("");
    $("#kill").disabled = s.done; $("#start").disabled = !s.done;
    if (s.done) { $("#start").textContent = "Run it again"; $("#say").textContent = `Done in ${s.seconds} seconds. ${s.kills ? `${s.kills} workers were killed, ${s.retried} jobs were picked up by somebody else.` : "Try it again, and kill a few."}`; es.close(); es = null; }
    else if (s.retried) $("#say").textContent = `${s.retried} jobs were picked up again after a kill.`;
  };
  $("#start").onclick = async () => { $("#start").disabled = true; paint(await post("start")); es ??= new EventSource("api/live"); es.onmessage = (e) => paint(JSON.parse(e.data)); };
  $("#kill").onclick = async () => { const r = await post("kill"); if (r.killed) $("#say").textContent = `Worker ${r.killed} is dead. Its job goes back to the queue in three seconds.`; };
}
