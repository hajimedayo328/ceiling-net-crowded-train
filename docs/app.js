"use strict";
// 図の単位は cm。床を y=FLOOR に置き、高さ z を y に直して描く。
const FLOOR = 230, CEIL = 224, NETTOP = 203; // 網の上の端。そこから天井まではひもで吊る
const STRAP = 163, TIP = 155;          // つり革の多くの高さ、網の先の高さ
const EASY_MIN = 0.90, EASY_MAX = 1.05; // 楽につかめる高さ ÷ 身長（斉藤ら 2006）
const C = { navy: "#0b1f3a", blue: "#1b4bc4", sky: "#0ea5e9", pale: "#8fb0e6", gray: "#94a3b8", skin: "#efc09a", pants: "#27344d" };
const Y = z => FLOOR - z;
const f = n => n.toFixed(1);
const line = (pts, color, w) => `<polyline points="${pts.map(p => p.map(f).join()).join(" ")}" fill="none" stroke="${color}" stroke-width="${f(w)}" stroke-linecap="round" stroke-linejoin="round"/>`;

// 肩から手までを2本の骨で結び、ひじの位置を出す。届かない時は腕を伸ばしきる。
function arm(sx, sz, hx, hz, len) {
  const dx = hx - sx, dz = hz - sz, dist = Math.hypot(dx, dz), d = Math.min(dist, len * 1.98);
  const ux = dx / dist, uz = dz / dist, h = Math.sqrt(Math.max(0, len * len - d * d / 4));
  const side = dx >= 0 ? 1 : -1;
  const elbow = [sx + ux * d / 2 + uz * h * side, sz + uz * d / 2 - ux * h * side];
  return { elbow, hand: [sx + ux * d, sz + uz * d] };
}

function person(x, H, shirt, hold, walking) {
  const s = H / 170, at = (dx, z) => [x + dx * s, Y(z * H)];
  const step = walking ? 13 : 0, limb = 11 * s;
  const legs = [-1, 1].map(k => line([at(6 * k, .47), at(6 * k + step * k, .03)], C.pants, 13 * s)).join("");
  const torso = `<rect x="${f(x - 17 * s)}" y="${f(Y(.835 * H))}" width="${f(34 * s)}" height="${f(.375 * H)}" rx="${f(8 * s)}" fill="${shirt}"/>`;
  const head = line([at(0, .86), at(0, .82)], C.skin, 9 * s) +
    `<circle cx="${f(x)}" cy="${f(Y(.935 * H))}" r="${f(.065 * H)}" fill="${C.skin}"/>` +
    `<path d="M${f(x - .067 * H)} ${f(Y(.935 * H))}a${f(.067 * H)} ${f(.067 * H)} 0 0 1 ${f(.134 * H)} 0z" fill="#2b2320"/>`;
  const down = dx => line([at(dx, .80), at(dx * 1.12, .62)], shirt, limb) + line([at(dx * 1.12, .61), at(dx * 1.12, .47)], C.skin, limb * .72);
  let right = down(16);
  if (hold) {
    const a = arm(x + 15 * s, .80 * H, hold[0], hold[1], .185 * H);
    const e = [a.elbow[0], Y(a.elbow[1])], h = [a.hand[0], Y(a.hand[1])];
    right = line([at(15, .80), e], shirt, limb) + line([e, h], C.skin, limb * .72) + `<circle cx="${f(h[0])}" cy="${f(h[1])}" r="${f(5.2 * s)}" fill="${C.skin}"/>`;
  }
  return legs + down(-16) + torso + head + right;
}

// 網1本：下の筒（つかむ所）から、天井へ向かって広がる。駅で動くのは下の筒だけなので、上と先に分けて返す。
function netParts(x) {
  const half = z => z <= 180 ? 7 + (z - TIP) * .1 : 9.5 + 30 * Math.pow((z - 180) / (NETTOP - 180), 2);
  const zs = [155, 161, 167, 173, 180, 186, 192, 198, NETTOP], us = [-1, -.5, 0, .5, 1];
  const p = (u, z) => [x + u * half(z), Y(z)];
  let top = us.map(u => line([p(u, NETTOP), [x + u * half(NETTOP), Y(CEIL + 20)]], C.gray, .8)).join(""), tip = "";
  zs.slice(1).forEach((z1, i) => {
    const z0 = zs[i], low = z1 <= 180, c = low ? C.blue : C.pale, w = low ? 1.1 : .8;
    let out = "";
    us.forEach(u => { out += line([p(u, z0), p(u, z1)], c, w); });
    us.slice(1).forEach((u1, k) => { out += line((i + k) % 2 ? [p(us[k], z0), p(u1, z1)] : [p(u1, z0), p(us[k], z1)], c, w * .8); });
    out += line([p(-1, z1), p(1, z1)], c, w);
    if (low) tip += out; else top += out;
  });
  return { top, tip: tip + line([p(-1, TIP), p(1, TIP)], C.sky, 3) };
}
const net = x => { const { top, tip } = netParts(x); return top + tip; };
// 先を引き上げる棒（網の上と天井の間）と、先から棒までの芯
const puller = (xs, w) => xs.map(x => line([[x, Y(TIP)], [x, Y(NETTOP + 2)]], "#475569", 1)).join("") + line([[0, Y(NETTOP + 2)], [w, Y(NETTOP + 2)]], C.navy, 3);

