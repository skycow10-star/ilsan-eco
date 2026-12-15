// ───────────── 살아 있는 움직임(2026-12-15 선생님: 동물이 실제처럼 움직이게) ─────────────
// 그림 한 장을 얇은 조각으로 나눠 휘게 그리고(꼬리·목·날개), 물에 사는 동물은 물에 잠긴 만큼 잘라 그린다. 그림을 못 받으면 creatureDraw의 점 그림이 나온다.
// 헤엄치는 모습이 따로 필요한 종: stickers/pose/<번호>_swim.webp (물총새처럼 앉은 그림이 헤엄에 안 맞는 종만)
const POSE_ART = /*__POSES__*/{}; // {번호: "swim"}
const POSE = {};
function poseImg(sp, k) {
  if (!POSE_ART[sp.id]) return null;
  const q = POSE[sp.id] || (POSE[sp.id] = (() => { const o = { im: new Image(), ok: false }; o.im.onload = () => { o.ok = true; }; o.im.onerror = () => setTimeout(() => { delete POSE[sp.id]; }, 20000); o.im.src = `stickers/pose/${sp.id}_${k}.webp`; return o; })());
  return q.ok ? q.im : null;
}
const MV_TOP = new Set(["beetle", "stinkbug", "stag", "waterbug", "stick"]);               // 위에서 본 벌레: 가는 쪽으로 머리를 돌린다
const MV_BRANCH = new Set([5, 12, 27, 33, 34, 35, 36, 39, 66, 92, 93, 115, 116, 117, 146, 3, 55, 103, 151, 152]); // 가지·줄기·잎까지 그려진 그림: 제자리에서만 움직인다
const MV_SINK = { 2: 0.12, 18: 0.12, 32: 0.14, 141: 0.12, 19: 0.3, 31: 0.28, 26: 0.36, 20: 0.1 }; // 물에 잠기는 만큼(그림 높이 비율). 물닭·쇠오리는 그림 속 물결까지 가린다
// 움직임 종류: r 노니는 거리, v 빠르기(1초에), p 쉬는 시간 [최소, 최대]
const MV = {
  swim: { r: 22, v: 8, p: [0.4, 2.6] }, turtle: { r: 12, v: 4, p: [1, 4] }, fish: { r: 20, v: 9, p: [0.2, 1.6] }, strider: { r: 14, v: 42, p: [0.5, 1.8] },
  wade: { r: 11, v: 4, p: [2, 6] }, hop: { r: 15, v: 17, p: [0.9, 3.2] }, walk: { r: 15, v: 7, p: [0.8, 3] }, run: { r: 22, v: 34, p: [1.2, 4] },
  crawl: { r: 8, v: 3.2, p: [0.8, 3.5] }, ant: { r: 10, v: 6, p: [0, 0.4] }, crab: { r: 12, v: 13, p: [1, 3.5] }, leap: { r: 15, v: 24, p: [2.5, 7] }, deer: { r: 16, v: 6, p: [2, 6] },
  flutter: { r: 26, v: 15, p: [0, 0.1] }, bee: { r: 16, v: 20, p: [0.2, 1.1] }, dart: { r: 30, v: 52, p: [0.5, 1.8] }, stay: null,
};
function mvKind(c) {
  const sp = c.sp, s = sp.shape;
  if (s === "butterfly") return "flutter"; if (s === "bee") return "bee"; if (s === "dragonfly") return "dart";
  if (s === "fish") return "fish"; if (s === "strider") return "strider";
  if (s === "duck") return mvWet(c) ? "swim" : "stay"; if (s === "turtle") return mvWet(c) ? "turtle" : "stay";
  if (c.perch || c.trunk || MV_BRANCH.has(sp.id) || sp.id === 120) return "stay";
  if (s === "heron") return "wade"; if (s === "smallbird" || s === "magpie") return "hop"; if (s === "pigeon" || s === "pheasant") return "walk";
  if (s === "squirrel" || s === "chipmunk") return "run"; if (s === "frog") return "leap"; if (s === "ant") return "ant"; if (s === "crab") return "crab"; if (s === "deer") return "deer";
  if (MV_TOP.has(s) || ["weevil", "salamander", "cricket"].includes(s)) return "crawl";
  return "stay";
}
const mvWet = (c) => WATER.has(tileAt(Math.floor(c.hx / T), Math.floor(c.hy / T)));
const MV_HOLD = new Set(["dabble", "preen", "dry", "bask", "call", "mouth", "dive", "hunt", "stir", "rest", "nectar", "pollen", "aphid", "web", "ambush", "drum", "berry", "hang", "quiver", "peck", "forage", "dustbath", "plunge", "sing", "hover", "flick"]);
function mvOk(c, x, y, air, w = 5) {
  if (air) return x > 4 && y > 4 && x < MW * T - 4 && y < MH * T - 4;
  const home = tileAt(Math.floor(c.hx / T), Math.floor(c.hy / T));
  for (const d of [-w, 0, w]) { const t = tileAt(Math.floor((x + d) / T), Math.floor(y / T)); if (WATER.has(home) ? !WATER.has(t) : t !== home) return false; }
  return true;
}
// 한 장면마다: 갈 곳을 정해 부드럽게 빨라졌다 느려지며 가고, 닿으면 쉰다
function moveStep(c, dt, bk) {
  const k = c.mk || (c.mk = mvKind(c)), M = MV[k];
  c.face = c.face === undefined ? (c.flip ? 1 : -1) : c.face + Math.max(-dt * 7, Math.min(dt * 7, (c.flip ? 1 : -1) - c.face)); // 돌아설 때 휙 뒤집히지 않게
  if (c.lastBk === "dive" && bk !== "dive") { c.upT = now; c.wx = undefined; } c.lastBk = bk;
  if (FLYERS.has(c.sp.shape) && M && bk !== "hover" && MV_HOLD.has(bk)) { // 앉을 때는 제자리(꽃·풀)로 날아가서 내려앉는다
    const dx = c.hx - c.x, dy = c.hy - c.y, d = Math.hypot(dx, dy); c.wx = undefined;
    if (d > 1) { const go = Math.min(d, Math.max(12, d * 1.6) * dt); c.airborne = true; c.ang = Math.atan2(dy, dx); if (Math.abs(dx) > 2) c.flip = dx > 0; c.mv = 10; c.x += dx / d * go; c.y += dy / d * go; return; }
  }
  if (!M || MV_HOLD.has(bk) || (c.tut && k !== "flutter" && k !== "dart")) {
    c.mv = (c.mv || 0) * Math.max(0, 1 - dt * 4);
    if (!M && !c.trunk && !bk && now > (c.turnT || 0)) { if (c.turnT && !MV_BRANCH.has(c.sp.id)) c.flip = !c.flip; c.turnT = now + 4 + Math.random() * 7; }
    return;
  }
  const air = c.airborne;
  if (c.wx === undefined) {
    if (now < (c.restT || 0)) { c.mv = (c.mv || 0) * Math.max(0, 1 - dt * 4); return; }
    for (let i = 0; i < 8; i++) {
      const sm = i > 4 ? 0.5 : 1, a = Math.random() * 6.283, r = M.r * sm * (c.tut ? 0.4 : 1) * (0.35 + Math.random() * 0.65), x = c.hx + Math.cos(a) * r, y = c.hy + Math.sin(a) * r * (air ? 0.7 : 0.5);
      if (Math.hypot(x - c.x, y - c.y) < 4 || !mvOk(c, x, y, air, 5 * sm) || !mvOk(c, (x + c.x) / 2, (y + c.y) / 2, air, 5 * sm)) continue;
      c.wx = x; c.wy = y; break;
    }
    if (c.wx === undefined) { c.restT = now + 0.5 + Math.random(); return; }
    c.hd = Math.hypot(c.wx - c.x, c.wy - c.y); if (MV_STRIDE[k]) c.hn = Math.max(1, Math.round(c.hd / MV_STRIDE[k])); // 깡충 횟수: 도착할 때 꼭 땅에 닿게
    c.ang = Math.atan2(c.wy - c.y, c.wx - c.x); if (Math.abs(c.wx - c.x) > 2) c.flip = c.wx > c.x;
  }
  const dx = c.wx - c.x, dy = c.wy - c.y, d = Math.hypot(dx, dy), top = M.v * (k === "strider" || k === "dart" ? Math.min(1, d / 9 + 0.12) : Math.min(1, d / 5 + 0.25));
  c.mv = (c.mv || 0) + (top - (c.mv || 0)) * Math.min(1, dt * (k === "swim" || k === "turtle" ? 2.2 : 8));
  c.gait = (c.gait || 0) + c.mv * dt;
  let go = c.mv * dt;
  if (k === "hop" || k === "run" || k === "leap") go *= mvLift(c) > 0.2 ? 1.3 : 0.4; // 땅에 닿은 동안은 느려진다
  if (d <= Math.max(0.6, go)) { c.x = c.wx; c.y = c.wy; c.wx = undefined; c.restT = now + M.p[0] + Math.random() * (M.p[1] - M.p[0]); return; }
  if (!mvOk(c, c.x + dx / d * go, c.y + dy / d * go, air, 0)) { c.wx = undefined; c.restT = now + 0.4; return; } // 물가·길 끝에 닿으면 멈추고 다른 곳으로
  c.x += dx / d * go; c.y += dy / d * go;
}
const MV_STRIDE = { hop: 7, run: 13, leap: 14 };
const mvLift = (c) => c.wx === undefined || !c.hn ? 0 : Math.abs(Math.sin((1 - Math.hypot(c.wx - c.x, c.wy - c.y) / c.hd) * c.hn * Math.PI)); // 0 땅 ~ 1 가장 높이
// 세로로 나눠 그리기(꼬리 흔들기·날갯짓): f(u) = 그 자리의 위아래 움직임, u 왼쪽 0 ~ 오른쪽 1
const mvBuf = document.createElement("canvas"); // 반투명한 물고기: 조각이 겹친 자리가 진해지지 않게 따로 그려 한 번에 얹는다
function mvCols(b, w, h, f, n = 24, ctx = cv.getContext("2d")) { for (let i = 0; i < n; i++) { const u = i / n, sw = b.naturalWidth / n; ctx.drawImage(b, u * b.naturalWidth, 0, Math.min(sw + 1, b.naturalWidth - u * b.naturalWidth), b.naturalHeight, -w / 2 + u * w, -h + f(u + 0.5 / n), w / n + w / b.naturalWidth, h); } }
// 가로로 나눠 그리기(목·다리): f(v) = 그 높이의 앞뒤 움직임, v 위 0 ~ 아래 1
function mvRows(b, w, h, f, n = 30) { for (let i = 0; i < n; i++) { const v = i / n, sh = b.naturalHeight / n; ctx.drawImage(b, 0, v * b.naturalHeight, b.naturalWidth, Math.min(sh + 1, b.naturalHeight - v * b.naturalHeight), -w / 2 + f(v + 0.5 / n), -h + v * h, w, h / n + h / b.naturalHeight); } }
function mvRing(x, y, r, a) { ctx.strokeStyle = `rgba(236,248,255,${Math.max(0, a)})`; ctx.lineWidth = 0.7; ctx.beginPath(); ctx.ellipse(x, y, r, r * 0.3, 0, 0, 7); ctx.stroke(); }
function mvSinkOf(c) { // 테두리·반짝이 자리도 물 위로 나온 부분에 맞춘다
  if (!SPR[c.sp.id].big || c.state !== "idle") return 0; const bk = c.beh ? c.beh.k : null, s = c.sp.shape;
  if (s === "duck") return bk === "dry" ? 0 : MV_SINK[c.sp.id] || 0.12; if (s === "turtle" && bk !== "bask" && mvWet(c)) return 0.34; if (s === "heron" && !c.perch && mvWet(c)) return 0.1; return 0;
}
function drawLive(c) {
  const sp = c.sp, img = SPR[sp.id], s = sp.scale, id = sp.id, R = STK_R.has(id), k = c.mk || (c.mk = mvKind(c)), idle = c.state === "idle";
  const bk = idle && c.beh ? c.beh.k : null, bt = c.beh ? now - c.beh.t0 : 0, ph = c.ph || 0, spd = idle ? c.mv || 0 : 30, mvg = spd > 1.2, al = c.alpha ?? 1;
  let b = img.big, w = img.width * s, h = img.height * s, x = c.x, y = c.y;
  let face = c.face === undefined ? (c.flip ? 1 : -1) : c.face; if (Math.abs(face) < 0.18) face = face < 0 ? -0.18 : 0.18; if (!idle) face = c.flip ? 1 : -1;
  const fwd = R ? 1 : -1, sx = face * fwd; // fwd: 그림 속에서 앞(머리) 방향, sx: 좌우 크기(음수면 뒤집힘)
  const put = (px, py, rot, kx, ky, fn) => { ctx.save(); ctx.translate(px, py); ctx.scale(sx * kx, ky); if (rot) ctx.rotate(rot * fwd); fn(); ctx.restore(); }; // rot 양수 = 머리를 숙임
  const whole = () => ctx.drawImage(b, -w / 2, -h, w, h), breathe = 1 + Math.sin(now * 2.1 + ph) * 0.012;
  ctx.save(); ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = "high"; ctx.globalAlpha = al;

  if (sp.shape === "duck" && bk !== "dry" || sp.shape === "turtle" && bk !== "bask" && mvWet(c)) { // ── 물에 뜬 새·거북
    const turtle = sp.shape === "turtle", pose = poseImg(sp, "swim"); if (pose) { const H = h * 0.8; b = pose; w = H * pose.naturalWidth / pose.naturalHeight; h = H; }
    const sink = turtle ? 0.34 : MV_SINK[id] || 0.12, bob = Math.sin(now * 1.7 + ph) * 0.45, dir = face < 0 ? -1 : 1, wet = mvWet(c);
    let rot = Math.sin(now * 1.3 + ph) * 0.025, dep = sink * h + bob, show = 1;
    if (bk === "dabble") { const q = Math.min(1, bt / 0.5, Math.max(0, (c.beh.until - now) / 0.5)); rot = q * (1.3 + Math.sin(now * 5 + ph) * 0.09); dep += q * h * 0.22; }
    if (bk === "dive") { const q = Math.min(1, bt / 0.6); rot = 1.2 * Math.sin(q * 1.57); dep = h * (sink + q * q * 1.5); show = q; for (let r = 0; r < 2; r++) { const p = ((bt + r * 0.6) % 1.2) / 1.2; mvRing(x, y, 3 + p * 12, 0.8 * (1 - p)); } if (q >= 1) { ctx.restore(); return; } }
    const up = c.upT ? (now - c.upT) / 0.7 : 1; if (up < 1) { dep += h * (1 - up) * (1 - up); rot -= 0.35 * (1 - up); mvRing(x, y, 4 + up * 12, 0.9 * (1 - up)); }
    if (bk === "preen") rot += 0.04 * Math.sin(now * 7 + ph);
    const nod = /물닭/.test(sp.name) && mvg ? 1.1 : 0, pre = bk === "preen" ? 1 : 0; // 물닭 무리는 헤엄칠 때 고개를 까딱, 깃을 다듬을 때는 고개를 뒤로
    const body = () => nod || pre ? mvRows(b, w, h, (v) => { const t = Math.max(0, 0.5 - v) * 2; return fwd * t * (nod * Math.sin(now * 8 + ph) - pre * w * 0.14 * (1 + 0.3 * Math.sin(now * 8 + ph))); }) : whole();
    if (wet) { // 물에 비친 모습과 물살
      ctx.save(); ctx.beginPath(); ctx.rect(x - w * 1.5, y, w * 3, h); ctx.clip(); ctx.globalAlpha = 0.2 * al; ctx.translate(x + Math.sin(now * 2.6 + ph) * 0.4, y); ctx.scale(sx, -0.55); ctx.translate(0, dep); if (Math.abs(rot) < 0.3) whole(); ctx.restore();
      if (mvg && bk !== "dabble") { const a = Math.min(1, spd / 7) * 0.75; ctx.lineWidth = 0.7; for (let r = 0; r < 3; r++) { const p = (now * 0.9 + r / 3) % 1, L = w * (0.35 + p * 0.75), o = 1 + p * 5; ctx.strokeStyle = `rgba(236,248,255,${a * (1 - p)})`; ctx.beginPath(); ctx.moveTo(x - dir * (L - 3), y - o * 0.5); ctx.lineTo(x - dir * (L + 2), y - o * 0.5 - 0.8); ctx.moveTo(x - dir * (L - 3), y + o * 0.5); ctx.lineTo(x - dir * (L + 2), y + o * 0.5 + 0.8); ctx.stroke(); } }
    }
    ctx.save(); if (wet) { ctx.beginPath(); ctx.rect(x - w * 1.5, y - h * 3, w * 3, h * 3); ctx.clip(); }
    if (bk === "dabble" || bk === "dive") { const cy = y + dep - h * 0.42; put(x, cy, rot, 1, 1, () => { ctx.translate(0, h * 0.45); whole(); }); } else put(x, y + dep, rot, 1, 1, body);
    ctx.restore();
    if (wet) { const e = w * (bk === "dabble" ? 0.26 : turtle ? 0.42 : 0.4) * (1 - (show < 1 ? show * 0.5 : 0)); ctx.lineWidth = 0.8; ctx.strokeStyle = "rgba(236,248,255,.8)"; ctx.beginPath(); ctx.ellipse(x, y - 0.3, e, 1.3, 0, 0.1, Math.PI - 0.1); ctx.stroke(); mvRing(x, y + 0.3, e + 2 + Math.sin(now * 2 + ph), 0.4); }
    ctx.restore(); return;
  }
  if (bk === "dry") { // ── 가마우지: 말뚝 위에서 날개 말리기
    mvRing(x, y, 4.5 + Math.sin(now * 2), 0.7); const f = Math.max(0, Math.sin(now * 0.9 + ph)) * Math.sin(now * 9) * h * 0.05;
    put(x, y + 1, 0, 1, breathe, () => mvCols(b, w, h, (u) => f * Math.pow(Math.abs(u - 0.5) * 2, 1.6))); ctx.restore(); return;
  }
  if (k === "fish") { // ── 물고기: 물속에서 꼬리를 흔들며
    const wag = 0.1 + Math.min(0.16, spd * 0.012), f = 5 + spd * 0.5, tilt = bk === "mouth" ? -0.42 : idle && c.wx !== undefined ? Math.max(-0.3, Math.min(0.3, Math.sin(c.ang || 0) * 0.35)) : 0;
    ctx.globalAlpha = 0.16 * al; ctx.fillStyle = "#12324a"; ctx.beginPath(); ctx.ellipse(x + 1, y + 5, w * 0.4, 1.8, 0, 0, 7); ctx.fill();
    const q = 5, g = mvBuf.getContext("2d"), bw = Math.ceil(w * 1.1 * q), bh = Math.ceil(h * 1.8 * q); if (mvBuf.width !== bw || mvBuf.height !== bh) { mvBuf.width = bw; mvBuf.height = bh; } g.setTransform(1, 0, 0, 1, 0, 0); g.clearRect(0, 0, bw, bh); g.setTransform(q, 0, 0, q, bw / 2, bh - h * 0.4 * q); g.imageSmoothingEnabled = true; g.imageSmoothingQuality = "high";
    mvCols(b, w, h, (u) => { const t = R ? 1 - u : u; return Math.sin(now * f + ph - t * 3.4) * h * wag * t * t; }, 30, g);
    ctx.globalAlpha = 0.72 * al; put(x, y + (bk === "mouth" ? 1.5 : 0), tilt, 1, 1, () => ctx.drawImage(mvBuf, -bw / q / 2, -(bh / q - h * 0.4), bw / q, bh / q));
    if (bk === "mouth") { const p = (now * 0.9 + ph) % 1; mvRing(x + (face < 0 ? -1 : 1) * w * 0.42, y - h * 0.75, 1.5 + p * 7, 0.9 * (1 - p)); }
    ctx.restore(); return;
  }
  if (k === "strider") { mvRing(x, y - h * 0.1, w * 0.42, 0.45); if (mvg) { ctx.strokeStyle = "rgba(236,248,255,.6)"; ctx.lineWidth = 0.6; const a = c.ang || 0; ctx.beginPath(); ctx.moveTo(x - Math.cos(a) * 5, y - Math.sin(a) * 5); ctx.lineTo(x - Math.cos(a) * 12, y - Math.sin(a) * 12); ctx.stroke(); } put(x, y, 0, 1, 1, whole); ctx.restore(); return; }
  if (k === "flutter" || k === "dart" || k === "bee" || sp.id === 120) { // ── 나는 곤충, 정지 비행하는 황조롱이
    const on = c.airborne || !idle, rest = !on, hi = sp.id === 120 ? 15 : on ? 10 : 0; shadow(x, y + 2, rest ? 3 : 4, 1.4, 0.18);
    const cy = y - hi - h / 2 + (on ? Math.sin(now * (k === "flutter" ? 5.2 : 2.6) + ph) * (k === "flutter" ? 2.4 : 1) : 0); let rot = 0, kx = 1, ky = 1;
    if (k === "flutter") { kx = rest ? 0.62 + 0.38 * Math.sin(now * 1.6 + ph) : 0.24 + 0.76 * Math.abs(Math.cos(now * (idle ? 8 : 15) + ph)); rot = (rest ? 0.12 : 0.3 * Math.sin(now * 1.7 + ph) + (c.wx !== undefined ? Math.cos(c.ang || 0) * 0.35 : 0)); }
    ctx.translate(x, cy);
    if (k === "flutter") { ctx.rotate(rot); ctx.scale(kx, 1); ctx.drawImage(b, -w / 2, -h / 2, w, h); }
    else if (k === "dart") { // 잠자리: 머리를 가는 쪽으로, 날개는 빠르게 떨림
      const want = c.ang === undefined ? 0 : c.ang + Math.PI / 2; c.dr = c.dr === undefined ? want : c.dr + Math.atan2(Math.sin(want - c.dr), Math.cos(want - c.dr)) * 0.12; ctx.rotate(id === 16 ? c.dr + 0.95 : c.dr);
      if (on) { ctx.globalAlpha = 0.4 * al; ctx.save(); ctx.rotate(Math.sin(now * 55) * 0.07); ctx.drawImage(b, -w / 2, -h / 2, w, h); ctx.restore(); ctx.globalAlpha = al; } ctx.drawImage(b, -w / 2, -h / 2, w, h);
    } else if (sp.id === 120) { const q = (now * 0.4 + ph) % 1 < 0.7 ? 1 : 0.15; ctx.translate(0, h / 2); mvCols(b, w, h, (u) => -Math.sin(now * 17 + ph) * q * h * 0.22 * Math.pow(Math.abs(u - 0.5) * 2, 1.5), 20); }
    else { ctx.scale(sx, 1); ctx.rotate((mvg ? 0.12 : 0.04) * fwd + Math.sin(now * 4 + ph) * 0.05); if (on) { ctx.globalAlpha = 0.35 * al; ctx.drawImage(b, -w / 2, -h / 2 + Math.sin(now * 70) * 0.9, w, h); ctx.globalAlpha = al; } ctx.drawImage(b, -w / 2, -h / 2 + Math.sin(now * 60) * 0.25, w, h); }
    ctx.restore(); return;
  }
  // ── 걷고 뛰고 앉은 동물
  if (c.perch) y -= c.trunk ? 7 : 15;
  const wade = k === "wade" && mvWet(c), lift = k === "hop" || k === "run" || k === "leap" ? (idle ? mvLift(c) : Math.abs(Math.sin(c.t * 9))) : 0;
  if (!c.perch && !c.trunk && !wade && !MV_BRANCH.has(id)) shadow(x, c.y, Math.max(2.5, w * 0.3) * (1 - lift * 0.3), 1.5, 0.24);
  if (MV_TOP.has(sp.shape)) { // 위에서 본 벌레
    const want = c.ang === undefined || c.trunk || c.perch ? 0 : c.ang + Math.PI / 2; c.dr = c.dr === undefined ? want : c.dr + Math.atan2(Math.sin(want - c.dr), Math.cos(want - c.dr)) * 0.08;
    ctx.translate(x, y - h / 2); ctx.rotate(c.dr + (mvg ? Math.sin(now * 16 + ph) * 0.07 : Math.sin(now * 1.5 + ph) * 0.015)); ctx.drawImage(b, -w / 2, -h / 2, w, h); ctx.restore(); ctx.save(); mvMarks(c, bk, bt, x, y, w, h); ctx.restore(); return;
  }
  let rot = 0, ox = 0, oy = 0, ky = breathe, kx = 1, rows = null, cols = null; const g = (c.gait || 0);
  if (k === "hop") { oy = -lift * 4.2; rot = lift ? (0.5 - lift) * 0.14 : 0; }
  else if (k === "run") { oy = -lift * 4.6; rot = lift > 0.02 ? (0.5 - lift) * 0.22 : 0; kx = 1 + lift * 0.07; if (!mvg) cols = (u) => { const t = Math.max(0, (R ? 1 - u : u) - 0.5) * 2; return Math.max(0, Math.sin(now * 1.1 + ph)) * Math.sin(now * 10) * t * t * 1.3; }; }
  else if (k === "leap") { oy = -lift * 9; rot = lift > 0.02 ? -0.22 * lift : 0; ky = breathe + lift * 0.06; }
  else if (k === "walk" || k === "wade" || k === "deer") { // 한 걸음마다 다리를 앞뒤로, 비둘기·꿩·백로는 고개를 까딱
    const st = k === "deer" ? 5 : k === "wade" ? 4.5 : 3.2, q = g / st * Math.PI, m = Math.min(1, spd / 3), neck = k === "deer" ? 0.4 : k === "wade" ? 1.5 : 1.2; oy = -Math.abs(Math.sin(q)) * 0.7 * m;
    if (mvg) rows = (v) => fwd * (v > 0.72 ? Math.sin(q) * (v - 0.72) / 0.28 * 1.5 : v < 0.45 ? Math.sin(q * 2) * (0.45 - v) / 0.45 * neck : 0) * m;
  } else if (k === "crab") { oy = mvg ? -Math.abs(Math.sin(now * 18)) * 0.8 : 0; rot = mvg ? Math.sin(now * 18) * 0.04 : 0; }
  else if (sp.shape === "salamander" ) cols = (u) => Math.sin(now * (mvg ? 8 : 1.4) - (R ? 1 - u : u) * 5 + ph) * h * (mvg ? 0.07 : 0.02);
  else if (k === "ant" || k === "crawl") rot = mvg ? Math.sin(now * 18 + ph) * 0.045 : 0;
  else if (sp.shape === "mantis" || sp.shape === "damselfly" || sp.shape === "spider") rot = Math.sin(now * 1.25 + ph) * 0.05; // 바람에 흔들리듯
  else if (k === "stay" && sp.shape === "deer") rows = (v) => v < 0.42 ? fwd * Math.max(0, Math.sin(now * 0.5 + ph)) * (0.42 - v) / 0.42 * 1.6 : 0; // 고라니: 선 채로 고개를 움직인다
  else if (sp.shape === "owl") rows = (v) => (v < 0.36 ? Math.sin(now * 0.7 + ph) * 1 * Math.min(1, (0.36 - v) / 0.12) : 0);
  else if (c.perch || MV_BRANCH.has(id)) { const t = (now * 0.35 + ph) % 1; rot = t < 0.12 ? Math.sin(t / 0.12 * Math.PI) * 0.1 : 0; } // 앉은 새: 이따금 고개·몸을 까딱
  if (sp.shape === "cricket" && mvg) oy = -Math.abs(Math.sin(g * 0.9)) * 2;
  if (["peck", "forage", "berry", "aphid"].includes(bk)) { const t = (bt * 0.9 + ph) % 1.6; rot = t < 1 ? Math.pow(Math.abs(Math.sin(t * Math.PI * 2)), 0.7) * (bk === "berry" ? 0.22 : 0.5) : 0; } // 콕콕 쪼고 잠깐 고개 들기
  if (bk === "haul") ox = Math.sin(now * 20) * 0.2;
  if (bk === "preen") rot = -0.06 + Math.sin(now * 7 + ph) * 0.05;
  if (bk === "flick" || bk === "quiver") cols = (u) => { const t = Math.max(0, (R ? 1 - u : u) - 0.55) / 0.45; return Math.sin(now * (bk === "quiver" ? 34 : 9)) * t * t * 1.6; };
  if (bk === "drum") { const t = (bt + ph) % 2; rot = t < 0.9 ? Math.max(0, Math.sin(now * 42)) * 0.07 : 0; }
  if (bk === "hang") { ctx.save(); ctx.translate(x, y - h); ctx.rotate(Math.PI + Math.sin(now * 2 + ph) * 0.1); ctx.scale(sx, 1); whole(); ctx.restore(); ctx.restore(); return; }
  if (bk === "climb") { oy = -Math.abs(Math.sin(bt * 0.8)) * 10; rot = -0.9; }
  if (bk === "dustbath") { rot = Math.sin(now * 13) * 0.13; ky = 0.9; }
  if (bk === "hop") { const p = (bt * 1.4) % 1; oy = -Math.abs(Math.sin(p * Math.PI)) * 5; ox = (Math.sin(Math.floor(bt * 1.4) * 2.3) * (1 - p) + Math.sin(Math.floor(bt * 1.4 + 1) * 2.3) * p) * 6; }
  if (bk === "call") { const q = Math.max(0, Math.sin(now * 7 + ph)); if (sp.shape === "cicada") ox = Math.sin(now * 60) * 0.25; else { kx = 1 + q * 0.07; ky = 1 + q * 0.04; } }
  if (bk === "sing") rot = -0.12 + Math.sin(now * 9) * 0.04;
  if (bk === "stir") rows = (v) => v > 0.7 ? Math.sin(now * 14 + ph) * (v - 0.7) / 0.3 * 1.8 : 0;
  if (bk === "hunt") { // 목을 움츠려 노리다가 번개처럼 찌른다
    const t = bt % 3.6, a = t < 2.7 ? -Math.min(1, t / 1.6) * 0.16 : t < 2.86 ? (t - 2.7) / 0.16 : t < 3.05 ? 1 : Math.max(0, 1 - (t - 3.05) / 0.5); rot = a > 0 ? a * 0.4 : a * 0.5; rows = a > 0 ? (v) => fwd * Math.pow(Math.max(0, 0.55 - v) / 0.55, 1.3) * a * w * 0.3 : null;
    if (t > 2.8 && t < 3.5) mvRing(x + (face < 0 ? -1 : 1) * w * 0.6, c.y, 2 + (t - 2.8) * 11, 1 - (t - 2.8) / 0.7);
  }
  if (bk === "plunge") { const p = Math.min(1, bt / 1.6), q = Math.sin(p * Math.PI); oy = q * 16; rot = p < 0.5 ? q * 0.9 : -q * 0.3; if (p > 0.4 && p < 0.7) mvRing(x, y + 16, 3 + (p - 0.4) * 30, 0.9 - (p - 0.4) * 3); }
  const draw = () => rows ? mvRows(b, w, h, rows) : cols ? mvCols(b, w, h, cols) : whole();
  if (wade) { // 물에 발목까지 잠긴 백로·왜가리
    const dep = h * 0.1; ctx.save(); ctx.beginPath(); ctx.rect(x - w * 2, y, w * 4, h); ctx.clip(); ctx.globalAlpha = 0.17 * al; ctx.translate(x + Math.sin(now * 2.4 + ph) * 0.4, y); ctx.scale(sx, -0.6); ctx.translate(0, dep); whole(); ctx.restore();
    ctx.save(); ctx.beginPath(); ctx.rect(x - w * 2, y - h * 2, w * 4, h * 2); ctx.clip(); put(x + ox, y + dep + oy, rot, kx, ky, draw); ctx.restore(); mvRing(x, y, 3.4 + Math.sin(now * 2 + ph) * 0.8, 0.7); if (mvg || bk === "stir") { const p = (now * 1.1 + ph) % 1; mvRing(x, y, 3 + p * 8, 0.7 * (1 - p)); }
  } else put(x + ox, y + oy, rot, kx, ky, draw);
  ctx.restore(); ctx.save(); mvMarks(c, bk, bt, x, y, w, h); ctx.restore();
}
// 놀라서 날아오르는 새: 몸은 앞으로 뻗고 날개는 어깨·손목 두 마디로 젓는다. 크기 단위는 스티커 너비
const FLY_BODY = { // len 몸 길이, fat 굵기, head 머리, beak 부리, neck 목(앞으로), leg 다리(뒤로), tail 꼬리, span 날개, f 빠르기
  heron: { len: 0.3, fat: 0.085, head: 0.06, beak: 0.17, neck: 0.1, leg: 0.38, tail: 0.1, span: 0.72, f: 9 }, duck: { len: 0.32, fat: 0.1, head: 0.075, beak: 0.08, neck: 0.15, leg: 0, tail: 0.12, span: 0.5, f: 22 },
  smallbird: { len: 0.26, fat: 0.115, head: 0.1, beak: 0.06, neck: 0.02, leg: 0, tail: 0.28, span: 0.46, f: 26 }, woodpecker: { len: 0.28, fat: 0.1, head: 0.09, beak: 0.1, neck: 0.03, leg: 0, tail: 0.24, span: 0.46, f: 22 },
  pigeon: { len: 0.3, fat: 0.11, head: 0.075, beak: 0.05, neck: 0.05, leg: 0, tail: 0.26, span: 0.52, f: 20 }, magpie: { len: 0.27, fat: 0.095, head: 0.08, beak: 0.08, neck: 0.03, leg: 0, tail: 0.46, span: 0.46, f: 17 },
};
const FLY_COL = { 2: { W: "#7a6650", tip: "#463a2e" }, 18: { W: "#8d8a85", tip: "#55504a" }, 31: { W: "#8a8f94", tip: "#55585c" }, 64: { W: "#23364f", tip: "#e8ebee" }, 11: { H: "#f3f3ee", Y: "#9aa4ad", L: "#eceeed", W: "#8f9aa5", tip: "#2b2f36" }, 10: { tip: "#f4f4ef" }, 24: { tip: "#f4f4ef" }, 25: { W: "#a9b1b8", tip: "#8b949c" }, 20: { H: "#1f232b", Y: "#20242c", L: "#191c23", W: "#3b342f", T: "#191c23", tip: "#15171c" }, 36: { W: "#7f8d99", L: "#f0f0ea", Y: "#8a9a6a" } };
function flyLive(c) {
  const sp = c.sp, F = FLY_BODY[sp.shape] || FLY_BODY.smallbird, r = (FLY_ROLE[sp.shape] || FLY_ROLE.smallbird).split(" "), col = (ch) => sp.pal[ch] || BASE_PAL[ch] || "#333", O = FLY_COL[sp.id] || {};
  const C = { H: O.H || col(r[0]), B: col(r[1]), Y: O.Y || col(r[3]), L: O.L || col(r[4]), W: O.W || col(r[5]), T: O.T || col(r[6]) }; C.tip = O.tip || shadeHex(C.W, -0.3);
  const u = Math.max(SPR[sp.id].width, SPR[sp.id].height) * sp.scale * 1.15, a = c.t * F.f + (c.ph || 0), s1 = Math.sin(a), s2 = Math.sin(a - 0.9), glide = Math.max(-0.5, Math.min(0.5, Math.atan2(c.vy, Math.abs(c.vx) + 20) * 0.6));
  const P = (d) => new Path2D(d), n = (v) => v.toFixed(3), hx = -F.len / 2 - F.neck - F.head * 0.5, hy = -0.05 - F.neck * 0.25;
  const wing = (back) => { const ox = back ? 0.05 : 0, wx = 0.02 + ox, wy = -s1 * F.span * 0.5, tx = 0.16 + ox, ty = wy - s2 * F.span * 0.55, ch = F.len * 0.62; return [P(`M${n(-ch * 0.6 + ox)} -0.03Q${n(wx - 0.1)} ${n(wy * 0.6)} ${n(wx - 0.04)} ${n(wy)}L${n(wx + ch * 0.75)} ${n(wy * 0.8)}Q${n(ch * 0.75 + ox)} ${n(wy * 0.3)} ${n(ch * 0.62 + ox)} 0.02Z`), P(`M${n(wx - 0.04)} ${n(wy)}Q${n(wx + 0.02)} ${n((wy + ty) / 2)} ${n(tx)} ${n(ty)}Q${n(tx + 0.07)} ${n((ty + wy) / 2)} ${n(wx + ch * 0.75)} ${n(wy * 0.8)}Z`)]; };
  const [w1, w2] = wing(false), [b1, b2] = wing(true), e = F.len / 2;
  const parts = [[b2, shadeHex(C.tip, -0.12)], [b1, shadeHex(C.W, -0.15)]];
  if (F.leg) parts.push([P(`M${n(e * 0.6)} 0.02L${n(e + F.leg)} 0.035L${n(e + F.leg)} 0.055L${n(e * 0.6)} 0.05Z`), "#3c3a36"]);
  parts.push([P(`M${n(e * 0.7)} -0.035L${n(e + F.tail)} -0.03L${n(e + F.tail * 0.96)} 0.045L${n(e * 0.7)} 0.045Z`), C.T]);
  parts.push([P(`M${n(hx - F.head * 0.6)} ${n(hy - 0.016)}L${n(hx - F.head - F.beak)} ${n(hy + 0.016)}L${n(hx - F.head * 0.6)} ${n(hy + 0.03)}Z`), C.B]);
  if (F.neck > 0.04) parts.push([P(`M${n(hx)} ${n(hy - F.head * 0.7)}Q${n(-e)} ${n(-F.fat * 0.9)} ${n(-e * 0.3)} ${n(-F.fat)}L${n(-e * 0.3)} ${n(F.fat * 0.8)}Q${n(-e)} ${n(F.fat * 0.7)} ${n(hx)} ${n(hy + F.head * 0.75)}Z`), C.H]);
  const el = (x, y, a1, b3) => { const p = new Path2D(); p.ellipse(x, y, a1, b3, 0, 0, 7); return p; };
  parts.push([el(0, 0, e * 1.12, F.fat), C.Y], [el(-0.01, F.fat * 0.45, e * 0.9, F.fat * 0.5), C.L, 1], [el(hx, hy, F.head, F.head * 0.86), C.H], [w1, C.W], [w2, C.tip]);
  shadow(c.hx ?? c.x, (c.hy ?? c.y) + 1, 4 * sp.scale * Math.max(0, 1 - c.t), 1.4, 0.2 * (c.alpha ?? 1));
  ctx.save(); ctx.globalAlpha = c.alpha ?? 1; ctx.translate(c.x, c.y - 10 - (c.perch ? 8 : 0)); ctx.scale(c.flip ? -u : u, u); ctx.rotate(-glide); ctx.lineJoin = "round";
  ctx.strokeStyle = "#fff"; ctx.lineWidth = 0.075; for (const [p, , thin] of parts) if (!thin) ctx.stroke(p);
  for (const [p, f, thin] of parts) { ctx.fillStyle = f; ctx.fill(p); if (!thin) { ctx.strokeStyle = "rgba(38,30,26,.75)"; ctx.lineWidth = 0.014; ctx.stroke(p); } }
  if (sp.id === 11) { ctx.strokeStyle = "#23262c"; ctx.lineWidth = 0.022; ctx.beginPath(); ctx.moveTo(hx - 0.03, hy - 0.03); ctx.lineTo(hx + 0.13, hy - 0.01); ctx.stroke(); }
  ctx.fillStyle = "#fff"; ctx.beginPath(); ctx.arc(hx - F.head * 0.3, hy - F.head * 0.18, F.head * 0.26, 0, 7); ctx.fill(); ctx.fillStyle = "#17120f"; ctx.beginPath(); ctx.arc(hx - F.head * 0.33, hy - F.head * 0.18, F.head * 0.18, 0, 7); ctx.fill(); ctx.restore();
}
// 행동을 알려 주는 작은 표시(음표·소리·도토리·모래·거미줄)
function mvMarks(c, bk, bt, x, y, w, h) {
  const top = y - h - 2, d = c.flip ? 1 : -1, dot = (px, py, r, col) => { ctx.fillStyle = col; ctx.beginPath(); ctx.arc(px, py, r, 0, 7); ctx.fill(); };
  if (bk === "sing") { ctx.fillStyle = "#fff6c8"; ctx.font = "7px sans-serif"; ctx.globalAlpha = 1 - (bt * 0.7 % 1); ctx.fillText("♪", x + d * 5 + Math.sin(now * 3) * 2, top - (bt * 0.7 % 1) * 9); }
  if (bk === "call") for (let r = 0; r < 2; r++) { const p = (now * 1.2 + c.ph + r * 0.5) % 1; ctx.strokeStyle = `rgba(255,255,255,${0.9 * (1 - p)})`; ctx.lineWidth = 0.8; ctx.beginPath(); ctx.arc(x + d * w * 0.4, y - h * 0.6, 2 + p * 6, d > 0 ? -0.9 : 2.24, d > 0 ? 0.9 : 4.04); ctx.stroke(); }
  if (bk === "bask") sparkle(x + 4, top, now * 3 + c.ph);
  if (bk === "carry" || bk === "cache") { dot(x + d * w * 0.46, y - h * 0.62, 1.3, "#a8783a"); dot(x + d * w * 0.46, y - h * 0.62 - 0.9, 0.9, "#6a4a2a"); }
  if (bk === "berry") { dot(x + d * w * 0.5, y - h * 0.55, 0.9, "#c83a3a"); dot(x + d * w * 0.58, y - h * 0.5, 0.9, "#c83a3a"); }
  if (bk === "aphid") { dot(x - 3, y + 1, 0.6, "#8ad04a"); dot(x + 3, y, 0.6, "#8ad04a"); }
  if (bk === "dustbath") for (let i = 0; i < 6; i++) { const p = (now * 1.6 + i / 6) % 1; ctx.globalAlpha = 0.8 * (1 - p); dot(x + (i - 2.5) * 2.4 * (0.6 + p), y - p * 7, 0.9, "#d8c08c"); }
  if (bk === "drum") { const p = (now * 3) % 1; if ((bt + c.ph) % 2 < 0.9) { ctx.globalAlpha = 1 - p; dot(x + d * (w * 0.2 + p * 5), y - h * 0.7 + p * 6, 0.6, "#c8a070"); } }
  if (bk === "web") { ctx.strokeStyle = "rgba(240,248,255,.6)"; ctx.lineWidth = 0.4; const cy = y - h / 2; for (let i = 0; i < 8; i++) { const a = i * Math.PI / 4; ctx.beginPath(); ctx.moveTo(x, cy); ctx.lineTo(x + Math.cos(a) * 13, cy + Math.sin(a) * 13); ctx.stroke(); } for (let r = 4; r <= 12; r += 4) { ctx.beginPath(); ctx.arc(x, cy, r, 0, 7); ctx.stroke(); } }
}
