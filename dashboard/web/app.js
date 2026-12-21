"use strict";
const D = JSON.parse(document.getElementById("data").textContent);
const $ = (id) => document.getElementById(id);
const TASK = Object.fromEntries(D.tasks.map((t) => [t.id, t]));
const MODEL = Object.fromEntries(D.models.map((m) => [m.id, m]));
const NEW = "moi";
const NAVY = "#1F3A5F", SLATE = "#64748B", GREY = "#8A97A8", PALE = "#C3CDDA";
const keyOf = (m, b, i, o) => [m, b, i, o].join("|");
const CFG = new Map(D.configs.map((c) => [keyOf(c.m, c.b, c.i, c.o), c]));
const uniq = (a) => [...new Set(a)];
const levels = (task, k) => uniq(D.configs.filter((c) => c.t === task).map((c) => c[k])).sort((a, b) => a - b);
const median = (a) => { const s = [...a].sort((x, y) => x - y), n = s.length; return n ? (s[(n - 1) >> 1] + s[n >> 1]) / 2 : NaN; };

/* ---------- Trạng thái ---------- */
const VIEWS = ["du-toan", "yeu-to", "so-do", "tin-cay"];
const S = {
  view: "du-toan", unit: "vnd",
  e: { t: "text generation", m: "gpt2", b: 1, i: 32, o: 100, p: 200, n: 1e6, cal: null },
  f: null,
  sort: { k: "wh", dir: -1 },
};
const freshFilter = () => ({ tasks: new Set(D.tasks.map((t) => t.id)), batch: "all", arch: "all", model: null, q: "" });
S.f = freshFilter();
const DOM = (t) => D.poly.domain[t];

function readHash() {
  const [view, qs] = location.hash.slice(1).split("?");
  if (VIEWS.includes(view)) S.view = view;
  const q = new URLSearchParams(qs || ""), e = S.e;
  if (UNIT[q.get("dv")]) S.unit = q.get("dv");
  if (!TASK[q.get("task")]) return;
  e.t = q.get("task");
  const m = q.get("mh");
  e.m = m === NEW || (MODEL[m] && MODEL[m].task === e.t) ? m : D.models.find((x) => x.task === e.t).id;
  for (const [k, name] of [["b", "batch"], ["i", "in"], ["o", "out"], ["p", "ts"], ["n", "sl"]]) {
    const v = Number(q.get(name));
    if (q.has(name) && Number.isFinite(v)) e[k] = v;
  }
  if (!(e.n >= 1 && e.n <= 1e12)) e.n = 1e6;
}
function writeHash() {
  const e = S.e, q = new URLSearchParams({ task: e.t, mh: e.m, batch: e.b, in: e.i, out: e.o, sl: e.n, dv: S.unit });
  if (e.m === NEW) q.set("ts", e.p);
  try { history.replaceState(null, "", "#" + S.view + "?" + q); } catch { /* vài trình duyệt chặn khi mở từ file:// */ }
}
/* Giữ cấu hình trong vùng đã đo của task đang chọn */
function fit() {
  const e = S.e, d = DOM(e.t), clamp = (v, [a, b]) => Math.min(b, Math.max(a, v));
  if (!levels(e.t, "b").includes(e.b)) e.b = 1;
  e.i = d.input[1] ? Math.round(clamp(e.i || d.input[0], d.input)) : 0;
  e.o = d.output[1] ? Math.round(clamp(e.o || d.output[1], d.output)) : 0;
  e.p = clamp(e.p, d.params);
}

/* ---------- Tính toán ---------- */
/* Đa thức bậc 2 của Bài 5, trả về log10(Wh/truy vấn) */
function poly(t, p, b, i, o) {
  const P = D.poly;
  const x = [...D.tasks.map((k) => (k.id === t ? 1 : 0)), Math.log10(p), Math.log2(b), i, o];
  const z = x.map((v, k) => (v - P.mean[k]) / P.scale[k]);
  return P.powers.reduce((s, w, j) => s + P.coef[j] * w.reduce((r, a, k) => r * z[k] ** a, 1), P.intercept);
}
/* Nguồn số: "do" = số đo thật; A, B, C = ba tình huống dự đoán ở Bài 5 */
function estimate(e, forcePredict = false) {
  const c = CFG.get(keyOf(e.m, e.b, e.i, e.o));
  if (c && !forcePredict) return { wh: c.wh, src: "do", c };
  const isNew = e.m === NEW, p = isNew ? e.p : MODEL[e.m].params;
  const cal = isNew ? e.cal : null, src = cal ? "B" : isNew ? "C" : "A";
  const wh = 10 ** (poly(e.t, p, e.b, e.i, e.o) + (cal ? cal.off : 0)), f = D.err[src].f;
  return { wh, src, lo: wh / f, hi: wh * f };
}

/* ---------- Định dạng ---------- */
const nf = (v, o) => new Intl.NumberFormat("vi-VN", o).format(v);
const sig = (v, n = 3) => nf(v, { maximumSignificantDigits: n });
const fix = (v, n) => nf(v, { maximumFractionDigits: n });
const int = (v) => nf(Math.round(v));
const UNIT = {
  vnd: { name: "đồng", long: "Tiền điện", f: D.price },
  kwh: { name: "kWh", long: "Điện năng", f: 1 },
  co2: { name: "kg CO₂", long: "Phát thải", f: D.co2 / 1000 },
};
const amount = (wh, n = 1e6, u = S.unit) => ((wh * n) / 1000) * UNIT[u].f;
function short(v, u = S.unit) {
  if (v >= 1e9) return sig(v / 1e9) + " tỷ";
  if (v >= 1e6) return sig(v / 1e6) + " triệu";
  return (u === "vnd" && v >= 10) || v >= 1000 ? int(v) : sig(v);
}
const withUnit = (v, u = S.unit) => short(v, u) + " " + UNIT[u].name;
const nText = (n) => (n >= 1e9 && n % 1e8 === 0 ? sig(n / 1e9) + " tỷ" : n >= 1e6 && n % 1e5 === 0 ? sig(n / 1e6, 4) + " triệu" : int(n)) + " truy vấn";
const same = (r) => Math.abs(r - 1) < 0.04;
const ratioShort = (r) => (same(r) ? "gần như không đổi" : (r < 1 ? "giảm " + sig(1 / r, 2) : "tăng " + sig(r, 2)) + " lần");
const ratioMark = (r) => (same(r) ? "như nhau" : (r < 1 ? "▼ " : "▲ ") + ratioShort(r));
/* Giữa hai dự đoán, chênh lệch nằm trong khoảng 90% thì không kết luận là rẻ hay đắt hơn.
   Với mô hình mới, độ lệch chung của mô hình triệt tiêu trong tỉ số nên dùng sai số của tình huống B. */
const unclear = (r, src) => same(r) || (src !== "do" && Math.max(r, 1 / r) < D.err[src === "A" ? "A" : "B"].f);
const lotText = (ms) => (ms >= 1000 ? sig(ms / 1000) + " giây" : sig(ms) + " ms");
const cfgText = (c) => "batch " + c.b + (c.i ? ", input " + c.i : "") + (c.o ? ", output " + c.o : "");

/* ---------- DOM ---------- */
const SVG_TAGS = new Set(["svg", "g", "path", "line", "circle", "rect", "text"]);
function el(tag, attrs = {}, ...kids) {
  const n = SVG_TAGS.has(tag) ? document.createElementNS("http://www.w3.org/2000/svg", tag) : document.createElement(tag);
  for (const [k, v] of Object.entries(attrs)) {
    if (v == null || v === false) continue;
    if (k.startsWith("on")) n.addEventListener(k.slice(2), v);
    else if (k === "style") Object.assign(n.style, v);
    else n.setAttribute(k, v === true ? "" : v);
  }
  n.append(...kids.flat().filter((x) => x != null && x !== false));
  return n;
}
const text = (x, y, s, a = {}) => el("text", { x, y, ...a }, s);
const line = (x1, y1, x2, y2, a = {}) => el("line", { x1, y1, x2, y2, ...a });
const svgBox = (w, h, label) => el("svg", { width: w, height: h, viewBox: `0 0 ${w} ${h}`, role: "group", "aria-label": label });
const dot = (x, y, r, fill, a = {}) => el("circle", { cx: x, cy: y, r, fill, stroke: "#fff", "stroke-width": 1.5, ...a });
const none = (box, msg) => box.replaceChildren(el("p", { class: "empty" }, msg));
function key(box, items) {
  box.parentElement.querySelector(".key")?.remove();
  box.after(el("div", { class: "key" }, items.map(([label, style, cls]) => el("span", {}, style && el("i", { class: cls, style }), label))));
}
const taskKey = (cs) => D.tasks.filter((t) => cs.some((c) => c.t === t.id)).map((t) => [t.vi, { background: t.color }]);