// 天井より上を白く隠してから、天井と床の線を引く（網を吊るひもが上に出ないように）
const room = w => `<rect width="${w}" height="${Y(CEIL)}" fill="var(--paper)"/><path d="M0 ${Y(CEIL)}H${w}M0 ${FLOOR}H${w}" stroke="${C.gray}" stroke-width="2"/>`;
const strap = x => line([[x, Y(200)], [x, Y(STRAP + 13)]], "#475569", 2.5) + `<circle cx="${x}" cy="${Y(STRAP + 6)}" r="7" fill="none" stroke="#475569" stroke-width="3"/>`;

function judge(H, low, high) {
  if (low > H * EASY_MAX) return "high";
  return high < H * EASY_MIN ? "low" : "ok";
}
const TEXT = {
  strap: { ok: ["ok", "○ 楽につかめる", ""], high: ["ng", "高すぎる", "腕が上がりすぎて疲れる"], low: ["ng", "低すぎる", "手が下がり、支えにくい"] },
  net: { ok: ["ok", "○ 楽につかめる", ""], high: ["ng", "まだ高い", "今ある手すりを使う"] },
};
function say(id, [cls, head, sub]) {
  const el = document.getElementById(id);
  el.className = `msg ${cls}`;
  el.innerHTML = `<b>${head}</b>` + (sub ? `<small>${sub}</small>` : "");
}

function drawPair(H) {
  const a = judge(H, STRAP, STRAP), b = judge(H, TIP, CEIL), x = 72, hx = 112;
  document.getElementById("tall-out").textContent = H;
  document.getElementById("strap").innerHTML = room(170) + line([[0, Y(200)], [170, Y(200)]], "#475569", 3) + strap(hx) + person(x, H, a === "ok" ? C.blue : "#8493a8", [hx, STRAP]);
  document.getElementById("net").innerHTML = net(hx) + room(170) + person(x, H, b === "ok" ? C.blue : "#8493a8", b === "ok" ? [hx - 4, Math.max(TIP + 3, H * .97)] : null);
  say("strap-msg", TEXT.strap[a]);
  say("net-msg", TEXT.net[b]);
}

function drawLift() {
  const people = [[38, 158, "#5b84ad"], [118, 174, "#3d5674"], [198, 165, "#7b77a8"], [278, 170, "#6b8f86"]];
  const xs = people.map(([x]) => x + 38), parts = xs.map(netParts);
  const group = (cls, inner) => `<g class="${cls}">${inner}</g>`;
  document.getElementById("lift").innerHTML =
    parts.map(p => p.top).join("") + room(340) + group("nets", puller(xs, 340) + parts.map(p => p.tip).join("")) +
    group("ride", people.map(([x, H, c]) => person(x, H, c, [x + 34, Math.max(TIP + 3, H * .97)])).join("")) +
    group("walk", people.map(([x, H, c]) => person(x + 10, H, c, null, true)).join(""));
}

const range = document.getElementById("tall");
range.addEventListener("input", () => drawPair(Number(range.value)));
drawPair(Number(range.value));
drawLift();

// 結果の棒は、見えた時につり革と同じ長さから縮める
const force = document.getElementById("force");
if ("IntersectionObserver" in window && !matchMedia("(prefers-reduced-motion: reduce)").matches) {
  force.classList.add("wait");
  const seen = new IntersectionObserver(([e]) => { if (e.isIntersecting) { force.classList.remove("wait"); seen.disconnect(); } }, { threshold: 0.35 });
  seen.observe(force);
}
document.getElementById("lift-btn").addEventListener("click", e => {
  const up = document.getElementById("lift").classList.toggle("up");
  e.currentTarget.textContent = up ? "発車する" : "駅に着く";
  document.getElementById("lift-msg").textContent = up ? "駅：網の先は173cm" : "走行中：網の先は155cm";
});
