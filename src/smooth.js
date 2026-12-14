// ───────────────────────── 부드러운 지도(시험판, MAP.vec이 있는 구역만) ─────────────────────────
// tools/build.py가 game.html의 /*__SMOOTH__*/ 자리에 넣는다. 자료: tools/make_smooth_school.py
// 칸 대신 실제 지도의 선·다각형(칸 좌표)으로 땅·건물을 그리고, 걷기 판정도 그 모양으로 한다. 칸(ROWS)은 생물 자리 고르기에만 쓴다.
const SM = { k: 4, parts: [], mask: null, mw: 0, trees: [] };
const SMQ = 4; // 걷기 판정 그림 한 점 = 4픽셀(1m)
const SM_FONT = '"Pretendard","Apple SD Gothic Neo","Noto Sans KR",sans-serif';
const TAU = Math.PI * 2;
function smPath(g, pts, ox = 0, oy = 0) {
  g.beginPath();
  pts.forEach(([x, y], i) => i ? g.lineTo(x * T + ox, y * T + oy) : g.moveTo(x * T + ox, y * T + oy));
  g.closePath();
}
function smCurve(g, pts) { // 꺾인 길을 둥글게
  g.beginPath(); g.moveTo(pts[0][0] * T, pts[0][1] * T);
  if (pts.length === 2) g.lineTo(pts[1][0] * T, pts[1][1] * T);
  for (let i = 1; i < pts.length - 1; i++) {
    const a = pts[i], b = pts[i + 1], e = i === pts.length - 2 ? b : [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
    g.quadraticCurveTo(a[0] * T, a[1] * T, e[0] * T, e[1] * T);
  }
}
function smDot(g, x, y, r, c) { g.fillStyle = c; g.beginPath(); g.arc(x, y, r, 0, TAU); g.fill(); }
// 네 점 안의 자리(a: 앞뒤 0~1, c: 좌우 0~1) → 픽셀
function smAt(p, a, c) {
  const m = (i) => ((p[0][i] + (p[1][i] - p[0][i]) * c) * (1 - a) + (p[3][i] + (p[2][i] - p[3][i]) * c) * a) * T;
  return [m(0), m(1)];
}
function smLines(g, p, pts, close) {
  g.beginPath();
  pts.forEach(([a, c], i) => { const [x, y] = smAt(p, a, c); if (i) g.lineTo(x, y); else g.moveTo(x, y); });
  if (close) g.closePath();
  g.stroke();
}

// 걷기 판정: 학교 울타리 안이고 건물·차·나무가 아닌 곳
function smMask() {
  const V = MAP.vec, c = document.createElement("canvas"), q = T / SMQ;
  c.width = MW * q; c.height = MH * q;
  const g = c.getContext("2d", { willReadFrequently: true });
  g.scale(1 / SMQ, 1 / SMQ); g.lineJoin = "round";
  g.fillStyle = "#fff"; smPath(g, V.bound); g.fill();
  g.fillStyle = g.strokeStyle = "#000";
  g.lineWidth = 12; smPath(g, V.bound); g.stroke();
  g.lineWidth = 3; for (const b of V.blds) { smPath(g, b.p); g.fill(); g.stroke(); }
  for (const [x, y, a] of V.cars) { g.save(); g.translate(x * T, y * T); g.rotate(a); g.fillRect(-13, -7, 26, 14); g.restore(); }
  for (const p of props) if (p.kind === "tree") { g.beginPath(); g.arc(p.x, p.y, 5, 0, TAU); g.fill(); }
  const d = g.getImageData(0, 0, c.width, c.height).data;
  SM.mw = c.width; SM.mask = new Uint8Array(c.width * c.height);
  for (let i = 0; i < SM.mask.length; i++) SM.mask[i] = d[i * 4] > 127 ? 1 : 0;
}
function smWalk(x, y) {
  const a = Math.floor(x / SMQ), b = Math.floor(y / SMQ);
  return a >= 0 && b >= 0 && a < SM.mw && SM.mask[b * SM.mw + a] === 1;
}

// 건물에 가려 안 보이는 칸: 생물이 나타나지 않게(지붕 위에 있는 것처럼 보임)
function smHidden(x, y) {
  const inP = (px, py, p) => { let r = false; p.forEach((a, i) => { const b = p[(i + 1) % p.length]; if ((a[1] > py) !== (b[1] > py) && px < (b[0] - a[0]) * (py - a[1]) / (b[1] - a[1]) + a[0]) r = !r; }); return r; };
  return MAP.vec.blds.some((b) => { for (let k = 0; k <= b.h / T + 0.4; k += 0.4) if (inP(x + 0.5, y + 0.5 + k, b.p)) return true; return false; });
}
// 벽 한 면(0~L, 0~h 좌표로 기울여 둔 상태에서 그림)
function smWall(g, b, L, right) {
  const h = b.h, fl = b.fl || 1, fh = (h - 3) / fl;
  const C = b.out ? (right ? ["#c9c8c0", "#d6d5cd"] : ["#dddcd4", "#e6e5dd"]) : right ? ["#dcbf97", "#e9d2ae"] : ["#f0d5ab", "#fbe8c8"];
  const gr = g.createLinearGradient(0, 0, 0, h); gr.addColorStop(0, C[1]); gr.addColorStop(1, C[0]);
  g.fillStyle = gr; g.fillRect(0, 0, L + 0.3, h);
  if (L > 16) for (let f = 0; f < fl; f++) {
    const y = 2.5 + f * fh, wh = fl > 1 ? fh * 0.5 : Math.min(8, h * 0.36), n = Math.floor((L - 5) / 13), gap = (L - n * 10) / (n + 1);
    if (fl > 1) { g.fillStyle = b.out ? "rgba(90,90,80,.2)" : right ? "#c79f72" : "#dcb384"; g.fillRect(0, y + fh - 2, L, 1.1); } // 층 사이 띠
    for (let i = 0; i < n; i++) {
      const x = gap + i * (10 + gap), wy = y + 1.3;
      g.fillStyle = "#fffaf0"; g.fillRect(x - 0.7, y + 0.6, 11.4, wh + 1.6);
      g.fillStyle = right ? "#4f7690" : "#6d9dbb"; g.fillRect(x, wy, 10, wh);
      g.fillStyle = "rgba(255,255,255,.35)"; g.beginPath(); g.moveTo(x + 1, wy + wh); g.lineTo(x + 3.5, wy); g.lineTo(x + 5, wy); g.lineTo(x + 2.5, wy + wh); g.fill();
      g.fillStyle = "#fffaf0"; g.fillRect(x + 4.7, wy, 0.7, wh);
    }
  }
  g.fillStyle = "rgba(70,50,30,.28)"; g.fillRect(0, h - 2.5, L, 2.5);
}
// 현관 + 시계 + 학교 이름
function smEntrance(g, b, L) {
  const h = b.h, x = L * 0.42;
  g.fillStyle = "#f8efdc"; g.fillRect(x - 17, 0, 34, h);
  g.fillStyle = "#e0c79d"; g.fillRect(x - 17, 0, 1, h); g.fillRect(x + 16, 0, 1, h);
  smDot(g, x, 8, 5.6, "#fff"); g.strokeStyle = "#31566b"; g.lineWidth = 1.2; g.stroke();
  g.lineWidth = 0.9; g.beginPath(); g.moveTo(x, 4.4); g.lineTo(x, 8); g.lineTo(x + 2.7, 9.2); g.stroke();
  g.fillStyle = "#2f6b57"; g.fillRect(x - 30, 16, 60, 11);
  g.fillStyle = "#fff"; g.font = "800 8.6px " + SM_FONT; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(b.sign, x, 21.8);
  g.fillStyle = "#40606e"; g.fillRect(x - 12, h - 14, 24, 14);
  g.fillStyle = "#a9d2e2"; for (let i = 0; i < 4; i++) g.fillRect(x - 11 + i * 5.7, h - 13, 4.8, 13);
  g.fillStyle = "#7d8a90"; g.fillRect(x - 16, h - 17, 32, 3.4);
}
// 건물 하나: 바닥 모양을 h만큼 위로 올린 지붕 + 앞(남쪽)으로 보이는 벽
function smBuilding(g, b, winter) {
  const h = b.h, n = b.p.length, next = (i) => b.p[(i + 1) % n];
  let area = 0; b.p.forEach((p, i) => { const q = next(i); area += p[0] * q[1] - q[0] * p[1]; });
  const edges = [];
  b.p.forEach((p, i) => { const q = next(i); if ((p[0] - q[0]) * Math.sign(area) > 0.02) edges.push(p[0] < q[0] ? [p, q] : [q, p]); });
  edges.sort((a, c) => a[0][1] + a[1][1] - c[0][1] - c[1][1]);
  for (const [p, q] of edges) {
    const dx = (q[0] - p[0]) * T, dy = (q[1] - p[1]) * T, L = Math.hypot(dx, dy);
    g.save(); g.transform(dx / L, dy / L, 0, 1, p[0] * T, p[1] * T - h);
    smWall(g, b, L, dy < 0);
    if (b.door && Math.hypot(p[0] - b.door[0][0], p[1] - b.door[0][1]) < 0.6 && L > 60) smEntrance(g, b, L);
    g.restore();
  }
  // 지붕
  const R = winter ? ["#eef3f5", "#dfe8ec"] : { green: ["#5fae93", "#4b987e"], garden: ["#b9b09a", "#a79e88"], blue: ["#6f9cc0", "#5783aa"] }[b.roof] || ["#bdbcb4", "#aeada5"];
  const ys = b.p.map((p) => p[1] * T - h), gr = g.createLinearGradient(0, Math.min(...ys), 0, Math.max(...ys));
  gr.addColorStop(0, R[0]); gr.addColorStop(1, R[1]);
  g.save(); smPath(g, b.p, 0, -h); g.fillStyle = gr; g.fill(); g.clip();
  let best = 0, ang = 0; b.p.forEach((p, i) => { const q = next(i), L = Math.hypot(q[0] - p[0], q[1] - p[1]); if (L > best) { best = L; ang = Math.atan2(q[1] - p[1], q[0] - p[0]); } });
  const mx = b.p.reduce((s, p) => s + p[0], 0) / n * T, my = b.p.reduce((s, p) => s + p[1], 0) / n * T - h, blue = b.roof === "blue";
  g.save(); g.translate(mx, my); g.rotate(ang); g.strokeStyle = blue ? "rgba(255,255,255,.3)" : "rgba(255,255,255,.13)"; g.lineWidth = 0.8;
  for (let i = -400; i < 400; i += blue ? 8 : 26) { g.beginPath(); g.moveTo(i, -400); g.lineTo(i, 400); g.stroke(); }
  if (blue) { g.strokeStyle = "rgba(30,60,90,.35)"; g.lineWidth = 1.4; g.beginPath(); g.moveTo(-400, 0); g.lineTo(400, 0); g.stroke(); }
  g.restore();
  g.strokeStyle = "rgba(20,50,45,.28)"; g.lineWidth = 9; smPath(g, b.p, 1, -h + 1.5); g.stroke(); // 난간 그림자
  g.restore();
  g.lineJoin = "round";
  g.strokeStyle = b.out ? "#e4e3db" : "#fbf1dc"; g.lineWidth = b.out ? 2 : 3.2; smPath(g, b.p, 0, -h); g.stroke();
  g.strokeStyle = "rgba(110,80,50,.35)"; g.lineWidth = 0.6; smPath(g, b.p, 0, -h + 1.8); g.stroke();
  const box = (x, y, w, d, t, top, side) => { g.fillStyle = "rgba(20,40,40,.22)"; g.fillRect(x + 2, y + 1, w + 2, d + 1); g.fillStyle = side; g.fillRect(x, y - t + d, w, t); g.fillStyle = top; g.fillRect(x, y - t, w, d); };
  for (const [x, y] of b.stairs || []) box(x * T - 9, y * T - h - 3, 18, 9, 8, "#f6ecd8", "#d8bd94"); // 옥탑 계단실
  for (const [x, y] of b.ac || []) box(x * T - 3, y * T - h - 2, 7, 5, 4, "#eef0ee", "#aab2b2"); // 실외기
  if (!winter) for (const [x, y, r] of b.bushes || []) { smDot(g, x * T, y * T - h, r, "#4f8f48"); smDot(g, x * T - 1.5, y * T - h - 2, r * 0.6, "#77b35a"); }
}
function smCanopy(g, p, h) { // 줄무늬 지붕 통로
  const n = 34, at = (a, c) => { const [x, y] = smAt(p, a, c); return [x, y - h]; };
  const poly = (q) => { g.beginPath(); q.forEach(([a, c], i) => { const [x, y] = at(a, c); if (i) g.lineTo(x, y); else g.moveTo(x, y); }); g.closePath(); };
  g.strokeStyle = "#8b979c"; g.lineWidth = 1.3;
  for (let i = 0; i <= n; i += 4) for (const c of [0.1, 0.9]) { const [x, y] = at(i / n, c); g.beginPath(); g.moveTo(x, y); g.lineTo(x, y + h); g.stroke(); }
  for (let i = 0; i < n; i++) { poly([[i / n, 0], [i / n, 1], [(i + 1) / n, 1], [(i + 1) / n, 0]]); g.fillStyle = i % 2 ? "#fdfdfb" : "#9fb2ba"; g.fill(); }
  g.strokeStyle = "#75868e"; g.lineWidth = 1; poly([[0, 0], [0, 1], [1, 1], [1, 0]]); g.stroke();
}

// 건물 뒤에 선 탐험가가 가려지게: 건물 그림을 세로 띠로 잘라 나무처럼 앞뒤 순서대로 그린다
function smStrips(p, h, open, paint) {
  const xs = p.map((q) => q[0] * T), ys = p.map((q) => q[1] * T), S = 8, k = SM.k;
  const x0 = Math.floor(Math.min(...xs) / S) * S - S, x1 = Math.max(...xs) + S;
  const y0 = Math.floor(Math.min(...ys) - h - 14), y1 = Math.ceil(Math.max(...ys) + 4);
  const c = document.createElement("canvas"); c.width = Math.ceil((x1 - x0) * k); c.height = Math.ceil((y1 - y0) * k);
  const g = c.getContext("2d"); g.scale(k, k); g.translate(-x0, -y0); paint(g);
  const cross = (x) => { // 세로선과 바닥 모양이 만나는 y들
    const o = [];
    p.forEach((a, i) => { const b = p[(i + 1) % p.length], ax = a[0] * T, bx = b[0] * T; if ((ax > x) !== (bx > x)) o.push(a[1] * T + (x - ax) / (bx - ax) * (b[1] - a[1]) * T); });
    return o.sort((m, n) => m - n);
  };
  for (let x = x0; x < x1; x += S) {
    const sp = []; // 이 띠에 걸린 바닥 구간들: [북쪽 끝, 남쪽 끝, 남쪽 끝 중 가장 북쪽]
    for (const xx of [x + 0.3, x + 2.5, x + 5.5, x + 7.7]) {
      const o = cross(xx);
      for (let i = 0; i + 1 < o.length; i += 2) {
        const hit = sp.find((q) => o[i] < q[1] + 6 && o[i + 1] > q[0] - 6);
        if (hit) { hit[0] = Math.min(hit[0], o[i]); hit[1] = Math.max(hit[1], o[i + 1]); hit[2] = Math.min(hit[2], o[i + 1]); } else sp.push([o[i], o[i + 1], o[i + 1]]);
      }
    }
    sp.sort((a, b) => a[0] - b[0]);
    sp.forEach(([n, s, near], i) => {
      const top = Math.floor(Math.max(y0, n - h - 13, i ? sp[i - 1][1] : y0)), bot = Math.ceil(Math.min(y1, s + 2));
      SM.parts.push({ c, x, top, w: S, hh: bot - top, sx: (x - x0) * k, sy: (top - y0) * k, sw: S * k, sh: (bot - top) * k, y: open ? s : Math.max(n + 1, near - 3), n, h });
    });
  }
}
function smGround(vw, vh) { // 보이는 부분만 잘라 그리기(휴대폰에서 빠르게)
  const kx = ground.width / (MW * T), ky = ground.height / (MH * T), x = Math.max(0, camX), y = Math.max(0, camY), w = Math.min(MW * T, camX + vw) - x, h = Math.min(MH * T, camY + vh) - y;
  ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = "low";
  ctx.drawImage(ground, x * kx, y * ky, w * kx, h * ky, x, y, w, h);
  ctx.imageSmoothingEnabled = false;
}
// 건물은 땅 그림에 이미 있으므로, 바로 뒤에 무언가(탐험가·생물·나무)가 있는 띠만 다시 그린다
function smPushParts(list, vw, vh) {
  const who = list.map((it) => it.p ? [it.p.x, it.p.y, 30, 70] : it.c ? [it.c.x, it.c.y, it.c.isTree ? 34 : 14, it.c.isTree ? 76 : 34] : it.buddy ? [buddy.x, buddy.y, 12, 24] : [player.x, player.y, 12, 30]);
  for (const s of SM.parts) {
    if (s.x < camX - 10 || s.x > camX + vw + 2 || s.top > camY + vh || s.top + s.hh < camY) continue;
    if (who.some(([x, y, w, h]) => y < s.y && y > s.top - 4 && y - h < s.top + s.hh && Math.abs(x - s.x - 4) < w + 4)) list.push({ y: s.y, s });
  }
}
function smStripDraw(p) {
  const hid = (o) => Math.abs(o.x - p.x - 4) < 18 && o.y < p.y && o.y > p.n - p.h - 4; // 뒤에 탐험가(또는 튜토리얼 생물)가 있으면 비쳐 보이게
  const see = hid(player) || !!(tut && tut.target && hid(tut.target));
  ctx.globalAlpha = see ? 0.35 : 1;
  ctx.drawImage(p.c, p.sx, p.sy, p.sw, p.sh, p.x, p.top, p.w, p.hh);
  ctx.globalAlpha = 1;
}

// 부드러운 나무(4배 크기로 그려 둠). o: { w,h 크기, crown 모양, leaf [짙은·중간·밝은], bark, bare, flower 색들, dens, full, fruit 색, n }
function smTint(c, d) { const [r, g, b] = toRGB(c), f = (v) => Math.max(0, Math.min(255, Math.round(d > 0 ? v + (255 - v) * d : v * (1 + d)))); return `rgb(${f(r)},${f(g)},${f(b)})`; }
function smTreeMake(seed, o) {
  const c = document.createElement("canvas"), K = 4, W = o.w, H = o.h, R = (i) => hash2(seed, i, 77), cx = W / 2;
  c.width = W * K; c.height = H * K; const g = c.getContext("2d"); g.scale(K, K); g.lineCap = "round";
  const tw = W * 0.055 + 0.8, ty = H * 0.55, by = H - 2, tr = g.createLinearGradient(cx - tw, 0, cx + tw, 0);
  tr.addColorStop(0, smTint(o.bark, 0.28)); tr.addColorStop(1, smTint(o.bark, -0.25)); g.fillStyle = tr;
  g.beginPath(); g.moveTo(cx - tw * 0.75, ty); g.quadraticCurveTo(cx - tw * 0.8, by - 5, cx - tw * 1.5, by); g.quadraticCurveTo(cx, by + 2, cx + tw * 1.5, by); g.quadraticCurveTo(cx + tw * 0.8, by - 5, cx + tw * 0.75, ty); g.fill();
  const S = { round: [0.4, 0.31], oval: [0.33, 0.35], wide: [0.45, 0.27], small: [0.34, 0.25], weep: [0.4, 0.3], cone: [0.3, 0.38], pine: [0.4, 0.28] }[o.crown] || [0.4, 0.31];
  const rx = W * S[0], ry = H * S[1], cy = Math.max(ry + 2, H * (o.crown === "small" ? 0.42 : 0.37)), [dk, md, lt] = o.leaf;
  if (o.bare) { // 잎 진 가지
    g.strokeStyle = o.bark;
    for (let i = 0; i < 13; i++) { const a = -Math.PI * (0.08 + 0.07 * i), y0 = ty + 3 - (i % 4) * 3, l = 0.75 + R(i) * 0.3; g.lineWidth = 1.7 - (i % 3) * 0.35; g.beginPath(); g.moveTo(cx, y0); g.quadraticCurveTo(cx + Math.cos(a) * rx * 0.45, y0 - 5, cx + Math.cos(a) * rx * l, cy + Math.sin(a) * ry * l + 4); g.stroke(); }
    return c;
  }
  if (o.crown === "cone") { // 층층이 뾰족한 나무
    for (let i = 0; i < 5; i++) {
      const y = H * 0.76 - i * H * 0.135, w = rx * (1 - i * 0.17);
      for (const [col, q] of [[dk, 0], [md, 1.5], [lt, 4]]) { g.fillStyle = col; g.beginPath(); g.moveTo(cx - q * 0.5, y - H * 0.24 + q * 0.4); g.quadraticCurveTo(cx + w * 0.45 - q, y - 5, cx + w - q * 2.6, y - q * 0.8); g.quadraticCurveTo(cx - q, y + 4 - q * 1.6, cx - w + q * 0.5, y - q * 0.8); g.quadraticCurveTo(cx - w * 0.5, y - 5, cx - q * 0.5, y - H * 0.24 + q * 0.4); g.fill(); }
    }
  } else if (o.crown === "weep") { // 늘어진 가지
    g.fillStyle = dk; g.beginPath(); g.ellipse(cx, cy, rx * 0.85, ry * 0.75, 0, 0, TAU); g.fill();
    for (let i = 0; i < 46; i++) { const u = (i + 0.5) / 46 * 2 - 1, x = cx + u * rx, y0 = cy - Math.sqrt(1 - u * u) * ry * 0.75, l = H * (0.3 + R(i) * 0.22); g.strokeStyle = [md, lt, dk, md][i % 4]; g.lineWidth = 1.5; g.beginPath(); g.moveTo(cx + u * rx * 0.75, y0 + 2); g.quadraticCurveTo(x, y0 + l * 0.35, x + u * 2, y0 + l); g.stroke(); }
  } else {
    // 잎 덩어리: 뒤(위)에서 앞(아래)으로, 덩어리마다 그늘·가운데·햇빛 세 겹
    const bl = [], m = o.crown === "pine" ? 7 : 11;
    for (let i = 0; i < m; i++) { const a = i / m * TAU + R(i) * 0.5, q = 0.6 + R(i + 10) * 0.08; bl.push([cx + Math.cos(a) * rx * q, cy + Math.sin(a) * ry * q, (o.crown === "pine" ? 0.4 : 0.43) * Math.min(rx, ry) * (0.95 + R(i + 20) * 0.3)]); }
    if (o.crown !== "pine") for (let i = 0; i < 4; i++) bl.push([cx + (R(i + 30) - 0.5) * rx * 0.7, cy + (R(i + 34) - 0.5) * ry * 0.7, 0.46 * Math.min(rx, ry)]);
    g.fillStyle = dk; g.beginPath(); g.ellipse(cx, cy + 1, rx * 0.7, ry * 0.7, 0, 0, TAU); g.fill();
    const fy = o.crown === "pine" ? 0.62 : 1;
    const el = (x, y, r, col) => { g.fillStyle = col; g.beginPath(); g.ellipse(x, y, r * (fy < 1 ? 1.35 : 1), r * fy, 0, 0, TAU); g.fill(); };
    for (const [x, y, r] of bl) el(x, y + 1.2, r, dk);
    bl.sort((p, q) => p[1] - q[1]);
    for (const [x, y, r] of bl) { el(x, y + 0.9, r * 0.97, smTint(md, -0.1)); el(x - 0.5, y - 0.4, r * 0.88, md); el(x - r * 0.22, y - r * 0.3 * fy, r * 0.5, lt); }
  }
  const spot = (i, s) => { const a = R(i + s) * TAU, q = Math.sqrt(R(i + s + 200)) * 0.88; return [cx + Math.cos(a) * rx * q, cy + Math.sin(a) * ry * q]; };
  if (o.flower) for (let i = 0, n = o.full ? 130 : Math.round(110 * (o.dens || 0.4)); i < n; i++) { const [x, y] = spot(i, 300); smDot(g, x, y, o.full ? 1.5 : 1.2, o.flower[i % o.flower.length]); }
  if (o.fruit) for (let i = 0; i < (o.n || 8); i++) { const [x, y] = spot(i, 700); smDot(g, x, y, 1.5, o.fruit); smDot(g, x - 0.4, y - 0.5, 0.45, "rgba(255,255,255,.7)"); }
  return c;
}
const SM_LEAF = { 봄: ["#4c8a3c", "#73b04f", "#9ccc68"], 여름: ["#2f6d35", "#4b9144", "#78b656"], 가을: ["#a8501f", "#d67c2c", "#f0ab4c"], 겨울: ["#4b7a4a", "#6a9a5c", "#e8f0ee"] };
function smTree(seed, kind, se) { // 이름 없는 배경 나무
  const cherry = kind === "cherry", pine = kind === "pine";
  const leaf = pine ? ["#24543a", "#33704a", "#4f9062"] : cherry && se === "봄" ? ["#d98aa6", "#f2b5ca", "#fde0ea"] : se === "가을" && seed % 2 ? ["#a98320", "#d9b233", "#f4da6a"] : SM_LEAF[se];
  return smTreeMake(seed, { w: 52, h: 62, crown: pine ? "cone" : seed % 3 ? "round" : "oval", leaf, bark: "#6f523b", bare: se === "겨울" && !pine });
}
const SM_TREES = ["round", "cherry", "round", "pine", "round", "cherry"], SM_SP = {};
function smTreeImg(p) { return SM.trees[p.pine ? 3 : [0, 1, 2, 4, 5][p.vi % 5]]; }
function smSpTree(sp, month = save.month) { // 관찰 나무: 종마다 모양·잎·꽃·열매 색은 원래 그림(TREE_STYLE)과 같게
  const key = sp.name + month; if (SM_SP[key]) return SM_SP[key];
  const st = TREE_STYLE[sp.name]; if (!st) return null;
  const se = seasonOf(month), base = st.leaf[se === "봄" ? 0 : se === "가을" ? 2 : 1], on = (q) => q && q.m.includes(month), full = on(st.flower) && st.flower.full;
  const leaf = full ? [smTint(st.flower.col[2] || st.flower.col[0], -0.1), st.flower.col[0], smTint(st.flower.col[0], 0.5)] : [smTint(base, -0.32), smTint(base, -0.06), smTint(base, 0.28)];
  return (SM_SP[key] = smTreeMake(sp.id, { w: 60, h: 72, crown: st.crown, leaf, bark: st.bark, bare: !st.evergreen && (month === 12 || month <= 3) && !full, flower: on(st.flower) ? st.flower.col : null, dens: st.flower && st.flower.dens, full, fruit: on(st.fruit) ? st.fruit.col : null, n: st.fruit && st.fruit.n }));
}

function drawSmooth(season) {
  const V = MAP.vec, SG = SEASON_GROUND[season], winter = season === "겨울", WW = MW * T, HH = MH * T;
  SM.k = Math.min(4, Math.sqrt(12e6 / (WW * HH))); // 휴대폰 메모리 걱정에 1200만 점까지만
  SM.parts = []; SM.trees = SM_TREES.map((kd, i) => smTree(i * 7 + 3, kd, season)); smMask();
  ground.width = Math.round(WW * SM.k); ground.height = Math.round(HH * SM.k);
  const g = ground.getContext("2d");
  g.setTransform(ground.width / WW, 0, 0, ground.height / HH, 0, 0); g.lineJoin = g.lineCap = "round";
  const fillP = (p, c) => { smPath(g, p); g.fillStyle = c; g.fill(); };
  const roundP = (p, c, r) => { smPath(g, p); g.fillStyle = g.strokeStyle = c; g.lineWidth = r; g.fill(); g.stroke(); }; // 모서리 둥근 면
  const line = (p, w, c) => { smCurve(g, p); g.strokeStyle = c; g.lineWidth = w * T; g.stroke(); };
  const dash = (d, p, w, c) => { g.save(); g.lineCap = "butt"; g.setLineDash(d); line(p, w, c); g.restore(); };
  const blot = (n, cols, r0, s) => {
    for (let i = 0; i < n; i++) {
      const x = hash2(i, s, 1) * WW, y = hash2(i, s, 2) * HH, r = r0 * (0.6 + hash2(i, s, 3)), gr = g.createRadialGradient(x, y, 0, x, y, r), c = cols[i % cols.length];
      gr.addColorStop(0, c); gr.addColorStop(1, c + "00"); g.fillStyle = gr; g.fillRect(x - r, y - r, r * 2, r * 2);
    }
  };

  // 1) 학교 밖 동네
  g.fillStyle = winter ? "#dfe5e3" : "#b5bd97"; g.fillRect(0, 0, WW, HH);
  const AC = { residential: "#c3c6b6", railway: "#b3ab98", school: "#c5c9ac", park: "#93b173", parking: "#a3a8a8", tennis: "#4f7fa8", badminton: "#5f9a7a", pitch: "#6ea659" };
  for (const a of V.out.area) fillP(a.p, AC[a.k] || "#b9bda8");
  for (const r of V.out.rail) { line(r, 0.75, "#8f8778"); dash([1.5, 4], r, 0.5, "#6a5f50"); for (const o of [-1.8, 1.8]) { g.save(); g.translate(o, o * 0.6); line(r, 0.05, "#e1e4e4"); g.restore(); } }
  for (const w of V.out.road) line(w.p, w.w + 0.25, "#dcdccf");
  for (const w of V.out.road) line(w.p, w.w, w.k === "footway" ? "#d4cdbd" : w.k === "primary" ? "#70777c" : "#979da0");
  for (const w of V.out.road) if (w.k === "primary") dash([9, 9], w.p, 0.07, "#f4f4ee");
  for (const c of V.out.cross) dash([3, 3], c, 1.1, "#f5f5f0");
  for (const b of V.out.bld) {
    const apt = b.k === "apartments", sch = b.k === "school";
    g.fillStyle = "rgba(30,45,40,.2)"; smPath(g, b.p, 10, 5); g.fill();
    smBuilding(g, { p: b.p, h: apt ? 44 : sch ? 34 : 18, fl: apt ? 5 : sch ? 3 : 1, out: true }, winter);
  }
  g.fillStyle = winter ? "rgba(225,235,238,.3)" : "rgba(214,222,196,.28)"; g.fillRect(0, 0, WW, HH); // 바깥은 옅게(학교가 돋보이게)

  // 2) 학교 안: 잔디
  g.save(); smPath(g, V.bound); g.clip();
  g.fillStyle = SG.g[0]; g.fillRect(0, 0, WW, HH);
  g.globalAlpha = 0.5; blot(70, [SG.g[2], SG.g[1], SG.g[3]], 46, 5); g.globalAlpha = 1;
  g.lineWidth = 0.8;
  for (let i = 0; i < 2600; i++) { const x = hash2(i, 1, 7) * WW, y = hash2(i, 2, 7) * HH; g.strokeStyle = SG.g[i % 2 ? 1 : 3]; g.beginPath(); g.moveTo(x - 1.4, y - 2.2); g.lineTo(x, y); g.lineTo(x + 1.5, y - 2.6); g.stroke(); }
  if (SG.flowers) for (let i = 0; i < 1400 * SG.flowers; i++) {
    const x = hash2(i, 3, 9) * WW, y = hash2(i, 4, 9) * HH;
    for (let q = 0; q < 4; q++) smDot(g, x + Math.cos(q * 1.57) * 1.1, y + Math.sin(q * 1.57) * 1.1, 0.9, SG.fcol[i % SG.fcol.length]);
    smDot(g, x, y, 0.7, "#f3c53c");
  }
  if (SG.leaves) for (let i = 0; i < 700; i++) { g.fillStyle = ["#d8782a", "#c84a2a", "#e8c04a"][i % 3]; g.beginPath(); g.ellipse(hash2(i, 5, 9) * WW, hash2(i, 6, 9) * HH, 1.7, 0.9, i, 0, TAU); g.fill(); }

  // 보도블록 마당
  for (const p of V.plaza) roundP(p, "#aea591", 13);
  for (const p of V.plaza) roundP(p, winter ? "#dcdad2" : "#d3cabb", 10);
  g.save(); g.beginPath();
  for (const p of V.plaza) { p.forEach(([x, y], i) => i ? g.lineTo(x * T, y * T) : g.moveTo(x * T, y * T)); g.closePath(); }
  g.clip(); g.translate(26 * T, 30 * T); g.rotate(-0.82); g.strokeStyle = "rgba(120,105,80,.2)"; g.lineWidth = 0.6; g.beginPath();
  for (let i = -420, r = 0; i < 420; i += 8, r++) { g.moveTo(-420, i); g.lineTo(420, i); for (let j = -420 + (r % 2) * 8; j < 420; j += 16) { g.moveTo(j, i); g.lineTo(j, i + 8); } }
  g.stroke(); g.restore();
  for (const p of V.garden) { line(p, 1.15, "#b99f6f"); line(p, 1, winter ? "#ece6d8" : "#dfc996"); } // 안마당 산책길
  for (const d of V.drives) line(d.pts, d.w + 0.22, "#e6e2d6");
  for (const d of V.drives) line(d.pts, d.w, "#8d9496");
  dash([7, 8], V.drives[0].pts, 0.07, "#eef0ea");

  // 운동장(흙) + 흰 선
  const F = V.field, ring = (a, c, ra, rc, e = 1) => { const f = (v) => Math.sign(v) * Math.pow(Math.abs(v), e), q = []; for (let i = 0; i < 80; i++) q.push([a + ra * f(Math.cos(i / 80 * TAU)), c + rc * f(Math.sin(i / 80 * TAU))]); return q; };
  roundP(F, "#b5915b", 13); roundP(F, winter ? "#e6d6b8" : "#e3c48b", 10);
  g.save(); smPath(g, F); g.clip(); g.globalAlpha = 0.45; blot(90, ["#efd5a2", "#d5b077", "#ead0a0"], 30, 12); g.globalAlpha = 1;
  for (let i = 0; i < 2600; i++) { g.fillStyle = i % 3 ? "rgba(150,110,60,.28)" : "rgba(255,245,215,.5)"; g.fillRect(hash2(i, 7, 9) * WW, hash2(i, 8, 9) * HH, 0.9, 0.9); }
  g.restore();
  g.strokeStyle = "rgba(255,255,255,.92)"; g.lineWidth = 1.7;
  for (const m of [0.06, 0.14]) smLines(g, F, ring(0.5, 0.5, 0.5 - m, 0.5 - m, 0.62), true);
  smLines(g, F, [[0.5, 0.14], [0.5, 0.86]]); smLines(g, F, ring(0.5, 0.5, 0.11, 0.13), true);
  for (const s of [0, 1]) { const A = (v) => s ? 1 - v : v; smLines(g, F, [[A(0.15), 0.32], [A(0.28), 0.32], [A(0.28), 0.68], [A(0.15), 0.68]]); }
  // 작은 코트 둘
  for (const [p, c1, c2, full] of [[V.court, "#5f9a80", "#3f7a62", true], [V.hoop, "#c67d62", "#9a5a44", false]]) {
    roundP(p, c2, 5); fillP(p, c1); g.strokeStyle = "rgba(255,255,255,.9)"; g.lineWidth = 1.2;
    smLines(g, p, [[0.07, 0.07], [0.07, 0.93], [0.93, 0.93], [0.93, 0.07]], true);
    if (full) { smLines(g, p, [[0.5, 0.07], [0.5, 0.93]]); smLines(g, p, ring(0.5, 0.5, 0.12, 0.15), true); }
    for (const e of full ? [0, 1] : [0]) { const A = (v) => e ? 1 - v : v; smLines(g, p, [[A(0.07), 0.32], [A(0.25), 0.32], [A(0.25), 0.68], [A(0.07), 0.68]]); }
  }
  // 화단
  const fl = []; for (let y = 0; y < MH; y++) for (let x = 0; x < MW; x++) if (ROWS[y][x] === "l") fl.push([x + 0.5, y + 0.5]);
  for (const [c, w] of [["#a9785a", 15], ["#6b4c36", 12.5], [winter ? "#cfd6cf" : "#4f8a3e", 11]]) {
    g.strokeStyle = c; g.lineWidth = w; g.beginPath();
    for (const a of fl) { g.moveTo(a[0] * T, a[1] * T); g.lineTo(a[0] * T + 0.01, a[1] * T); for (const b of fl) if (b[0] > a[0] && Math.hypot(a[0] - b[0], a[1] - b[1]) < 1.5) { g.moveTo(a[0] * T, a[1] * T); g.lineTo(b[0] * T, b[1] * T); } }
    g.stroke();
  }
  if (!winter) fl.forEach(([x, y], n) => { for (let i = 0; i < 15; i++) { const a = hash2(n, i, 3) * TAU, r = hash2(n, i, 4) * 5.2, X = x * T + Math.cos(a) * r, Y = y * T + Math.sin(a) * r; smDot(g, X, Y, 1.3, ["#f2607e", "#ffd95a", "#ffffff", "#c98be0"][i % 4]); smDot(g, X, Y, 0.4, "rgba(120,60,20,.5)"); } });

  // 그림자(건물·통로)
  const shd = document.createElement("canvas"); shd.width = WW; shd.height = HH;
  const sg = shd.getContext("2d"); sg.fillStyle = "#14302a";
  for (const b of V.blds) for (let i = 0; i <= b.h * 0.6; i += 2) { smPath(sg, b.p, i, i * 0.35); sg.fill(); }
  smPath(sg, V.canopy, 5, 2); sg.fill();
  g.globalAlpha = 0.2; g.drawImage(shd, 0, 0); g.globalAlpha = 1;
  g.restore(); // 학교 안 끝
  for (const p of props) if (p.kind === "tree" || p.kind === "deco") {
    const gr = g.createRadialGradient(0, 0, 2, 0, 0, 17); gr.addColorStop(0, "rgba(20,45,30,.4)"); gr.addColorStop(1, "rgba(20,45,30,0)");
    g.save(); g.translate(p.x + 5, p.y); g.scale(1, 0.42); g.fillStyle = gr; g.fillRect(-18, -18, 36, 36); g.restore();
  }

  // 울타리(교문 자리는 비움)와 교문 기둥
  const B = V.bound, gx = V.gate[0] * T, gy = V.gate[1] * T, posts = [], open = (p) => Math.hypot(p[0] - gx, p[1] - gy) < 24; let acc = 0;
  B.forEach((a, i) => { const b = B[(i + 1) % B.length], L = Math.hypot(b[0] - a[0], b[1] - a[1]) * T; for (; acc < L; acc += 9) posts.push([(a[0] + (b[0] - a[0]) * acc / L) * T, (a[1] + (b[1] - a[1]) * acc / L) * T]); acc -= L; });
  posts.forEach((p, i) => {
    const q = posts[(i + 1) % posts.length]; if (open(p) || open(q)) return;
    g.strokeStyle = "#e9efe9"; g.lineWidth = 1; for (const h of [3, 8]) { g.beginPath(); g.moveTo(p[0], p[1] - h); g.lineTo(q[0], q[1] - h); g.stroke(); }
    g.strokeStyle = "#5f7d70"; g.lineWidth = 1.6; g.beginPath(); g.moveTo(p[0], p[1]); g.lineTo(p[0], p[1] - 10); g.stroke();
  });
  const gi = B.findIndex((p) => Math.hypot(p[0] - V.gate[0], p[1] - V.gate[1]) < 0.3);
  if (gi >= 0) for (const q of [B[(gi + B.length - 1) % B.length], B[(gi + 1) % B.length]]) {
    const d = Math.hypot(q[0] - V.gate[0], q[1] - V.gate[1]), x = gx + (q[0] - V.gate[0]) / d * 22, y = gy + (q[1] - V.gate[1]) / d * 22;
    g.fillStyle = "rgba(20,40,30,.25)"; g.fillRect(x - 3, y - 2, 14, 5);
    g.fillStyle = "#c98f66"; g.fillRect(x - 5, y - 24, 10, 25); g.fillStyle = "#a36d49"; g.fillRect(x + 2, y - 24, 3, 25); g.fillStyle = "#f4e7cf"; g.fillRect(x - 6.5, y - 27, 13, 4);
  }

  // 골대·주차한 차
  for (const s of [0, 1]) {
    const A = s ? 0.85 : 0.15, Bk = s ? 0.9 : 0.1, [x1, y1] = smAt(F, A, 0.41), [x2, y2] = smAt(F, A, 0.59), [bx, by] = smAt(F, Bk, 0.41), ox = bx - x1, oy = by - y1;
    g.fillStyle = "rgba(255,255,255,.35)"; g.beginPath(); g.moveTo(x1, y1 - 13); g.lineTo(x2, y2 - 13); g.lineTo(x2 + ox, y2 + oy); g.lineTo(x1 + ox, y1 + oy); g.fill();
    g.strokeStyle = "rgba(120,130,140,.5)"; g.lineWidth = 0.5;
    for (let i = 0; i <= 8; i++) { const x = x1 + (x2 - x1) * i / 8, y = y1 + (y2 - y1) * i / 8; g.beginPath(); g.moveTo(x, y - 13); g.lineTo(x + ox, y + oy); g.stroke(); }
    g.strokeStyle = "#fff"; g.lineWidth = 2; g.beginPath(); g.moveTo(x1, y1); g.lineTo(x1, y1 - 13); g.lineTo(x2, y2 - 13); g.lineTo(x2, y2); g.stroke();
  }
  for (const [x, y, a, c] of V.cars) {
    const rr = (X, Y, w, h, r, col) => { g.fillStyle = col; g.beginPath(); g.moveTo(X + r, Y); g.arcTo(X + w, Y, X + w, Y + h, r); g.arcTo(X + w, Y + h, X, Y + h, r); g.arcTo(X, Y + h, X, Y, r); g.arcTo(X, Y, X + w, Y, r); g.fill(); };
    g.save(); g.translate(x * T, y * T); g.rotate(a);
    rr(-11, -4, 25, 12, 4, "rgba(20,30,30,.3)"); rr(-13, -6, 25, 12, 4, c); rr(-7, -4.8, 14, 9.6, 2.5, "#2f4450"); rr(-4, -4.6, 8, 9.2, 2, c);
    g.restore();
  }
  // 건물: 땅에도 그려 두고, 앞뒤 순서용 띠도 만듦
  for (const b of V.blds) { smBuilding(g, b, winter); smStrips(b.p, b.h, false, (q) => smBuilding(q, b, winter)); }
  smCanopy(g, V.canopy, 13); smStrips(V.canopy, 13, true, (q) => smCanopy(q, V.canopy, 13));
}
