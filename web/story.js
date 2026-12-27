import { $, bars, esc, line, load, mmss, player, say, stopSound, wire } from "./lib.js";

const S = await load("story");
const root = $("#story"), dots = $("#dots");
const voice = Object.fromEntries(S.voices.map((v) => [v.call, v]));
const cause = S.suspects.find((s) => s.verdict === "cause");
let blamed = null, lang = S.person.lang, talkState = null;
const LANG = { ar: "Arabic", hi: "Hinglish", en: "English" };
// the menu at the bottom: a name, the screens it covers, and the screen it opens
const PARTS = [["Voices", 0, 0, 0], ["Score", 1, 1, 1], ["Reason", 2, 4, 4], ["Fix", 5, 5, 5], ["Call back", 6, 7, 6]];
const next = (label) => `<button class="go" data-next>${label}</button>`;

const screens = [
  () => `<h1 class="ask">${esc(S.words.open)}</h1>
    <p class="lead">${S.words.lead}</p>
    <div class="voices">${S.voices.map((v) => `<div class="voice" data-voice="${v.call}"><p class="said" lang="${v.lang}">${esc(v.quote)}</p>${v.en ? `<p class="en">${esc(v.en)}</p>` : ""}${bars(v)}${player(v, esc(v.label.split(",")[0]), LANG[v.lang])}</div>`).join("")}</div>
    <div class="acts"><button class="go" data-all>Hear all three, ${Math.round(S.voices.reduce((s, v) => s + v.until - v.at, 0))} seconds</button><button class="quiet" data-next>Why did the score fall?</button></div>
    <p class="foot">A made-up bank. A real system.</p>`,

  () => `<h2>${esc(S.words.fell)}</h2>
    <div class="chart">${line(S.series, S.week.usual)}</div>
    <p class="lead">Usually it is around ${Math.round(S.week.usual)}. ${S.week.calls} people called that week. Nobody can listen to all of them. So the meeting starts to guess.</p>
    <div class="acts">${next("Join the meeting")}</div>`,

  () => `<h2>Who would you blame?</h2>
    <div class="sus">${S.suspects.map((s) => `<button data-blame="${s.id}"><strong>${esc(s.name)}</strong><span>${esc(s.hint)}</span><em>${esc(s.count)}</em></button>`).join("")}</div>
    <p class="foot">Pick one. Most meetings pick the first.</p>`,

  () => {
    const b = S.suspects.find((s) => s.id === blamed) ?? S.suspects[0], right = b.verdict === "cause";
    return `<h2>${right ? "You found it. Now prove it." : esc(b.free)}</h2>
    <p class="lead">${right ? "Sabab gives every suspect a trial. The others go free, each for a reason." : esc(b.why)}</p>
    <div class="sus">${S.suspects.filter((s) => s !== cause && s !== b).map((s) => `<div class="row free"><strong>${esc(s.name)}</strong><span>${esc(s.why)}</span></div>`).join("")}
      <div class="row guilty"><strong>${esc(cause.name)}</strong><span>${esc(cause.why)}</span></div></div>
    <div class="acts">${next("Show me the proof")}</div>`;
  },

  () => `<h2>${esc(S.words.cause)}</h2>
    <p class="lead">${esc(S.words.change)}</p>
    <div class="tests">${S.tests.map((t) => `<div><b>${esc(t.big)}</b><span>${esc(t.text)}</span></div>`).join("")}</div>
    <div class="acts">${next("How do we fix it?")}</div>`,

  () => `<h2>Nothing happens without a yes.</h2>
    <ul class="steps"><li><span>Who should own it</span>${esc(S.fix.owner)}</li>${S.fix.steps.map((s, i) => `<li><span>${["First", "Then", "After that"][i]}</span>${esc(s)}</li>`).join("")}<li><span>Who is waiting</span>${esc(S.fix.waiting)}</li></ul>
    <div class="acts"><button class="go" data-yes>Yes, fix it</button><button class="quiet" data-no>Not yet</button></div>
    <p class="foot" data-note>Sabab can't approve its own fix. There is no button for it on the inside.</p>`,

  () => `<div class="duo"><div><h2>Now you are ${esc(S.person.first)}.</h2>
      <p class="lead">Your supplier wasn't paid. The bank says it is fixed. Sabab doesn't believe the bank. It calls you and asks.</p>
      <div class="langs" role="group" aria-label="Language">${[["en", "English"], ["ar", "العربية"], ["hi", "हिन्दी"]].map(([k, n]) => `<button data-lang="${k}" aria-pressed="${k === lang}">${n}</button>`).join("")}</div></div>
      <div class="phone" id="phone"></div></div>`,

  () => `<h1>${talkState === "not_fixed" ? `Still open. Because ${esc(S.person.first)} said no.` : `Closed by ${esc(S.person.first)}. Not by the bank.`}</h1>
    <p class="lead">${talkState === "not_fixed" ? "A person calls today, with the whole story in front of them. Nobody has to explain it again." : esc(S.words.end)}</p>
    <div class="acts"><a class="go" href="bank.html">See all 16 weeks</a><a class="quiet" href="proof.html">How often is it right?</a></div>
    <p class="foot">The bank, its customers and all calls are made up. The analysis is real: it ran on 5,000 calls it had never seen. I designed this from public information. Hari K, AI engineer. <a href="https://hxri.dev">hxri.dev</a><br>© 2026 Hari K. All rights reserved.</p>`,
];