const tip = $("tip");
function showTip(x, y, title, rows) {
  tip.replaceChildren(el("b", {}, title), ...rows.filter(Boolean).map((r) => el("span", {}, r)));
  tip.hidden = false;
  const b = tip.getBoundingClientRect(), pad = 14;
  tip.style.left = Math.max(8, x + pad + b.width > innerWidth - 8 ? x - b.width - pad : x + pad) + "px";
  tip.style.top = Math.max(8, y + pad + b.height > innerHeight - 8 ? y - b.height - pad : y + pad) + "px";
}
const hideTip = () => { tip.hidden = true; };
addEventListener("scroll", hideTip, true);

/* Bắt điểm gần nhất: chuột, chạm và phím mũi tên dùng chung */
function nearest(svg, box, pts, { label, info, pick, byX = false }) {
  if (!pts.length) return;
  let at = -1;
  const sorted = [...pts].sort((a, b) => a.x - b.x);
  const hit = el("rect", { class: "hit", x: box.x, y: box.y, width: box.w, height: box.h, tabindex: 0, role: "button", "aria-label": label });
  const set = (k, cx, cy) => {
    sorted[at]?.node.classList.remove("on");
    at = k;
    if (k < 0) return hideTip();
    const p = sorted[k], r = svg.getBoundingClientRect(), [t, ...rows] = info(p.d);
    p.node.classList.add("on");
    showTip(cx ?? r.left + p.x, cy ?? r.top + p.y, t, rows);
    hit.setAttribute("aria-label", label + ". " + [t, ...rows.filter(Boolean)].join(", "));
  };
  const find = (ev) => {
    const r = svg.getBoundingClientRect(), x = ev.clientX - r.left, y = ev.clientY - r.top;
    let best = 0, bd = Infinity;
    sorted.forEach((p, k) => { const d = (p.x - x) ** 2 + (byX ? 0 : (p.y - y) ** 2); if (d < bd) { bd = d; best = k; } });
    return best;
  };
  hit.addEventListener("pointermove", (ev) => set(find(ev), ev.clientX, ev.clientY));
  hit.addEventListener("pointerleave", () => set(-1));
  hit.addEventListener("focus", () => { if (hit.matches(":focus-visible")) set(Math.max(at, 0)); });
  hit.addEventListener("blur", () => set(-1));
  hit.addEventListener("click", (ev) => { const k = find(ev); set(k, ev.clientX, ev.clientY); if (pick) { hideTip(); pick(sorted[k].d); } });
  hit.addEventListener("keydown", (ev) => {
    const step = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[ev.key];
    if (step) { ev.preventDefault(); set(Math.min(sorted.length - 1, Math.max(0, at + step))); }
    else if ((ev.key === "Enter" || ev.key === " ") && pick && at >= 0) { ev.preventDefault(); hideTip(); pick(sorted[at].d); }
    else if (ev.key === "Escape") set(-1);
  });
  svg.append(hit);
}
const lin = (a, b, x0, x1) => (v) => x0 + ((v - a) / (b - a)) * (x1 - x0);
const log = (a, b, x0, x1) => { const f = lin(Math.log10(a), Math.log10(b), x0, x1); return (v) => f(Math.log10(v)); };
const decades = (a, b) => { const r = []; for (let k = Math.ceil(Math.log10(a) - 1e-9); k <= Math.log10(b) + 1e-9; k++) r.push(10 ** k); return r; };
function ticks(max, n) {
  const raw = max / n, p = 10 ** Math.floor(Math.log10(raw)), s = [1, 2, 2.5, 5, 10].find((k) => k * p >= raw) * p, r = [];
  for (let v = 0; v <= max * 1.0001; v += s) r.push(v);
  return r;
}

/* ---------- Khung chọn bên trái ---------- */
function refocus(box, value) { if (value != null) [...box.querySelectorAll("input")].find((x) => x.value === value)?.focus(); }
const focusedValue = (box) => (box.contains(document.activeElement) ? document.activeElement.value : null);
function radios(box, name, opts, value, onpick, row = false) {
  const was = focusedValue(box);
  box.replaceChildren(...opts.map((o) => el("label", {},
    el("input", { type: "radio", name, value: o.v, checked: o.v === value, onchange: () => onpick(o.v) }),
    row
      ? el("span", { class: "row" }, o.color && el("i", { class: "sw", style: { background: o.color } }), o.label, o.extra && el("span", { class: "extra" }, o.extra))
      : el("span", {}, o.label))));
  refocus(box, was);
}
function numberField(id, hintId, get, range, unit, set) {
  const f = $(id), h = $(hintId), ok = range ? `Đã đo từ ${nf(range[0])} đến ${nf(range[1])}${unit}` : "";
  const mark = (bad) => {
    if (bad) f.setAttribute("aria-invalid", "true"); else f.removeAttribute("aria-invalid");
    h.className = bad ? "hint err" : "hint";
    h.textContent = !bad ? ok : range ? `Nhập từ ${nf(range[0])} đến ${nf(range[1])}. Ngoài khoảng này chưa có số đo nên trang không dự đoán.` : "Nhập một số từ 1 đến 1.000 tỷ.";
  };
  if (document.activeElement !== f) { f.value = get(); mark(false); }
  f.oninput = () => {
    const v = f.valueAsNumber, bad = !Number.isFinite(v) || (range ? v < range[0] || v > range[1] : v < 1 || v > 1e12);
    mark(bad);
    if (!bad) set(v);
  };
  f.onblur = () => { f.value = get(); mark(false); };
}
function drawRail() {
  const e = S.e, d = DOM(e.t), up = (patch) => { Object.assign(e, patch); fit(); draw(); };
  radios($("f-task"), "task", D.tasks.map((t) => ({ v: t.id, label: t.vi, color: t.color })), e.t, (t) =>
    up({ t, m: e.m === NEW ? NEW : D.models.find((m) => m.task === t).id, i: e.i || 32, o: e.o || 100, cal: null }), true);
  radios($("f-model"), "model", [
    ...D.models.filter((m) => m.task === e.t).map((m) => ({ v: m.id, label: m.name, extra: sig(m.params) + " triệu" })),
    { v: NEW, label: "Mô hình khác, chưa đo" }], e.m, (m) => up({ m }), true);
  $("f-params").hidden = e.m !== NEW;
  numberField("i-params", "h-params", () => e.p, d.params, " triệu", (p) => { e.p = p; if (e.cal) recal(); draw(); });
  radios($("f-batch"), "batch", levels(e.t, "b").map((v) => ({ v, label: String(v) })), e.b, (b) => up({ b }));
  $("fs-in").hidden = !d.input[1];
  $("fs-out").hidden = !d.output[1];
  for (const [k, seg, inp, hint, dom] of [["i", "f-in", "i-in", "h-in", d.input], ["o", "f-out", "i-out", "h-out", d.output]]) {
    radios($(seg), seg, levels(e.t, k).map((v) => ({ v, label: String(v) })), e[k], (v) => up({ [k]: v }));
    numberField(inp, hint, () => e[k], dom, " token", (v) => up({ [k]: Math.round(v) }));
  }
  radios($("f-n"), "n", [[1e3, "1.000"], [1e6, "1 triệu"], [1e7, "10 triệu"]].map(([v, label]) => ({ v, label })), e.n, (n) => up({ n }));
  numberField("i-n", "h-n", () => e.n, null, "", (n) => { e.n = Math.round(n); draw(); });
}

