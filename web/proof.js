import { $, esc, load } from "./lib.js";
const P = await load("proof");
const table = (t) => `<div class="scroll"><table><thead><tr>${t.head.map((h) => `<th>${esc(h)}</th>`).join("")}</tr></thead><tbody>${t.rows.map((r) => `<tr>${r.map((c, i) => `<td>${i === 1 ? `<b>${esc(c)}</b>` : esc(c)}</td>`).join("")}</tr>`).join("")}</tbody></table></div>`;
$("#proof").innerHTML = P.sections.map((s) => `<section>${s.big ? `<div class="big">${esc(s.big)}</div>` : ""}<h2>${esc(s.title)}</h2>${s.text ? `<p class="lead">${esc(s.text)}</p>` : ""}${s.nums ? `<div class="nums">${s.nums.map(([b, t]) => `<div><b>${esc(b)}</b><span>${esc(t)}</span></div>`).join("")}</div>` : ""}${s.table ? table(s.table) : ""}${s.foot ? `<p class="foot">${esc(s.foot)}</p>` : ""}</section>`).join("");