let now = 0;
function show(i, push = true) {
  stopSound();
  now = Math.max(0, Math.min(screens.length - 1, i));
  root.innerHTML = `<section class="screen on" data-screen="${now}">${screens[now]()}</section>`;
  dots.innerHTML = PARTS.map(([name, a, z, go]) => `<button ${now >= a && now <= z ? 'aria-current="step"' : ""} class="${now > z ? "done" : now >= a ? "now" : ""}" data-go="${go}">${name}</button>`).join("");
  if (push) history.pushState({ i: now }, "", now ? `#${now}` : location.pathname);
  scrollTo(0, 0);
  if (now === 0) voices();
  if (now === 6) ring();
}
addEventListener("popstate", (e) => show(e.state?.i ?? 0, false));
addEventListener("keydown", (e) => { if (e.target.tagName === "INPUT") return; if (e.key === "ArrowRight") show(now + 1); if (e.key === "ArrowLeft") show(now - 1); });
document.addEventListener("click", (e) => {
  const t = e.target.closest("[data-next],[data-go],[data-blame],[data-yes],[data-no],[data-lang]");
  if (!t) return;
  if ("next" in t.dataset) show(now + 1);
  else if (t.dataset.go) show(+t.dataset.go);
  else if (t.dataset.blame) { blamed = t.dataset.blame; show(now + 1); }
  else if ("yes" in t.dataset) yes(t);
  else if ("no" in t.dataset) $("[data-note]").textContent = "Fine. It waits here, and reminds you before the next promise to a customer breaks.";
  else if (t.dataset.lang) { lang = t.dataset.lang; show(6, false); }
});

// ---- the three voices: only the sentence that matters, one after the other if you like ----
function voices() {
  let all = false;
  const box = (k) => $(`[data-voice="${S.voices[k].call}"]`), play = (k) => $("[data-play]", box(k)).click(), more = $("[data-all]"), why = $(".acts [data-next]");
  const heard = () => { more.classList.replace("go", "quiet"); why.classList.replace("quiet", "go"); };
  S.voices.forEach((v, k) => {
    wire(box(k), v, v.at, v.until + 0.15, () => { if (all && k + 1 < S.voices.length) play(k + 1); else { all = false; heard(); } });
    box(k).onclick = (e) => { if (e.isTrusted) all = false; if (!e.target.closest("[data-play],[data-bars]")) play(k); };
  });
  more.onclick = () => { all = true; play(0); };
}

async function yes(btn) {
  btn.disabled = true;
  try {  // the real approval, with the version you looked at. On a static copy of the page there is no server to ask.
    const c = (await fetch("api/cases").then((r) => (r.ok ? r.json() : []))).find((c) => c.week === S.week.n);
    if (c?.state === "waiting") await fetch(`api/cases/${c.id}/approve`, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ version: c.version, who: "Visitor" }) });
  } catch {}
  $("[data-note]").textContent = `Approved by you. ${S.fix.owner} has it now.`;
  setTimeout(() => show(6), 900);
}

// ---- the call back: you are the customer ----
const CB = S.callback;
function ring() {
  talkState = null;
  const p = $("#phone"), c = CB[lang];
  p.innerHTML = `<div class="ring"><div class="orb">N</div><strong>Nakhla Bank</strong><span class="en">${esc(c.calling)}</span></div><button class="go" style="justify-content:center">${esc(c.pick)}</button>`;
  $(".go", p).onclick = () => talk(p, c);
}
async function talk(p, c) {
  p.innerHTML = `<div class="talk" lang="${lang}"></div><div class="answers" lang="${lang}"></div><form class="type" lang="${lang}"><input aria-label="${esc(c.own)}" placeholder="${esc(c.own)}" maxlength="200"><button class="quiet">${esc(c.send)}</button></form>`;
  const box = $(".talk", p), ans = $(".answers", p), form = $("form", p);
  let state = "hello", asked = 0, busy = false;
  const put = (who, text) => { box.insertAdjacentHTML("beforeend", `<p class="${who}">${esc(text)}</p>`); box.scrollTop = 1e6; };
  const bot = async (key, then) => { busy = true; ans.innerHTML = ""; put("bot", c.lines[key]); const sound = say(`audio/cb-${lang}-${key}.m4a`); options(then); busy = false; await sound; };
  const options = (list) => { ans.innerHTML = list.map(([m, t]) => `<button data-m="${m}">${esc(t)}</button>`).join(""); ans.querySelectorAll("button").forEach((b) => (b.onclick = () => hear(b.dataset.m, b.textContent))); };
  const end = async (key, outcome) => { talkState = outcome; form.remove(); await bot(key, []); setTimeout(() => { if (now === 6) show(7); }, 700); };
  const hear = (means, text) => {
    if (busy) return;
    put("me", text);
    if (means === "person") return end("PERSON", "not_fixed");
    if (means === "wrong" || means === "later") { bot("LATER", []); form.remove(); return setTimeout(ring, 5200); }
    if (state === "hello") { if (means === "no") { bot("LATER", []); form.remove(); return setTimeout(ring, 5200); } state = "asked"; return bot("ASK", c.asked); }
    if (means === "yes") return end("CLOSE", "fixed");
    if (means === "no") return end("REOPEN", "not_fixed");
    return ++asked >= 2 ? end("PERSON", "not_fixed") : bot("AGAIN", c.asked.slice(0, 2));
  };
  form.onsubmit = async (e) => {
    e.preventDefault();
    const text = $("input", form).value.trim();
    if (!text) return;
    $("input", form).value = "";
    const r = await fetch("api/understand", { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify({ text }) }).then((r) => r.json()).catch(() => ({ means: "unclear" }));
    hear(r.means, text);
  };
  fetch("api/health").then((r) => { if (!r.ok) form.remove(); }).catch(() => form.remove());
  await bot("HELLO", c.hello);
}

show(+location.hash.slice(1) || 0, false);