/* ---------- Màn hình Dự toán ---------- */
const modelName = (e) => (e.m === NEW ? `Mô hình ${sig(e.p, 4)} triệu tham số` : MODEL[e.m].name);
function apply(patch, focus) { Object.assign(S.e, patch); fit(); draw(); focus?.(); }
function drawEstimate() {
  drawRail();
  const e = S.e, r = estimate(e);
  $("a-config").textContent = `${modelName(e)}, ${TASK[e.t].vi.toLowerCase()}, ${cfgText(e)}`;
  $("a-value").textContent = short(amount(r.wh, e.n));
  $("a-unit").textContent = UNIT[S.unit].name;
  $("a-caption").textContent = `${UNIT[S.unit].long.toLowerCase()} cho ${nText(e.n)}`;

  const facts = ["vnd", "kwh", "co2"].filter((u) => u !== S.unit).map((u) => [UNIT[u].long, withUnit(amount(r.wh, e.n, u), u)]);
  if (r.src === "do") facts.push(["GPU chạy mỗi lô", lotText(r.c.lot)], ["Nguồn", `Đo thật, ${r.c.n} lần lặp`], ["Dao động giữa các lần", fix(r.c.cv, 1) + "%"]);
  else facts.push(["Khoảng 90%", `${short(amount(r.lo, e.n))} đến ${withUnit(amount(r.hi, e.n))}`],
    ["Nguồn", { A: "Dự đoán, mô hình đã đo", B: "Dự đoán, đã có một số đo", C: "Dự đoán, chưa có số đo" }[r.src]],
    ["Sai số trung vị", fix(D.err[r.src].med, 1) + "%"]);
  $("a-facts").replaceChildren(...facts.flatMap(([a, b]) => [el("dt", {}, a), el("dd", {}, b)]));
  drawNext(e, r); drawCalibrate(e); drawLevers(e, r); drawStrip(e, r);
}
function drawNext(e, r) {
  const pm = r.src !== "do", box = $("a-next");
  const cheaper = levels(e.t, "b").filter((b) => b !== e.b).map((b) => ({ b, r: estimate({ ...e, b }, pm) })).filter((x) => x.r.wh < r.wh).sort((a, b) => a.r.wh - b.r.wh);
  const best = cheaper.find((x) => !unclear(x.r.wh / r.wh, r.src));
  if (!best) {
    const other = [e.o && "rút ngắn output", !e.o && e.i && "rút ngắn input", e.m !== NEW && "đổi mô hình"].filter(Boolean).join(" hoặc ");
    box.replaceChildren(el("p", {}, `Batch ${e.b} ${cheaper.length ? "đã gần bằng" : "là"} mức rẻ nhất cho cấu hình này.` + (other ? ` Muốn giảm thêm, hãy ${other}.` : "")));
    return;
  }
  const slow = !pm && best.r.c.lot / r.c.lot;
  box.replaceChildren(
    el("button", { type: "button", class: "go", onclick: () => apply({ b: best.b }, () => $("main").focus({ preventScroll: true })) }, `Chuyển sang batch ${best.b}`),
    el("p", {}, `Còn ${withUnit(amount(best.r.wh, e.n))}, ${ratioShort(best.r.wh / r.wh)}.` + (slow ? ` Mỗi lô chạy ${same(slow) ? "lâu như cũ" : "lâu gấp " + sig(slow, slow < 2 ? 3 : 2) + " lần"}.` : "")));
}
function recal() {
  const c = S.e.cal;
  c.off = Math.log10(c.wh) - poly(S.e.t, S.e.p, c.b, c.i, c.o);
}
function drawCalibrate(e) {
  $("calibrate").hidden = e.m !== NEW;
  if (e.m !== NEW) return;
  const f = $("c-wh"), msg = $("c-msg"), say = (s, bad) => { msg.textContent = s; msg.className = bad ? "msg err" : "msg"; };
  f.placeholder = "Trang đang đoán " + sig(10 ** poly(e.t, e.p, e.b, e.i, e.o) * 1000);
  $("c-clear").hidden = !e.cal;
  if (e.cal) {
    const k = 10 ** Math.abs(e.cal.off);
    $("c-at").textContent = `Đang dùng ${sig(e.cal.wh * 1000, 4)} Wh, đo ở ${cfgText(e.cal)}.`;
    if (k > 10) say(`Số đo lệch ${sig(k, 2)} lần so với dự đoán ban đầu. Hãy kiểm tra lại đơn vị: Wh cho 1.000 truy vấn.`, true);
    else say(same(k) ? "Số đo khớp với dự đoán." : `Đã nhân mọi dự đoán với ${sig(10 ** e.cal.off)}.`);
  } else {
    f.value = document.activeElement === f ? f.value : "";
    $("c-at").textContent = `Đo ở đúng cấu hình đang chọn: ${cfgText(e)}.`;
    say(`Có một số đo, sai số trung vị giảm từ ${fix(D.err.C.med, 0)}% xuống ${fix(D.err.B.med, 0)}%.`);
  }
  $("c-apply").onclick = () => {
    const v = f.valueAsNumber;
    if (!(v > 0)) { say("Nhập số Wh lớn hơn 0 cho 1.000 truy vấn.", true); f.focus(); return; }
    e.cal = { wh: v / 1000, b: e.b, i: e.i, o: e.o, off: 0 };
    recal(); draw();
  };
  $("c-clear").onclick = () => { e.cal = null; f.value = ""; draw(); f.focus(); };
}

/* Mỗi dòng giữ nguyên cấu hình đang chọn và chỉ đổi một thứ */
function drawLevers(e, r) {
  const pm = r.src !== "do", base = r.wh, box = $("levers"), wide = innerWidth > 860;
  const row = (label, patch) => ({ label, patch, r: estimate({ ...e, ...patch }, pm) });
  const others = (k, name, unit) => levels(e.t, k).filter((v) => v && v !== e[k]).map((v) => row(`${name} ${v}${unit}`, { [k]: v }));
  const groups = [
    ["Đổi batch", others("b", "Batch", "")],
    ["Đổi độ dài output", others("o", "Output", " token")],
    ["Đổi độ dài input", others("i", "Input", " token")],
    ["Đổi mô hình", e.m === NEW ? [] : D.models.filter((m) => m.task === e.t && m.id !== e.m).map((m) => row(m.name, { m: m.id }))],
  ].filter((g) => g[1].length);
  const all = groups.flatMap((g) => g[1]), max = Math.max(base, ...all.map((x) => x.r.wh));
  const down = all.filter((x) => x.r.wh < base && !unclear(x.r.wh / base, r.src)).sort((a, b) => a.r.wh - b.r.wh)[0];
  $("lv-title").textContent = down
    ? `Nếu chỉ đổi một thứ, ${down.patch.m ? down.label : down.label[0].toLowerCase() + down.label.slice(1)} giảm nhiều nhất: ${sig(base / down.r.wh, 2)} lần`
    : "Đổi riêng từng thứ, không có cách nào rẻ hơn cấu hình này";
  $("lv-sub").textContent = `${UNIT[S.unit].long} cho ${nText(e.n)}, ${UNIT[S.unit].name}. Bấm một dòng để áp dụng.` + (pm ? ` Mọi dòng đều là dự đoán. Chênh lệch dưới ${fix(D.err[r.src === "A" ? "A" : "B"].f, 2)} lần nằm trong sai số.` : "");
  const plotW = box.clientWidth - (wide ? 178 + 122 + 104 + 42 : 0);
  const cells = (label, x, ratio) => {
    const val = short(amount(x.wh, e.n)), room = Math.max(40, plotW - val.length * 8.4 - 14);
    return [el("span", { class: "lv-name" }, label),
      el("span", { class: "lv-plot" }, el("span", { class: "lv-bar", style: { width: Math.max(2, (x.wh / max) * room) + "px" } }), el("span", { class: "lv-val" }, val)),
      el("span", { class: "lv-ratio" + (ratio == null || unclear(ratio, r.src) ? "" : ratio < 1 ? " down" : " up") }, ratio == null ? "" : !same(ratio) && unclear(ratio, r.src) ? "trong sai số" : ratioMark(ratio)),
      el("span", { class: "lv-time" }, x.c ? lotText(x.c.lot) : "")];
  };
  const back = (name) => () => box.querySelector(`[data-g="${name}"]`)?.focus();
  box.replaceChildren(
    el("div", { class: "lv lv-head", "aria-hidden": "true" }, el("span"), el("span"), el("span", {}, "So với đang chọn"), el("span", {}, pm ? "" : "GPU chạy mỗi lô")),
    el("div", { class: "lv now" }, ...cells("Đang chọn", r, null)),
    ...groups.flatMap(([name, rows]) => [
      el("p", { class: "lv-group" }, name),
      ...rows.map((x) => el("button", { type: "button", class: "lv", "data-g": name, onclick: () => apply(x.patch, back(name)) }, ...cells(x.label, x.r, x.r.wh / base)))]));
  $("lv-note").textContent = e.m !== NEW ? "Đồ án chỉ đo điện, không đo chất lượng câu trả lời. Trước khi đổi mô hình, hãy tự kiểm tra chất lượng." : "";
}

function drawStrip(e, r) {
  const box = $("ch-strip"), w = box.clientWidth; if (!w) return;
  const phone = w < 560, L = phone ? 0 : 150, R = phone ? 6 : 128, rh = phone ? 50 : 36, T = 26, H = T + rh * 5 + 26;
  const vals = D.configs.map((c) => amount(c.wh, e.n)), now = amount(r.wh, e.n);
  const x0 = Math.min(now, ...vals) * 0.8, x1 = Math.max(now, ...vals) * 1.2, x = log(x0, x1, L + 6, w - R);
  const rank = D.configs.filter((c) => c.wh < r.wh * 0.9999).length;
  $("st-title").textContent = rank === 0 ? "Đây là cấu hình rẻ nhất trong 93 cấu hình đã đo" : `Cấu hình này đắt hơn ${rank} trong 93 cấu hình đã đo`;
  $("st-sub").textContent = "Mỗi chấm là một cấu hình, vạch đậm là trung vị của task. Trục log: mỗi vạch chia gấp 10 lần. Bấm một chấm để chọn.";
  const svg = svgBox(w, H, "Chi phí của 93 cấu hình theo task"), hits = [];
  for (const t of decades(x0, x1)) svg.append(line(x(t), T, x(t), H - 24, { class: "grid" }), text(x(t), H - 6, short(t), { class: "ax", "text-anchor": "middle" }));
  if (!phone) svg.append(text(w, 12, "Trung vị", { class: "ax", "text-anchor": "end" }));
  D.tasks.forEach((t, k) => {
    const y = T + rh * k + (phone ? 34 : rh / 2), cs = D.configs.filter((c) => c.t === t.id), med = amount(median(cs.map((c) => c.wh)), e.n), on = t.id === e.t;
    svg.append(text(0, phone ? y - 14 : y + 4, t.vi, { class: on ? "b" : null }),
      text(w, phone ? y - 14 : y + 4, (phone ? "trung vị " : "") + short(med), { "text-anchor": "end", class: on ? "b" : null }));
    const pts = cs.map((c) => { const p = { x: x(amount(c.wh, e.n)), y, d: c }; p.node = dot(p.x, y, 5, t.color, { "fill-opacity": 0.8 }); svg.append(p.node); return p; });
    svg.append(line(x(med), y - 11, x(med), y + 11, { stroke: NAVY, "stroke-width": 3 }));
    if (on) {
      if (!phone) svg.append(line(x(now), T - 8, x(now), y - 10, { stroke: NAVY, "stroke-width": 1.5 }), text(Math.min(x(now), w - R - 34), 12, "Đang chọn", { class: "b", "text-anchor": "middle" }));
      svg.append(el("circle", { cx: x(now), cy: y, r: 9, fill: "none", stroke: NAVY, "stroke-width": 3 }));
    }
    hits.push([{ x: L, y: y - (phone ? 12 : rh / 2), w: w - L - (phone ? 0 : R - 8), h: phone ? 26 : rh }, pts, {
      label: `${t.vi}, ${cs.length} cấu hình, dùng phím mũi tên để xem`, byX: true,
      info: (c) => [withUnit(amount(c.wh, e.n)), MODEL[c.m].name, cfgText(c)],
      pick: (c) => apply({ t: c.t, m: c.m, b: c.b, i: c.i, o: c.o, cal: null }),
    }]);
  });
  hits.forEach((h) => nearest(svg, ...h));
  box.replaceChildren(svg);
}

/* ---------- Bộ lọc dùng chung cho Yếu tố và Số đo ---------- */
function filtered(table) {
  const f = S.f;
  return D.configs.filter((c) => f.tasks.has(c.t) && (!table || ((f.batch === "all" || c.b === f.batch) && (f.arch === "all" || MODEL[c.m].arch === f.arch))));
}
const tick = () => el("svg", { width: 11, height: 11, viewBox: "0 0 11 11", "aria-hidden": "true" }, el("path", { d: "M1.5 6l2.7 2.7L9.5 2.8", fill: "none", stroke: NAVY, "stroke-width": 2 }));
function drawFilter(table) {
  const f = S.f, box = $("f-tasks"), was = focusedValue(box);
  box.replaceChildren(...D.tasks.map((t) => el("label", {},
    el("input", { type: "checkbox", value: t.id, checked: f.tasks.has(t.id), onchange: (ev) => { ev.target.checked ? f.tasks.add(t.id) : f.tasks.delete(t.id); f.model = null; draw(); } }),
    el("span", { class: "row" }, el("i", { class: "box" }, tick()), el("i", { class: "sw", style: { background: t.color } }), t.vi, el("span", { class: "extra" }, String(D.configs.filter((c) => c.t === t.id).length))))));
  refocus(box, was);
  $("only-table").hidden = !table;
  radios($("f-batches"), "fb", [["all", "Tất cả"], [1, "1"], [8, "8"], [32, "32"]].map(([v, label]) => ({ v, label })), f.batch, (v) => { f.batch = v; draw(); });
  const a = $("i-arch");
  if (!a.options.length) a.append(el("option", { value: "all" }, "Tất cả"), ...uniq(D.models.map((m) => m.arch)).map((x) => el("option", { value: x }, x)));
  a.value = f.arch;
  $("count").textContent = `Đang xem ${table ? tableRows().length : filtered(false).length} trong 93 cấu hình.`;
  $("reset").hidden = f.tasks.size === 5 && (!table || (f.batch === "all" && f.arch === "all" && !f.model && !f.q));
}

/* ---------- Màn hình Yếu tố ---------- */
const FACTORS = [
  { k: "b", from: 1, to: 8, name: "Batch từ 1 lên 8" },
  { k: "b", from: 8, to: 32, name: "Batch từ 8 lên 32" },
  { k: "o", from: 20, to: 100, name: "Output từ 20 lên 100 token" },
  { k: "i", from: 32, to: 128, name: "Input từ 32 lên 128 token" },
];
/* Cặp cấu hình giống hệt nhau trừ một yếu tố */
function pairs({ k, from, to }, cs) {
  return cs.filter((c) => c[k] === from).map((a) => {
    const n = { ...a, [k]: to }, b = CFG.get(keyOf(n.m, n.b, n.i, n.o));
    return b && { a, b, t: a.t, r: b.wh / a.wh, time: b.lot / a.lot };
  }).filter(Boolean);
}
const med = (a, k) => median(a.map((q) => q[k]));
/* Trung vị của tỉ số, lấy theo chiều giảm khi đa số giảm, để khớp cách tính trong notebook 04 */
const medRatio = (rs) => (rs.filter((r) => r < 1).length > rs.length / 2 ? 1 / median(rs.map((r) => 1 / r)) : median(rs));
const medR = (a) => medRatio(a.map((q) => q.r));
function drawFactors() {
  drawFilter(false);
  const cs = filtered(false), mids = (gen) => D.tasks.filter((t) => t.gen === gen).map((t) => amount(median(D.configs.filter((c) => c.t === t.id).map((c) => c.wh)))), [a, b] = [mids(true), mids(false)];
  $("fx-sub").textContent = `Trung vị cho 1 triệu truy vấn: hai task sinh nội dung tốn ${short(Math.min(...a))} đến ${withUnit(Math.max(...a))}, ba task còn lại khoảng ${withUnit(Math.min(...b))}.`;
  drawPairs(cs); drawTrade(cs); drawOutput(cs.filter((c) => TASK[c.t].gen)); drawSize(cs);
}
function drawPairs(cs) {
  const box = $("ch-pairs"), w = box.clientWidth;
  const sets = FACTORS.map((f) => ({ ...f, p: pairs(f, cs) })).filter((f) => f.p.length);
  $("pr-title").textContent = "Đổi một yếu tố thì điện thay đổi mấy lần";
  if (!w) return;
  if (!sets.length) return none(box, "Chưa chọn task nào. Hãy chọn ít nhất một task ở khung bên trái.");
  const phone = w < 430, L = phone ? 112 : 142, R = phone ? 88 : 96, x = log(1 / 8.6, 8.6, L, w - R), T = 24;
  const svg = svgBox(w, 10, "Tỉ số điện khi đổi một yếu tố"), body = el("g"), hits = [];
  let y = T;
  for (const s of sets) {
    y += 22; body.append(text(0, y - 5, s.name, { class: "b" }));
    for (const t of D.tasks) {
      const p = s.p.filter((q) => q.t === t.id); if (!p.length) continue;
      const cy = y + 12, m = medR(p);
      body.append(text(0, cy + 4, phone ? t.vi.replace(" trích xuất", "").replace(" văn bản", " VB") : t.vi), text(w, cy + 4, same(m) ? "như cũ" : ratioShort(m), { "text-anchor": "end", class: "b" }));
      const pts = p.map((q) => { const o = { x: x(q.r), y: cy, d: q }; o.node = dot(o.x, cy, 4.5, t.color, { "fill-opacity": 0.8 }); body.append(o.node); return o; });
      body.append(line(x(m), cy - 9, x(m), cy + 9, { stroke: NAVY, "stroke-width": 3 }));
      hits.push([{ x: L - 6, y: cy - 12, w: w - L - R + 12, h: 24 }, pts, { label: `${s.name}, ${t.vi}, ${p.length} cặp`, byX: true, info: (q) => ["Điện " + ratioShort(q.r), MODEL[q.a.m].name, "Từ " + cfgText(q.a), "Sang " + cfgText(q.b)] }]);
      y += 24;
    }
    y += 6;
  }
  for (const v of phone ? [1 / 8, 1, 8] : [1 / 8, 1 / 4, 1 / 2, 1, 2, 4, 8])
    svg.append(line(x(v), T, x(v), y, v === 1 ? { stroke: SLATE, "stroke-width": 1.5 } : { class: "grid" }), text(x(v), 12, v === 1 ? "như cũ" : v === 1 / 8 ? "giảm 8" : v < 1 ? String(1 / v) : v === 8 ? "tăng 8" : String(v), { class: "ax", "text-anchor": "middle" }));
  svg.setAttribute("height", y + 4); svg.setAttribute("viewBox", `0 0 ${w} ${y + 4}`);
  svg.append(body); hits.forEach((h) => nearest(svg, ...h)); box.replaceChildren(svg);
}
function drawTrade(cs) {
  const box = $("ch-trade"), w = box.clientWidth, p = pairs(FACTORS[0], cs), g = p.filter((q) => TASK[q.t].gen), n = p.filter((q) => !TASK[q.t].gen);
  $("to-title").textContent = g.length ? `Với task sinh nội dung, batch 8 giảm điện ${sig(1 / medR(g), 2)} lần mà mỗi lô chỉ chạy lâu gấp ${sig(med(g, "time"))} lần`
    : n.length ? `Với task không sinh, batch 8 giảm điện ${sig(1 / medR(n), 2)} lần nhưng mỗi lô chạy lâu gấp ${sig(med(n, "time"), 2)} lần` : "Gộp batch đổi lấy thời gian chờ";
  if (!w) return;
  if (!p.length) return none(box, "Chưa chọn task nào.");
  const L = 26, H = Math.min(470, Math.max(320, w * 1.22)), x = lin(1, 7, L, w - 12), y = lin(1, 8, H - 44, 28);
  const svg = svgBox(w, H, "Điện giảm và thời gian mỗi lô tăng khi batch từ 1 lên 8");
  for (let k = 1; k <= 8; k++) svg.append(line(L, y(k), w - 12, y(k), { class: "grid" }), text(L - 9, y(k) + 4, String(k), { class: "ax", "text-anchor": "end" }));
  for (let k = 1; k <= 7; k++) svg.append(text(x(k), H - 25, String(k), { class: "ax", "text-anchor": "middle" }));
  svg.append(text(0, 12, "Điện giảm (lần)", { class: "ax" }), text(w - 12, H - 5, "Thời gian chạy một lô, gấp mấy lần batch 1", { class: "ax", "text-anchor": "end" }));
  const pts = p.map((q) => {
    const o = { x: x(q.time), y: y(1 / q.r), d: q };
    o.node = TASK[q.t].gen ? dot(o.x, o.y, 5.5, NAVY, { "fill-opacity": 0.85 }) : el("rect", { x: o.x - 5, y: o.y - 5, width: 10, height: 10, rx: 1.5, fill: GREY, stroke: "#fff", "stroke-width": 1.5 });
    svg.append(o.node); return o;
  });
  if (g.length) svg.append(text(x(2.2), y(6.4), "Task sinh nội dung", { class: "b" }), text(x(2.2), y(6.4) + 18, `${g.length} cặp`, { class: "ax" }));
  if (n.length) svg.append(text(x(3.9), y(3.2), "Task không sinh", { class: "b" }), text(x(3.9), y(3.2) + 18, `${n.length} cặp`, { class: "ax" }));
  nearest(svg, { x: L, y: 20, w: w - L, h: H - 62 }, pts, { label: "Các cặp cấu hình, dùng phím mũi tên để xem", info: (q) => [`Điện giảm ${sig(1 / q.r, 2)} lần`, `Mỗi lô: từ ${lotText(q.a.lot)} thành ${lotText(q.b.lot)}`, MODEL[q.a.m].name, q.a.i ? `Input ${q.a.i}` + (q.a.o ? `, output ${q.a.o}` : "") : TASK[q.t].vi] });
  box.replaceChildren(svg);
}
function drawOutput(gen) {
  const box = $("ch-output"), ms = D.models.filter((m) => gen.some((c) => c.m === m.id)), p = pairs(FACTORS[2], gen);
  $("ol-title").textContent = p.length ? `Sinh dài gấp 5 thì tốn điện gấp ${sig(medR(p))} lần` : "Độ dài output";
  $("ol-sub").textContent = p.length ? `${UNIT[S.unit].long} cho 1 triệu truy vấn (${UNIT[S.unit].name}) khi input 32 token. Trục ngang là số token sinh ra. Các ô dùng chung một thang.` : "";
  if (!box.clientWidth) return;
  if (!ms.length) { box.className = "chart"; box.parentElement.querySelector(".key")?.remove(); return none(box, "Task đang chọn không sinh token nên không có độ dài output để so."); }
  box.className = "chart small-mult"; box.replaceChildren();
  const max = Math.max(...D.configs.filter((c) => c.o).map((c) => amount(c.wh)));
  for (const [m, cell] of ms.map((m) => { const c = el("div"); box.append(c); return [m, c]; })) {
    const w = cell.clientWidth, H = 210, x = lin(0, 100, 0, w - 8), y = lin(0, max * 1.04, H - 26, 34), svg = svgBox(w, H, m.name), pts = [];
    svg.append(text(0, 13, m.name, { class: "b" }));
    for (const t of ticks(max, 3)) svg.append(line(0, y(t), w, y(t), { class: "grid" }), t ? text(0, y(t) - 5, short(t), { class: "ax" }) : "");
    for (const o of [20, 50, 100]) svg.append(text(x(o), H - 7, String(o), { class: "ax", "text-anchor": o === 100 ? "end" : "middle" }));
    for (const [b, col] of [[8, GREY], [1, NAVY]]) {
      const s = [20, 50, 100].map((o) => CFG.get(keyOf(m.id, b, 32, o)));
      svg.append(el("path", { d: "M" + s.map((c) => x(c.o) + "," + y(amount(c.wh))).join("L"), fill: "none", stroke: col, "stroke-width": 2.25, "stroke-linejoin": "round" }));
      s.forEach((c) => { const q = { x: x(c.o), y: y(amount(c.wh)), d: c }; q.node = dot(q.x, q.y, 4.5, col); svg.append(q.node); pts.push(q); });
      svg.append(text(w, y(amount(s[2].wh)) - 10, short(amount(s[2].wh)), { "text-anchor": "end", class: b === 1 ? "b" : null }));
    }
    nearest(svg, { x: 0, y: 20, w, h: H - 42 }, pts, { label: `${m.name}, chi phí theo độ dài output`, info: (c) => [withUnit(amount(c.wh)), cfgText(c)] });
    cell.append(svg);
  }
  key(box, [["Batch 1", { background: NAVY }, "ln"], ["Batch 8", { background: GREY }, "ln"]]);
}
const LABEL = { /* [dx, dy, neo] để tên các mô hình gần nhau không đè lên nhau */
  "DistilBERT-SQuAD": [-10, -7, "end"], "DistilBERT-SST2": [9, 17, "start"], "BERT-base-SST2": [-10, -7, "end"], "RoBERTa-SQuAD2": [10, 14, "start"],
  "GPT-2 Medium": [-11, -4, "end"], "DistilBART-CNN": [2, 22, "middle"], "GPT-2": [-7, -11, "end"], "DistilGPT-2": [9, 15, "start"], "T5-small": [-10, 4, "end"],
  "ResNet-18": [-6, 21, "start"], "ResNet-50": [0, 21, "middle"], "ViT-base-224": [10, -5, "start"],
};
function drawSize(cs) {
  const box = $("ch-size"), w = box.clientWidth, std = cs.filter((c) => c.b === 1 && (c.i === 32 || !c.i) && (c.o === 20 || !c.o));
  const t5 = std.find((c) => MODEL[c.m].name === "T5-small"), u = UNIT[S.unit];
  $("sz-title").textContent = t5 ? "Mô hình lớn hơn thường tốn điện hơn, T5-small là ngoại lệ" : "Trong cùng một task, mô hình lớn hơn tốn điện hơn";
  $("sz-sub").textContent = `${u.long} cho 1 triệu truy vấn (${u.name}) ở batch 1, input 32, output 20 token. Hai trục đều là thang log.` + (t5 ? ` GPU chỉ chạy ở ${sig(t5.gpuW, 2)} W với T5-small, nên mỗi truy vấn kéo dài và tốn gần bằng mô hình lớn gấp 5.` : "");
  if (!w) return;
  if (!std.length) return none(box, "Chưa chọn task nào.");
  const H = w < 560 ? 380 : 330, L = 54, all = D.configs.filter((c) => c.b === 1).map((c) => amount(c.wh));
  const y0 = Math.min(...all) * 0.72, y1 = amount(0.0105), x = log(9, 460, L, w - 10), y = log(y0, y1, H - 42, 20), svg = svgBox(w, H, "Số tham số và điện mỗi truy vấn");
  for (const t of decades(y0, y1)) svg.append(line(L, y(t), w, y(t), { class: "grid" }), text(L - 8, y(t) + 4, short(t), { class: "ax", "text-anchor": "end" }));
  for (const t of [10, 30, 100, 300]) svg.append(text(x(t), H - 24, String(t), { class: "ax", "text-anchor": "middle" }));
  svg.append(text(w - 10, H - 4, "Triệu tham số", { class: "ax", "text-anchor": "end" }));
  for (const t of D.tasks) {
    const s = std.filter((c) => c.t === t.id).sort((a, b) => MODEL[a.m].params - MODEL[b.m].params);
    if (s.length) svg.append(el("path", { d: "M" + s.map((c) => x(MODEL[c.m].params) + "," + y(amount(c.wh))).join("L"), fill: "none", stroke: t.color, "stroke-width": 2, "stroke-opacity": 0.6 }));
  }
  const pts = std.map((c) => {
    const m = MODEL[c.m], o = { x: x(m.params), y: y(amount(c.wh)), d: c }, [dx, dy, a] = LABEL[m.name] || [10, 5, "start"];
    o.node = dot(o.x, o.y, 6, TASK[c.t].color); svg.append(o.node, text(o.x + dx, o.y + dy, m.name, { "text-anchor": a })); return o;
  });
  nearest(svg, { x: L, y: 10, w: w - L, h: H - 54 }, pts, { label: "Các mô hình, dùng phím mũi tên để xem", info: (c) => [withUnit(amount(c.wh)), MODEL[c.m].name, sig(MODEL[c.m].params, 4) + " triệu tham số", `GPU chạy ở ${sig(c.gpuW)} W`] });
  box.replaceChildren(svg);
  key(box, taskKey(std));
}

/* ---------- Màn hình Số đo ---------- */
const COLS = [
  { k: "m", h: "Mô hình", get: (c) => MODEL[c.m].name },
  { k: "t", h: "Tác vụ", get: (c) => TASK[c.t].vi },
  { k: "b", h: "Batch", num: 1 },
  { k: "i", h: "Input", num: 1, show: (c) => c.i || "" },
  { k: "o", h: "Output", num: 1, show: (c) => c.o || "" },
  { k: "wh", h: () => UNIT[S.unit].name[0].toUpperCase() + UNIT[S.unit].name.slice(1), num: 1, show: (c) => short(amount(c.wh)) },
  { k: "lot", h: "Mỗi lô", num: 1, show: (c) => lotText(c.lot) },
  { k: "gpuW", h: "GPU (W)", num: 1, show: (c) => fix(c.gpuW, 0) },
  { k: "cv", h: "Dao động", num: 1, show: (c) => nf(c.cv, { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + "%" },
];
const cell = (c, k) => { const col = COLS.find((x) => x.k === k); return col.get ? col.get(c) : c[k]; };
function tableRows() {
  const f = S.f, q = f.q.trim().toLowerCase(), { k, dir } = S.sort;
  return filtered(true).filter((c) => (!f.model || c.m === f.model) && (!q || (MODEL[c.m].name + " " + c.m).toLowerCase().includes(q)))
    .sort((a, b) => { const x = cell(a, k), y = cell(b, k); return (typeof x === "string" ? x.localeCompare(y, "vi") : x - y) * dir; });
}
function drawData() {
  drawFilter(true);
  const cs = filtered(true), wh = cs.map((c) => c.wh);
  $("so-title").textContent = cs.length > 1 ? `Cấu hình đắt nhất tốn gấp ${int(Math.max(...wh) / Math.min(...wh))} lần cấu hình rẻ nhất` : cs.length ? "Chỉ còn một cấu hình khớp bộ lọc" : "Không có cấu hình nào khớp bộ lọc";
  $("rk-sub").textContent = `${UNIT[S.unit].long} cho 1 triệu truy vấn (${UNIT[S.unit].name}), trục log. Chấm là trung vị, thanh kéo từ rẻ nhất đến đắt nhất. Bấm một mô hình để lọc bảng.`;
  drawRank(cs); drawTable();
}
function drawRank(cs) {
  const box = $("ch-rank"), w = box.clientWidth; if (!w) return;
  key(box, taskKey(cs));
  if (!cs.length) return none(box, "Không có cấu hình nào khớp. Hãy bỏ bớt bộ lọc.");
  const rows = D.models.map((m) => ({ m, v: cs.filter((c) => c.m === m.id).map((c) => amount(c.wh)) })).filter((r) => r.v.length)
    .map((r) => ({ ...r, med: median(r.v), lo: Math.min(...r.v), hi: Math.max(...r.v) })).sort((a, b) => b.med - a.med);
  const phone = w < 560, L = 138, R = phone ? 52 : 70, rh = 26, T = 22, H = T + rows.length * rh + 6, all = D.configs.map((c) => amount(c.wh));
  const a0 = Math.min(...all) * 0.8, a1 = Math.max(...all) * 1.15, x = log(a0, a1, L, w - R - 10), svg = svgBox(w, H, "Xếp hạng mô hình theo chi phí trung vị");
  decades(a0, a1).filter((t, k) => !phone || k % 2 === 0).forEach((t) => svg.append(line(x(t), T, x(t), H, { class: "grid" }), text(x(t), 12, short(t), { class: "ax", "text-anchor": "middle" })));
  svg.append(text(w, 12, "Trung vị", { class: "ax", "text-anchor": "end" }));
  rows.forEach((r, k) => {
    const y = T + k * rh + rh / 2, on = S.f.model === r.m.id, c = TASK[r.m.task].color;
    const pick = () => { S.f.model = on ? null : r.m.id; draw(); box.querySelector(`[data-m="${CSS.escape(r.m.id)}"]`)?.focus(); };
    const info = (ev) => { const b = svg.getBoundingClientRect(); showTip(ev.clientX || b.left + x(r.med), ev.clientY || b.top + y, "Trung vị " + withUnit(r.med), [`Từ ${short(r.lo)} đến ${short(r.hi)}`, TASK[r.m.task].vi, `${r.v.length} cấu hình, ${sig(r.m.params, 4)} triệu tham số`]); };
    svg.append(
      el("g", { opacity: S.f.model && !on ? 0.35 : 1 }, text(0, y + 4, r.m.name, { class: on ? "b" : null }),
        line(x(r.lo), y, x(r.hi), y, { stroke: c, "stroke-width": 6, "stroke-opacity": 0.35, "stroke-linecap": "round" }), dot(x(r.med), y, 6, c), text(w, y + 4, short(r.med), { "text-anchor": "end", class: "b" })),
      el("rect", { class: "hit", x: 0, y: y - rh / 2, width: w, height: rh, tabindex: 0, role: "button", "aria-pressed": String(on), "data-m": r.m.id, "aria-label": `${r.m.name}, trung vị ${withUnit(r.med)}`,
        onclick: pick, onpointermove: info, onpointerleave: hideTip, onblur: hideTip, onfocus: (ev) => ev.target.matches(":focus-visible") && info(ev),
        onkeydown: (ev) => { if (ev.key === "Enter" || ev.key === " ") { ev.preventDefault(); pick(); } } }));
  });
  box.replaceChildren(svg);
}
function drawTable() {
  const rows = tableRows(), s = S.sort, was = document.activeElement?.dataset?.k;
  $("tb-title").textContent = `${rows.length} cấu hình` + (S.f.model ? ` của ${MODEL[S.f.model].name}` : "") + ", tính cho 1 triệu truy vấn";
  $("csv").disabled = !rows.length;
  const open = (c) => { Object.assign(S.e, { t: c.t, m: c.m, b: c.b, i: c.i, o: c.o, cal: null }); S.view = "du-toan"; draw(); scrollTo(0, 0); $("tab-du-toan").focus(); };
  $("tb").replaceChildren(
    el("thead", {}, el("tr", {}, COLS.map((c) => el("th", { class: c.num ? "num" : null, scope: "col", "aria-sort": s.k === c.k ? (s.dir > 0 ? "ascending" : "descending") : null },
      el("button", { type: "button", "data-k": c.k, onclick: () => { S.sort = { k: c.k, dir: s.k === c.k ? -s.dir : c.num ? -1 : 1 }; drawTable(); } },
        (typeof c.h === "function" ? c.h() : c.h) + (s.k === c.k ? (s.dir > 0 ? " ▲" : " ▼") : "")))))),
    el("tbody", {}, rows.length
      ? rows.map((c) => el("tr", {}, COLS.map((col) => el("td", { class: col.num ? "num" : null },
        col.k === "m" ? [el("i", { class: "sw", style: { background: TASK[c.t].color } }), el("button", { type: "button", title: "Mở trong Dự toán", onclick: () => open(c) }, MODEL[c.m].name)]
          : String(col.show ? col.show(c) : cell(c, col.k))))))
      : el("tr", {}, el("td", { colspan: COLS.length }, "Không có cấu hình nào khớp. Hãy đổi từ khoá hoặc bỏ lọc."))));
  if (was) $("tb").querySelector(`[data-k="${was}"]`)?.focus();
}
function csv() {
  const head = ["task", "model", "params_million", "batch_size", "input_len", "output_len", "wh_per_query", "vnd_per_1m", "kwh_per_1m", "kgco2_per_1m", "ms_per_batch", "gpu_w_nvml", "cv_pct"];
  const rows = tableRows().map((c) => [c.t, c.m, MODEL[c.m].params, c.b, c.i, c.o, c.wh, ...["vnd", "kwh", "co2"].map((u) => amount(c.wh, 1e6, u)), c.lot, c.gpuW, c.cv]);
  const a = el("a", { href: URL.createObjectURL(new Blob(["\ufeff" + [head, ...rows].map((r) => r.join(",")).join("\r\n")], { type: "text/csv" })), download: `ds111_${rows.length}_cau_hinh.csv` });
  a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000);
}

/* ---------- Màn hình Độ tin cậy ---------- */
const SCEN = [["A", "Mô hình đã đo, cấu hình mới"], ["B", "Mô hình mới, đo trước 1 cấu hình"], ["C", "Mô hình mới, chưa đo gì"]];
const METHODS = [["Đa thức bậc 2 (mô hình chính)", "Đa thức bậc 2, đang dùng", NAVY], ["Random forest (đối chứng)", "Random forest", GREY], ["Hồi quy tuyến tính bội (baseline)", "Hồi quy bội", "#B3BFCD"]];
const bench = (name) => D.bench.find((b) => b.name === name);
function drawTrust() {
  const m = bench(METHODS[0][0]);
  $("tc-title").textContent = `Đo trước một cấu hình giảm sai số dự đoán từ ${fix(m.C, 0)}% xuống ${fix(m.B, 0)}%`;
  drawErr(); drawCC(); drawLuc(); drawShare();
}
function drawErr() {
  const box = $("ch-err"), w = box.clientWidth; if (!w) return;
  const phone = w < 620, L = phone ? 0 : 248, rh = phone ? 62 : 44, T = 22, H = T + rh * 3 + 4, x = lin(0, 100, L + 12, w - 20), svg = svgBox(w, H, "Sai số trung vị theo tình huống và phương pháp");
  for (const t of [0, 25, 50, 75, 100]) svg.append(line(x(t), T, x(t), H, { class: "grid" }), text(x(t), 12, t + "%", { class: "ax", "text-anchor": "middle" }));
  SCEN.forEach(([k, name], j) => {
    const y = T + rh * j + (phone ? 42 : rh / 2);
    const pts = METHODS.map(([id, label, col], q) => { const v = bench(id)[k]; return { x: x(v), y, d: { v, label }, node: dot(x(v), y, q ? 6 : 8, col) }; }), m = pts[0], xs = pts.map((p) => p.x);
    const above = pts.some((p) => p !== m && p.x > m.x && p.x - m.x < 64);
    svg.append(text(0, phone ? y - 22 : y + 4, name), line(Math.min(...xs), y, Math.max(...xs), y, { stroke: PALE, "stroke-width": 1.5 }), ...pts.map((p) => p.node).reverse(),
      text(above ? m.x + (phone ? 14 : 0) : m.x + 13, above ? y - 12 : y + 5, fix(m.d.v, 1) + "%", { class: "b", "text-anchor": above ? "middle" : "start", style: { paintOrder: "stroke", stroke: "#fff", strokeWidth: "4px" } }));
    nearest(svg, { x: L, y: y - 20, w: w - L, h: 40 }, pts, { label: name, byX: true, info: (d) => [`Sai ${fix(d.v, 1)}%`, d.label] });
  });
  box.replaceChildren(svg);
  key(box, METHODS.map(([, l, c]) => [l, { background: c }]));
}
function drawCC() {
  const box = $("ch-cc"), w = box.clientWidth;
  $("cc-title").textContent = `CodeCarbon báo cao hơn NVML ${fix((D.ccRatio - 1) * 100, 0)}%, lệch nhiều hơn khi GPU chạy nhẹ`;
  if (!w) return;
  const H = 330, L = 40, x = lin(33, 70, L, w - 8), y = lin(1.12, 1.32, H - 42, 22), svg = svgBox(w, H, "Tỉ số CodeCarbon chia NVML theo công suất GPU");
  for (const t of [1.15, 1.2, 1.25, 1.3]) svg.append(line(L, y(t), w - 8, y(t), { class: "grid" }), text(L - 8, y(t) + 4, nf(t, { minimumFractionDigits: 2 }), { class: "ax", "text-anchor": "end" }));
  for (const t of [40, 50, 60, 70]) svg.append(text(x(t), H - 24, String(t), { class: "ax", "text-anchor": "middle" }));
  svg.append(text(w - 8, H - 4, "Công suất GPU theo NVML (W)", { class: "ax", "text-anchor": "end" }));
  const curve = []; for (let p = 34.5; p <= 69; p += 0.5) curve.push(x(p) + "," + y(1 + D.ccOffsetW / p));
  svg.append(el("path", { d: "M" + curve.join("L"), class: "ref" }), text(x(48), y(1 + D.ccOffsetW / 48) - 14, `Nếu luôn lệch đúng ${fix(D.ccOffsetW, 1)} W`, { class: "ax" }));
  const pts = D.configs.map((c) => { const o = { x: x(c.gpuW), y: y(c.ratio), d: c }; o.node = dot(o.x, o.y, 4.5, NAVY, { "fill-opacity": 0.7 }); svg.append(o.node); return o; });
  nearest(svg, { x: L, y: 14, w: w - L, h: H - 56 }, pts, { label: "93 cấu hình, dùng phím mũi tên để xem", info: (c) => ["Tỉ số " + fix(c.ratio, 2), MODEL[c.m].name, cfgText(c), `GPU ${sig(c.gpuW)} W`] });
  box.replaceChildren(svg);
}
function drawLuc() {
  const box = $("ch-luc"), w = box.clientWidth, q = D.tasks.map((t) => t.luc / t.ours);
  $("lu-title").textContent = `Thứ hạng gần giống bài báo Luccioni, số tuyệt đối thấp hơn ${int(Math.min(...q))} đến ${int(Math.max(...q))} lần`;
  if (!w) return;
  const rh = 46, T = 22, H = T + rh * 5 + 4, x = log(8e-5, 0.09, 8, w - 58), svg = svgBox(w, H, "So sánh với Luccioni theo task");
  for (const t of decades(8e-5, 0.09)) svg.append(line(x(t), T, x(t), H, { class: "grid" }), text(x(t), 12, fix(t, 4), { class: "ax", "text-anchor": "middle" }));
  [...D.tasks].sort((a, b) => b.luc - a.luc).forEach((t, k) => {
    const y = T + rh * k + 34, a = { x: x(t.ours), y, d: ["Nhóm đo: " + sig(t.ours) + " kWh", t.vi] }, b = { x: x(t.luc), y, d: ["Luccioni: " + sig(t.luc) + " kWh", t.vi] };
    a.node = dot(a.x, y, 6.5, NAVY); b.node = el("circle", { cx: b.x, cy: y, r: 5.5, fill: "#fff", stroke: SLATE, "stroke-width": 2.5 });
    svg.append(text(0, y - 16, t.vi), line(a.x, y, b.x, y, { stroke: PALE, "stroke-width": 2 }), a.node, b.node, text(b.x + 12, y + 4, sig(t.luc / t.ours, 2) + " lần", { class: "ax" }));
    nearest(svg, { x: 0, y: y - 14, w, h: 28 }, [a, b], { label: t.vi, byX: true, info: (d) => d });
  });
  box.replaceChildren(svg);
  key(box, [["Nhóm đo, Tesla T4", { background: NAVY }], ["Luccioni 2024, A100", { border: "2.5px solid " + SLATE }]]);
}
function drawShare() {
  const s = D.share, pc = (v) => fix(v * 100, 1) + "%", parts = [["GPU, đo bằng hai công cụ", s.gpu, NAVY, "#fff"], ["RAM, ước lượng", s.ram, "#9ECAE1", "#1E293B"], ["CPU, ước lượng", s.cpu, SLATE, "#fff"]];
  $("sh-title").textContent = `GPU chiếm ${pc(s.gpu)} điện, phần RAM và CPU là ước lượng`;
  $("share").replaceChildren(el("div", { class: "share-bar", role: "img", "aria-label": parts.map((p) => p[0] + " " + pc(p[1])).join("; ") },
    parts.map(([, v, c, t]) => el("div", { style: { width: v * 100 + "%", background: c, color: t, padding: v < 0.08 ? "0" : "" } }, v < 0.08 ? "" : pc(v)))));
  key($("share"), parts.map(([n, v, c]) => [n + (v < 0.08 ? " " + pc(v) : ""), { background: c }, "sq"]));
}

/* Bảng số đi kèm biểu đồ, chỉ tạo khi mở */
const TABLES = {
  pairs: () => [["Thay đổi", "Tác vụ", "Số cặp", "Trung vị", "Ít nhất", "Nhiều nhất"], FACTORS.flatMap((f) => { const p = pairs(f, filtered(false)); return D.tasks.flatMap((t) => { const r = p.filter((q) => q.t === t.id).map((q) => q.r).sort((a, b) => Math.abs(Math.log(a)) - Math.abs(Math.log(b))); return r.length ? [[f.name, t.vi, r.length, ratioShort(medRatio(r)), ratioShort(r[0]), ratioShort(r.at(-1))]] : []; }); })],
  trade: () => [["Tác vụ", "Số cặp", "Điện giảm", "Mỗi lô lâu gấp"], D.tasks.flatMap((t) => { const p = pairs(FACTORS[0], filtered(false)).filter((q) => q.t === t.id); return p.length ? [[t.vi, p.length, sig(1 / medR(p)) + " lần", sig(med(p, "time")) + " lần"]] : []; })],
  err: () => [["Phương pháp", ...SCEN.map((s) => s[1])], METHODS.map(([id, l]) => [l, ...SCEN.map(([k]) => fix(bench(id)[k], 1) + "%")])],
  luc: () => [["Tác vụ", "Nhóm đo", "Luccioni", "Chênh"], D.tasks.map((t) => [t.vi, sig(t.ours), sig(t.luc), sig(t.luc / t.ours, 2) + " lần"])],
};
function fillTables() {
  document.querySelectorAll("details[data-table]").forEach((d) => {
    d.querySelector(".table-wrap")?.remove();
    if (!d.open) return;
    const [h, rows] = TABLES[d.dataset.table]();
    d.append(el("div", { class: "table-wrap", tabindex: 0, role: "region", "aria-label": "Bảng số" }, el("table", {}, el("thead", {}, el("tr", {}, h.map((x) => el("th", { scope: "col" }, x)))), el("tbody", {}, rows.map((r) => el("tr", {}, r.map((x) => el("td", {}, String(x)))))))));
  });
}

/* ---------- Điều hướng ---------- */
const DRAW = { "du-toan": drawEstimate, "yeu-to": drawFactors, "so-do": drawData, "tin-cay": drawTrust };
function draw() {
  hideTip();
  VIEWS.forEach((v) => { const on = v === S.view, t = $("tab-" + v); $(v).hidden = !on; t.setAttribute("aria-selected", on); t.tabIndex = on ? 0 : -1; });
  $("rail-estimate").hidden = S.view !== "du-toan";
  $("rail-filter").hidden = S.view !== "yeu-to" && S.view !== "so-do";
  $("rail-scope").hidden = S.view !== "tin-cay";
  document.querySelector(".shell").classList.toggle("est", S.view === "du-toan");
  $("unit").style.visibility = S.view === "tin-cay" ? "hidden" : "";
  document.querySelector(`#unit input[value="${S.unit}"]`).checked = true;
  DRAW[S.view](); fillTables(); writeHash(); pinRail();
}
function pinRail() {
  const body = [...document.querySelectorAll(".rail-body")].find((x) => !x.hidden);
  body.style.top = Math.min(56, innerHeight - body.offsetHeight) + "px";
}
document.querySelectorAll(".views button").forEach((b, k, all) => {
  b.onclick = () => { S.view = b.dataset.view; draw(); scrollTo(0, 0); };
  b.onkeydown = (ev) => { const s = { ArrowRight: 1, ArrowLeft: -1 }[ev.key]; if (s) { const n = all[(k + s + all.length) % all.length]; n.click(); n.focus(); } };
});
$("unit").onchange = (ev) => { S.unit = ev.target.value; draw(); };
document.querySelectorAll(".quick button").forEach((b) => { b.onclick = () => { S.f.tasks = new Set(D.tasks.filter((t) => t.gen === (b.dataset.group === "gen")).map((t) => t.id)); S.f.model = null; draw(); }; });
$("i-arch").onchange = (ev) => { S.f.arch = ev.target.value; S.f.model = null; draw(); };
$("i-q").oninput = (ev) => { S.f.q = ev.target.value; drawTable(); drawFilter(true); };
$("reset").onclick = () => { S.f = freshFilter(); $("i-q").value = ""; draw(); $("f-tasks").querySelector("input").focus(); };
$("csv").onclick = csv;
document.querySelectorAll("details[data-table]").forEach((d) => d.addEventListener("toggle", fillTables));
document.querySelectorAll("form").forEach((f) => { f.onsubmit = (ev) => ev.preventDefault(); });
let lastW = innerWidth;
addEventListener("resize", () => { if (innerWidth !== lastW) { lastW = innerWidth; draw(); } else pinRail(); });
addEventListener("hashchange", () => { readHash(); fit(); draw(); });
readHash(); fit(); draw();
