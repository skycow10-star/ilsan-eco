// ───────────────────────── 부드러운 지도(모든 장소, MAP.vec) ─────────────────────────
// tools/build.py가 game.html의 /*__SMOOTH__*/ 자리에 넣는다. 자료: tools/make_smooth.py(장소 16곳), tools/make_smooth_school.py(성사고)
// 칸 대신 실제 지도의 선·다각형으로 땅·건물을 그리고, 걷기 판정도 그 모양으로 한다. 칸(ROWS)은 생물 자리 고르기에만 쓴다.
// 땅은 256픽셀 조각(chunk)으로 나눠 화면에 보이는 것만 그린다(큰 지도도 휴대폰 메모리를 넘지 않게).
const SM = { k: 4, parts: [], mask: null, mw: 0, trees: [], chunks: new Map(), P: null, season: null, over: null, keep: 30, ring: null };
const SMQ = 4; // 걷기 판정 그림 한 점 = 4픽셀
const SM_C = 256; // 조각 크기. 기억해 둘 조각 수(SM.keep)는 화면 크기로 smGround가 정함
function smFree(c) { if (c) c.width = c.height = 0; } // 안 쓰는 그림의 메모리를 바로 놓아줌(아이폰은 저절로 늦게 비움)
const SM_FONT = '"Pretendard","Apple SD Gothic Neo","Noto Sans KR",sans-serif';
const TAU = Math.PI * 2;
function smPts(a) { // [x0,y0,dx,dy,…](1/32칸) → [[x,y],…]
  if (!a.length || typeof a[0] !== "number") return a;
  const o = []; let x = 0, y = 0; for (let i = 0; i < a.length; i += 2) { x += a[i]; y += a[i + 1]; o.push([x / 32, y / 32]); } return o;
}
function smUnpack(V) { // 압축된 좌표를 처음 쓸 때 한 번 풀어 둠
  if (V.ready) return V; V.ready = 1;
  for (const k of ["inside", "water", "deep", "marsh", "forest", "flower", "path", "plaz", "walk", "fence", "lot"]) V[k] = (V[k] || []).map(smPts);
  for (const k of ["stroke", "deck", "pitch"]) for (const s of (V[k] = V[k] || [])) s.p = smPts(s.p);
  for (const k of ["area", "road", "water", "bld"]) for (const s of (V.out[k] = V.out[k] || [])) s.p = smPts(s.p);
  for (const k of ["cross", "rail"]) V.out[k] = V.out[k].map(smPts);
  if (V.park) { let n = 0; V.deco = V.deco.map((d) => { n += d; const x = n % MW, y = (n - x) / MW; return [x + 0.5 + (hash2(x, y, 61) - 0.5) * 0.7, y + 0.8 + (hash2(x, y, 62) - 0.5) * 0.5]; }); }
  return V;
}
function smBox(p, m = 0) { let a = 1e9, b = 1e9, c = -1e9, d = -1e9; for (const [x, y] of p) { if (x < a) a = x; if (y < b) b = y; if (x > c) c = x; if (y > d) d = y; } return [a * T - m, b * T - m, c * T + m, d * T + m]; }
const smHit = (a, b) => a[0] < b[2] && a[2] > b[0] && a[1] < b[3] && a[3] > b[1];
function smP2(rings, close = true) { const q = new Path2D(); for (const r of rings) { r.forEach(([x, y], i) => i ? q.lineTo(x * T, y * T) : q.moveTo(x * T, y * T)); if (close) q.closePath(); } return q; }
function smR2(rings) { // 닫힌 고리를 둥근 곡선으로(물가·숲·길 경계)
  const q = new Path2D();
  for (const r of rings) { const n = r.length, m = (i) => { const a = r[i % n], b = r[(i + 1) % n]; return [(a[0] + b[0]) / 2 * T, (a[1] + b[1]) / 2 * T]; }; q.moveTo(...m(n - 1)); for (let i = 0; i < n; i++) q.quadraticCurveTo(r[i][0] * T, r[i][1] * T, ...m(i)); q.closePath(); }
  return q;
}
function smC2(pts) { // 꺾인 선을 둥글게
  const q = new Path2D(); q.moveTo(pts[0][0] * T, pts[0][1] * T);
  if (pts.length === 2) q.lineTo(pts[1][0] * T, pts[1][1] * T);
  for (let i = 1; i < pts.length - 1; i++) {
    const a = pts[i], b = pts[i + 1], e = i === pts.length - 2 ? b : [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2];
    q.quadraticCurveTo(a[0] * T, a[1] * T, e[0] * T, e[1] * T);
  }
  return q;
}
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

// 걷기 판정: 걸을 수 있는 모양 안이고 건물·차·나무가 아닌 곳
function smMask() {
  const V = MAP.vec, c = document.createElement("canvas"), q = T / SMQ;
  c.width = MW * q; c.height = MH * q;
  const g = c.getContext("2d", { willReadFrequently: true });
  g.scale(1 / SMQ, 1 / SMQ); g.lineJoin = g.lineCap = "round";
  g.fillStyle = g.strokeStyle = "#fff";
  if (V.park) {
    g.fill(smP2(V.walk), "evenodd");
    // 걸을 수 있는 이웃 칸끼리는 반드시 이어지게(좁은 길·다리)
    g.lineWidth = 13.5; g.beginPath();
    for (let y = 0; y < MH; y++) for (let x = 0; x < MW; x++) if (WALK.has(ROWS[y][x])) {
      const X = (x + 0.5) * T, Y = (y + 0.5) * T; g.moveTo(X, Y); g.lineTo(X + 0.01, Y);
      if (WALK.has(tileAt(x + 1, y))) { g.moveTo(X, Y); g.lineTo(X + T, Y); }
      if (WALK.has(tileAt(x, y + 1))) { g.moveTo(X, Y); g.lineTo(X, Y + T); }
    }
    g.stroke();
    g.fillStyle = g.strokeStyle = "#000";
  } else {
    smPath(g, V.bound); g.fill();
    g.fillStyle = g.strokeStyle = "#000";
    g.lineWidth = 12; smPath(g, V.bound); g.stroke();
  }
  g.lineWidth = 3; for (const b of V.blds) { smPath(g, b.p); g.fill(); if (!V.park) g.stroke(); }
  for (const [x, y, a] of V.cars || []) { g.save(); g.translate(x * T, y * T); g.rotate(a); g.fillRect(-13, -7, 26, 14); g.restore(); }
  for (const p of props) if (p.kind === "tree") { g.beginPath(); g.arc(p.x, p.y, V.park ? 3.5 : 5, 0, TAU); g.fill(); }
  const d = g.getImageData(0, 0, c.width, c.height).data;
  SM.mw = c.width; SM.mask = new Uint8Array(c.width * c.height);
  for (let i = 0; i < SM.mask.length; i++) SM.mask[i] = d[i * 4] > 127 ? 1 : 0;
  smFree(c);
}
function smWalk(x, y) {
  const a = Math.floor(x / SMQ), b = Math.floor(y / SMQ);
  return a >= 0 && b >= 0 && a < SM.mw && SM.mask[b * SM.mw + a] === 1;
}

// 건물에 가려 안 보이는 칸: 생물이 나타나지 않게(지붕 위에 있는 것처럼 보임)
function smHidden(x, y) {
  const inP = (px, py, p) => { let r = false; p.forEach((a, i) => { const b = p[(i + 1) % p.length]; if ((a[1] > py) !== (b[1] > py) && px < (b[0] - a[0]) * (py - a[1]) / (b[1] - a[1]) + a[0]) r = !r; }); return r; };
  return MAP.vec.blds.some((b) => { const q = b.box || (b.box = smBox(b.p)); if (x * T > q[2] || x * T + T < q[0] || y * T > q[3] || (y + 2) * T + b.h < q[1]) return false; for (let k = 0; k <= b.h / T + 0.4; k += 0.4) if (inP(x + 0.5, y + 0.5 + k, b.p)) return true; return false; });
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
  if (b.roof === "tile") { // 작은 건물(안내소·화장실·정자): 네 면이 모이는 기와 지붕
    const cx = b.p.reduce((s, p) => s + p[0], 0) / n * T, cy = b.p.reduce((s, p) => s + p[1], 0) / n * T, ex = (p) => [cx + (p[0] * T - cx) * 1.14, cy + (p[1] * T - cy) * 1.14 - h], top = cy - h - 9;
    const fs = b.p.map((p, i) => [p, next(i)]).sort((a, c) => a[0][1] + a[1][1] - c[0][1] - c[1][1]);
    for (const [p, q] of fs) {
      const A = ex(p), B = ex(q), lit = (A[1] + B[1]) / 2 + h - cy, side = (A[0] + B[0]) / 2 - cx, v = winter ? ["#f4f7f8", "#e3eaee", "#cfd9df"] : ["#d07a56", "#b8603f", "#94482f"];
      g.beginPath(); g.moveTo(...A); g.lineTo(...B); g.lineTo(cx, top); g.closePath();
      g.fillStyle = lit < -2 ? v[2] : side > Math.abs(lit) ? v[1] : v[0]; g.fill(); g.save(); g.clip();
      g.strokeStyle = "rgba(90,35,20,.22)"; g.lineWidth = 0.7;
      for (let k = 1; k < 7; k++) { const u = k / 7; g.beginPath(); g.moveTo(A[0] + (cx - A[0]) * u, A[1] + (top - A[1]) * u); g.lineTo(B[0] + (cx - B[0]) * u, B[1] + (top - B[1]) * u); g.stroke(); }
      g.restore(); g.strokeStyle = "rgba(80,30,18,.45)"; g.lineWidth = 0.8; g.beginPath(); g.moveTo(...A); g.lineTo(...B); g.lineTo(cx, top); g.closePath(); g.stroke();
    }
    return;
  }
  // 지붕
  const R = winter ? ["#eef3f5", "#dfe8ec"] : { green: ["#5fae93", "#4b987e"], garden: ["#b9b09a", "#a79e88"], blue: ["#6f9cc0", "#5783aa"], grey: ["#b3b9bd", "#9ba3a8"] }[b.roof] || ["#bdbcb4", "#aeada5"];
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
  const xs = p.map((q) => q[0] * T), ys = p.map((q) => q[1] * T), S = 8, k = Math.min(SM.k, 1800 / (Math.max(...xs) - Math.min(...xs)));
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
function smNew(cx, cy) { // 빈 조각 준비(화면과 그 둘레 밖에서 가장 오래 안 쓴 것을 다시 씀)
  let c = null;
  while (SM.chunks.size >= SM.keep) {
    const ks = [...SM.chunks.keys()], r = SM.ring, k = ks.find((q) => { const [x, y] = q.split(",").map(Number); return r && (x < r[0] || y < r[1] || x > r[2] || y > r[3]); }) || ks[0];
    smFree(c); c = SM.chunks.get(k); SM.chunks.delete(k);
  }
  if (!c) c = document.createElement("canvas");
  const n = Math.round(SM_C * SM.k); if (c.width !== n) c.width = c.height = n;
  const g = c.getContext("2d"); g.setTransform(1, 0, 0, 1, 0, 0); g.globalAlpha = 1; g.clearRect(0, 0, n, n);
  g.setTransform(SM.k, 0, 0, SM.k, -cx * SM_C * SM.k, -cy * SM_C * SM.k); return { c, g, cx, cy, i: 0 };
}
function smChunk(cx, cy) { // 땅 조각 하나를 한 번에 그리기(있으면 그대로)
  const id = cx + "," + cy, old = SM.chunks.get(id); if (old) { SM.chunks.delete(id); SM.chunks.set(id, old); return old; }
  const o = smNew(cx, cy); smPaint(o.g, [cx * SM_C, cy * SM_C, (cx + 1) * SM_C, (cy + 1) * SM_C], true);
  if (SM.job && SM.job.cx === cx && SM.job.cy === cy) { smFree(SM.job.c); SM.job = null; }
  SM.chunks.set(id, o.c); return o.c;
}
function smStep() { // 준비 중인 조각을 16분의 1씩 그리기(휴대폰에서 걸을 때 끊기지 않게)
  const o = SM.job, s = SM_C / 4, x = o.cx * SM_C + (o.i % 4) * s, y = o.cy * SM_C + Math.floor(o.i / 4) * s;
  o.g.save(); o.g.beginPath(); o.g.rect(x, y, s, s); o.g.clip(); smPaint(o.g, [x, y, x + s, y + s], true); o.g.restore();
  if (++o.i === 16) { SM.chunks.set(o.cx + "," + o.cy, o.c); SM.job = null; }
}
function smGround(vw, vh) { // 보이는 조각만 그리기. 아직 준비 안 된 조각은 작은 지도 그림을 늘려 잠깐 보여 줌
  const X1 = Math.ceil(MW * T / SM_C) - 1, Y1 = Math.ceil(MH * T / SM_C) - 1, cl = (v, m) => Math.max(0, Math.min(m, v));
  const a = cl(Math.floor(camX / SM_C), X1), b = cl(Math.floor(camY / SM_C), Y1), c = cl(Math.floor((camX + vw) / SM_C), X1), d = cl(Math.floor((camY + vh) / SM_C), Y1);
  // 한 번에 보일 수 있는 조각(nx × ny)에 둘레 한 줄을 더한 만큼만 둠. 이보다 적으면 걸을 때 다시 그리느라 끊김. 컴퓨터는 예전처럼 넉넉히
  const nx = Math.ceil(vw / SM_C) + 1, ny = Math.ceil(vh / SM_C) + 1, near = (nx + 2) * (ny + 2);
  SM.keep = Math.min(innerWidth, innerHeight) < 600 ? Math.max(nx * ny, Math.min(30, near)) : Math.max(30, nx * ny); SM.ring = [a - 1, b - 1, c + 1, d + 1];
  ctx.save(); ctx.beginPath(); ctx.rect(0, 0, MW * T, MH * T); ctx.clip();
  ctx.imageSmoothingEnabled = true; ctx.imageSmoothingQuality = "low";
  const jump = !SM.last || Math.hypot(player.x - SM.last[0], player.y - SM.last[1]) > 60; SM.last = [player.x, player.y]; // 장소를 옮긴 직후에는 한꺼번에
  const want = [], px = player.fx, py = player.fy;
  for (let y = b; y <= d; y++) for (let x = a; x <= c; x++) {
    const q = jump || SM.chunks.has(x + "," + y) ? smChunk(x, y) : null;
    if (q) ctx.drawImage(q, 0, 0, q.width, q.height, x * SM_C, y * SM_C, SM_C, SM_C);
    else { want.push([9, x, y]); ctx.drawImage(miniBase, x * SM_C / T * miniSc, y * SM_C / T * miniSc, SM_C / T * miniSc, SM_C / T * miniSc, x * SM_C, y * SM_C, SM_C, SM_C); }
  }
  const urgent = want.length;
  if (!SM.job || (urgent && !want.some((w) => w[1] === SM.job.cx && w[2] === SM.job.cy))) { // 다음에 준비할 조각: 보이는데 없는 것 먼저, 다음은 걸어가는 쪽
    if (!urgent && (c - a + 3) * (d - b + 3) <= SM.keep) for (let y = Math.max(0, b - 1); y <= Math.min(Y1, d + 1); y++) for (let x = Math.max(0, a - 1); x <= Math.min(X1, c + 1); x++) if (!SM.chunks.has(x + "," + y)) want.push([(x < a ? -1 : x > c ? 1 : 0) * px + (y < b ? -1 : y > d ? 1 : 0) * py, x, y]);
    if (want.length) { want.sort((m, n) => n[0] - m[0]); if (SM.job) smFree(SM.job.c); SM.job = smNew(want[0][1], want[0][2]); }
  }
  if (SM.job) { smStep(); if (urgent && SM.job) smStep(); }
  ctx.restore(); ctx.imageSmoothingEnabled = false;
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
  const c = document.createElement("canvas"), K = 4, W = o.w, H = o.h, tips = [], R = (i) => hash2(seed, i, 77), cx = W / 2;
  c.width = W * K; c.height = H * K; const g = c.getContext("2d"); g.scale(K, K); g.lineCap = "round";
  const tw = W * 0.055 + 0.8, ty = H * 0.55, by = H - 2, tr = g.createLinearGradient(cx - tw, 0, cx + tw, 0);
  tr.addColorStop(0, smTint(o.bark, 0.28)); tr.addColorStop(1, smTint(o.bark, -0.25)); g.fillStyle = tr;
  g.beginPath(); g.moveTo(cx - tw * 0.75, ty); g.quadraticCurveTo(cx - tw * 0.8, by - 5, cx - tw * 1.5, by); g.quadraticCurveTo(cx, by + 2, cx + tw * 1.5, by); g.quadraticCurveTo(cx + tw * 0.8, by - 5, cx + tw * 0.75, ty); g.fill();
  const S = { round: [0.4, 0.31], oval: [0.33, 0.35], wide: [0.45, 0.27], small: [0.34, 0.25], weep: [0.4, 0.3], cone: [0.3, 0.38], pine: [0.4, 0.28] }[o.crown] || [0.4, 0.31];
  const rx = W * S[0], ry = H * S[1], cy = Math.max(ry + 2, H * (o.crown === "small" ? 0.42 : 0.37)), [dk, md, lt] = o.leaf;
  if (o.bare) { // 잎 진 가지
    g.strokeStyle = o.bark;
    for (let i = 0; i < 13; i++) { const a = -Math.PI * (0.08 + 0.07 * i), y0 = ty + 3 - (i % 4) * 3, l = 0.75 + R(i) * 0.3; const ex = cx + Math.cos(a) * rx * l, ey = cy + Math.sin(a) * ry * l + 4; tips.push([ex, ey]); g.lineWidth = 1.7 - (i % 3) * 0.35; g.beginPath(); g.moveTo(cx, y0); g.quadraticCurveTo(cx + Math.cos(a) * rx * 0.45, y0 - 5, ex, ey); g.stroke(); }
    if (o.fruit) for (let i = 0, n = Math.min(o.n || 8, tips.length); i < n; i++) { // 겨울에도 달려 있는 열매(가지 끝). hang은 꼭지가 긴 열매
      const [x, y0] = tips[(i * 5 + seed) % tips.length], y = y0 + (o.hang ? 3.4 : 1);
      if (o.hang) { g.strokeStyle = "#8a7a5a"; g.lineWidth = 0.6; g.beginPath(); g.moveTo(x, y0); g.lineTo(x, y); g.stroke(); }
      smDot(g, x, y, 1.6, o.fruit); smDot(g, x - 0.4, y - 0.5, 0.45, "rgba(255,255,255,.7)");
    }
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
const SM_TREES = ["round", "cherry", "round", "pine", "round", "round"], SM_SP = {};
function smTreeImg(p) { return trBg(p) || (p.willow ? SM.willow : SM.trees[p.pine ? 3 : [0, 1, 2, 4, 5][p.vi % 5]]); }

// 나무 그림(제미나이, tools/make_trees.py로 오림): stickers/tree/<번호>_<모습>.webp. 받아지기 전·못 받으면 위의 코드 그림 그대로
// 모습: p 새잎(4~5월) s 여름(6~9월) a 단풍(10~11월) w 겨울(12~3월) f 꽃 피는 달(TREE_STYLE의 flower.m)
const TREES_ART = /*__TREES__*/{}, TR = { im: {}, bg: null, ask: {} };
function trState(sp, m) {
  const has = TREES_ART[sp.id] || "", fl = TREE_STYLE[sp.name].flower, k = fl && fl.m.includes(m) && has.includes("f") ? "f" : m === 12 || m <= 3 ? "w" : m <= 5 ? "p" : m <= 9 ? "s" : "a";
  return has.includes(k) ? k : has.includes("s") ? "s" : "";
}
function trGet(key) { // 다 받았으면 그림, 아니면 받기 시작하고 null
  const o = TR.im[key]; if (o) return o.ok ? o.img : null;
  if (TR.ask[key] > performance.now()) return null;
  const img = new Image(), q = TR.im[key] = { img, ok: false };
  img.onload = () => (img.decode ? img.decode().catch(() => {}) : Promise.resolve()).then(() => { q.ok = true; clearTimeout(TR.t); TR.t = setTimeout(refreshMini, 700); }); // 작은 지도의 나무도 새 그림으로
  img.onerror = () => { if (TR.im[key] === q) delete TR.im[key]; TR.ask[key] = performance.now() + 20000; };
  img.src = `stickers/tree/${key}.webp`; return null;
}
const TR_FR = {}; // 열매를 얹은 그림
function trSp(sp, m = save.month) { // 관찰 나무
  const k = trState(sp, m); if (!k) return null;
  const im = trGet(sp.id + "_" + k), fr = TREE_STYLE[sp.name].fruit; if (!im) return null;
  if (!fr || !fr.m.includes(m) || k === "w" || (k === "a" && sp.name !== "상수리나무")) return im; // 겨울·단풍 그림에는 열매도 그려져 있음(도토리만 빼고)
  const key = sp.id + "_" + k; if (TR_FR[key]) return TR_FR[key];
  const c = TR_FR[key] = document.createElement("canvas"), W = c.width = im.naturalWidth, H = c.height = im.naturalHeight, g = c.getContext("2d"); g.drawImage(im, 0, 0);
  for (let i = 0; i < fr.n * 1.5; i++) { const a = hash2(sp.id, i, 51) * TAU, q = Math.sqrt(hash2(sp.id, i, 52)) * 0.8, x = W / 2 + Math.cos(a) * W * 0.36 * q, y = H * 0.36 + Math.sin(a) * H * 0.26 * q; smDot(g, x, y + 1, 5.4, "rgba(30,40,20,.45)"); smDot(g, x, y, 4.8, fr.col); smDot(g, x - 1.5, y - 1.6, 1.5, "rgba(255,255,255,.75)"); }
  return c;
}
// 이름 없는 배경 나무: 헷갈리지 않게 이 장소의 관찰 나무가 아닌 종의 그림을 씀(봄 벚꽃 자리만 왕벚나무)
const TR_POOL = ["느티나무", "상수리나무", "물푸레나무", "계수나무", "대왕참나무", "회화나무", "이팝나무", "칠엽수", "오리나무", "단풍나무", "버드나무", "낙우송"];
function trBgPick() {
  const away = (n) => { const s = spByName(n); return s && !livesHere(s); }, ok = TR_POOL.filter(away), L = [...ok, ...TR_POOL.filter((n) => !ok.includes(n))].slice(0, 4).map(spByName);
  return { n: [L[0], spByName("왕벚나무"), L[1], L[2], L[3]], pine: away("소나무") ? spByName("소나무") : null, wil: spByName("수양버들") };
}
function trBg(p) {
  if (!TREES_ART.fir) return null;
  const b = TR.bg || (TR.bg = trBgPick()), m = save.month; if (p.pine && !b.pine) return trGet("fir_s");
  const sp = p.willow ? b.wil : p.pine ? b.pine : b.n[p.vi % 5], k = sp && trState(sp, m);
  return k ? trGet(sp.id + "_" + (k === "f" && sp.name !== "왕벚나무" ? (m <= 5 ? "p" : "s") : k)) : null; // 배경 나무는 벚꽃 말고는 꽃 없이
}
const trK = (im) => im instanceof HTMLImageElement ? 0.2 : 0.25; // 배경 나무는 관찰 나무보다 작게(길과 생물을 덜 가리게)
function trClear() { for (const k in TR_FR) { smFree(TR_FR[k]); delete TR_FR[k]; } TR.im = {}; TR.bg = null; }
function smReed(seed, sway, se) { // 부드러운 갈대 덤불
  const c = document.createElement("canvas"), K = 4; c.width = 26 * K; c.height = 34 * K;
  const g = c.getContext("2d"), R = (i) => hash2(seed, i, 91); g.scale(K, K); g.lineCap = "round";
  const C = { 봄: ["#5f8f45", "#86b55a", "#b9a878"], 여름: ["#3f7d3c", "#64a24c", "#a58a5c"], 가을: ["#a88a45", "#cdb063", "#e6d3a4"], 겨울: ["#a89468", "#c9b88c", "#efe6cf"] }[se];
  for (let i = 0; i < 15; i++) {
    const x = 5 + i * 1.15 + R(i), l = 15 + R(i + 20) * 13, b = (R(i + 40) - 0.5) * 9 + sway * 2, tx = x + b, ty = 32 - l;
    g.strokeStyle = C[i % 2]; g.lineWidth = 1.1; g.beginPath(); g.moveTo(x, 33); g.quadraticCurveTo(x, 33 - l * 0.6, tx, ty); g.stroke();
    if (i % 3 === 0) { g.strokeStyle = C[2]; g.lineWidth = 2.2; g.beginPath(); g.moveTo(tx - b * 0.06, ty + 3.5); g.quadraticCurveTo(tx, ty, tx + 1.6 + sway, ty - 1.5); g.stroke(); }
    else if (i % 3 === 1) { g.lineWidth = 0.9; g.beginPath(); g.moveTo(x + b * 0.2, 33 - l * 0.5); g.quadraticCurveTo(x + 3, 33 - l * 0.75, x + 5 + sway, 33 - l * 0.6); g.stroke(); }
  }
  return c;
}
function smSpTree(sp, month = save.month) { // 관찰 나무: 종마다 모양·잎·꽃·열매 색은 원래 그림(TREE_STYLE)과 같게
  const key = sp.name + month; if (SM_SP[key]) return SM_SP[key];
  const st = TREE_STYLE[sp.name]; if (!st) return null;
  const se = seasonOf(month), base = st.leaf[se === "봄" ? 0 : se === "가을" ? 2 : 1], on = (q) => q && q.m.includes(month), full = on(st.flower) && st.flower.full;
  const kaki = sp.name === "감나무" && month === 12; // 감나무 까치밥
  const leaf = full ? [smTint(st.flower.col[2] || st.flower.col[0], -0.1), st.flower.col[0], smTint(st.flower.col[0], 0.5)] : [smTint(base, -0.32), smTint(base, -0.06), smTint(base, 0.28)];
  return (SM_SP[key] = smTreeMake(sp.id, { w: 60, h: 72, crown: st.crown, leaf, bark: st.bark, bare: !st.evergreen && (month === 12 || month <= 3) && !full, flower: on(st.flower) ? st.flower.col : null, dens: st.flower && st.flower.dens, full, fruit: kaki ? "#e8601a" : on(st.fruit) ? st.fruit.col : null, n: kaki ? 3 : st.fruit && st.fruit.n, hang: st.fruit && st.fruit.hang }));
}

// 장소·계절이 바뀔 때: 나무·건물 띠·걷기 판정을 준비하고 땅 조각은 비움(그릴 때 만듦)
function drawSmooth(season) {
  trClear();
  const V = smUnpack(MAP.vec);
  for (const c of [...SM.chunks.values(), SM.job && SM.job.c, ...new Set(SM.parts.map((p) => p.c)), ...SM.trees, SM.willow, ...(SM.reeds || []).flat(), SM.shade]) smFree(c); // 앞 장소의 그림
  for (const k of Object.keys(SM_SP)) if (k.replace(/\D+/, "") !== String(save.month)) { smFree(SM_SP[k]); delete SM_SP[k]; } // 다른 달의 관찰 나무
  SM.k = Math.max(2, Math.min(4, Z)); SM.season = season; SM.chunks.clear(); SM.last = SM.job = null; SM.parts = []; SM.mk = MAP;
  SM.trees = SM_TREES.map((kd, i) => smTree(i * 7 + 3, kd, season)); SM.willow = smTreeMake(5, { w: 56, h: 62, crown: "weep", leaf: SM_LEAF[season === "가을" ? "봄" : season], bark: "#6f5a42", bare: season === "겨울" });
  SM.reeds = [0, 1, 2].map((i) => [smReed(i + 1, 0, season), smReed(i + 1, 1, season)]);
  const s = SM.shade = document.createElement("canvas"); s.width = s.height = 48; { const g = s.getContext("2d"), gr = g.createRadialGradient(24, 24, 2, 24, 24, 23); gr.addColorStop(0, "rgba(20,45,30,.42)"); gr.addColorStop(1, "rgba(20,45,30,0)"); g.fillStyle = gr; g.fillRect(0, 0, 48, 48); }
  ground.width = ground.height = 1;
  // 선·면을 한 번만 만들어 둠
  const P = SM.P = { out: {} }, O = V.out;
  for (const k of ["area", "road", "water", "bld"]) P.out[k] = O[k].map((s) => ({ s, q: k === "area" ? smP2([s.p]) : k === "bld" ? null : smC2(s.p), b: smBox(s.p, k === "bld" ? 60 : 50) }));
  P.out.cross = O.cross.map((p) => ({ q: smC2(p), b: smBox(p, 20) })); P.out.rail = O.rail.map((p) => ({ q: smC2(p), b: smBox(p, 20) }));
  if (V.park) {
    for (const k of ["inside", "water", "deep", "marsh", "forest", "flower", "path", "plaz", "lot"]) P[k] = !V[k].length ? null : k === "lot" ? smP2(V[k]) : smR2(V[k]);
    for (const k of ["stroke", "deck"]) P[k] = V[k].map((s) => ({ s, q: smC2(s.p), b: smBox(s.p, 50) }));
    P.fence = V.fence.map((p) => { const o = []; let acc = 0; for (let i = 0; i + 1 < p.length; i++) { const a = p[i], b = p[i + 1], L = Math.hypot(b[0] - a[0], b[1] - a[1]) * T; for (; acc < L; acc += 10) o.push([(a[0] + (b[0] - a[0]) * acc / L) * T, (a[1] + (b[1] - a[1]) * acc / L) * T]); acc -= L; } return o; });
  }
  P.shade = new Path2D();
  for (const b of V.blds) { let A = 0; b.p.forEach((p, i) => { const q = b.p[(i + 1) % b.p.length]; A += p[0] * q[1] - q[0] * p[1]; }); const p = A < 0 ? b.p.slice().reverse() : b.p; for (let i = 0; i <= b.h * 0.6; i += 2) P.shade.addPath(smP2([p]), new DOMMatrix([1, 0, 0, 1, i, i * 0.35])); }
  smMask();
  const winter = season === "겨울";
  for (const b of V.blds) smStrips(b.p, b.h + (b.roof === "tile" ? 10 : 0), false, (q) => smBuilding(q, b, winter));
  if (V.canopy) smStrips(V.canopy, 13, true, (q) => smCanopy(q, V.canopy, 13));
}

// 땅 그리기. B = [x0,y0,x1,y1] 이 네모에 걸린 것만. fine=false는 작은 지도용(자잘한 무늬 빼고)
function smPaint(g, B, fine) {
  const V = MAP.vec, season = SM.season, SG = SEASON_GROUND[season], winter = season === "겨울", fall = season === "가을", P = SM.P, WW = MW * T, HH = MH * T;
  g.lineJoin = g.lineCap = "round";
  const vis = (L) => L.filter((o) => smHit(o.b, B));
  const st = (q, w, c) => { g.strokeStyle = c; g.lineWidth = w; g.stroke(q); };
  const dashed = (d, q, w, c, off = 0) => { g.save(); g.lineCap = "butt"; g.setLineDash(d); g.lineDashOffset = off; st(q, w, c); g.restore(); };
  const fillP = (p, c) => { smPath(g, p); g.fillStyle = c; g.fill(); };
  const roundP = (p, c, r) => { smPath(g, p); g.fillStyle = g.strokeStyle = c; g.lineWidth = r; g.fill(); g.stroke(); };
  const line = (p, w, c) => { smCurve(g, p); g.strokeStyle = c; g.lineWidth = w * T; g.stroke(); };
  const dash = (d, p, w, c) => { g.save(); g.lineCap = "butt"; g.setLineDash(d); line(p, w, c); g.restore(); };
  const soft = (x, y, r, c) => { const gr = g.createRadialGradient(x, y, 0, x, y, r); gr.addColorStop(0, c); gr.addColorStop(1, c + "00"); g.fillStyle = gr; g.fillRect(x - r, y - r, r * 2, r * 2); };
  const blot = (n, cols, r0, s) => { for (let i = 0; i < n; i++) { const x = hash2(i, s, 1) * WW, y = hash2(i, s, 2) * HH, r = r0 * (0.6 + hash2(i, s, 3)); if (smHit([x - r, y - r, x + r, y + r], B)) soft(x, y, r, cols[i % cols.length]); } };
  const cells = (m, f) => { for (let y = Math.max(0, Math.floor(B[1] / T) - m); y <= Math.min(MH - 1, Math.ceil(B[3] / T) + m); y++) for (let x = Math.max(0, Math.floor(B[0] / T) - m); x <= Math.min(MW - 1, Math.ceil(B[2] / T) + m); x++) f(x, y, ROWS[y][x]); };

  // 1) 바깥 동네
  g.fillStyle = winter ? "#dfe5e3" : "#b5bd97"; g.fillRect(B[0], B[1], B[2] - B[0], B[3] - B[1]);
  const AC = { residential: "#c3c6b6", commercial: "#c9c5bb", retail: "#c9c5bb", industrial: "#bfbfb8", construction: "#c9b896", railway: "#b3ab98", school: "#c5c9ac", park: "#93b173", garden: "#93b173", golf_course: "#a3c77e", wood: "#7f9f63", grass: "#a9c07f", field: "#c8bd86", water: "#6fa9cf", parking: "#a3a8a8", tennis: "#4f7fa8", badminton: "#5f9a7a", basketball: "#b98565", pitch: "#6ea659", soccer: "#6ea659", baseball: "#c4a36c" };
  for (const { s, q } of vis(P.out.area)) { g.fillStyle = AC[s.k] || "#b9bda8"; g.fill(q); if (s.k === "water") st(q, 2, "#d9e8ee"); }
  for (const { s, q } of vis(P.out.water)) { st(q, s.w * T + 4, "#b7ab84"); st(q, s.w * T, "#6fa9cf"); }
  for (const { q } of vis(P.out.rail)) { st(q, 12, "#8f8778"); dashed([1.5, 4], q, 8, "#6a5f50"); for (const o of [-1.8, 1.8]) { g.save(); g.translate(o, o * 0.6); st(q, 0.8, "#e1e4e4"); g.restore(); } }
  const RD = vis(P.out.road);
  for (const { s, q } of RD) st(q, (s.w + 0.25) * T, "#dcdccf");
  for (const { s, q } of RD) st(q, s.w * T, s.k === "foot" || s.k === "footway" ? "#d4cdbd" : s.k === "big" || s.k === "primary" ? "#70777c" : "#979da0");
  for (const { s, q } of RD) if (s.k === "big" || s.k === "primary") dashed([9, 9], q, 1.1, "#f4f4ee");
  for (const { q } of vis(P.out.cross)) dashed([3, 3], q, V.park ? 13 : 17.6, "#f5f5f0");
  for (const { s } of vis(P.out.bld)) {
    const apt = s.k === "apartments", sch = s.k === "school", h = s.h || (apt ? 44 : sch ? 34 : 18);
    g.fillStyle = "rgba(30,45,40,.2)"; smPath(g, s.p, Math.min(10, h * 0.3), 5); g.fill();
    if (fine) smBuilding(g, { p: s.p, h, fl: s.fl || (apt ? 5 : sch ? 3 : 1), out: true }, winter); else { fillP(s.p, "#d3d2c8"); smPath(g, s.p, 0, -h); g.fillStyle = "#bdbcb4"; g.fill(); }
  }
  g.fillStyle = winter ? "rgba(225,235,238,.3)" : "rgba(214,222,196,.28)"; g.fillRect(B[0], B[1], B[2] - B[0], B[3] - B[1]); // 바깥은 옅게

  // 2) 안쪽 잔디
  g.save(); if (V.park) { if (P.inside) g.clip(P.inside, "evenodd"); } else { smPath(g, V.bound); g.clip(); }
  g.fillStyle = SG.g[0]; g.fillRect(B[0], B[1], B[2] - B[0], B[3] - B[1]);
  g.globalAlpha = 0.5;
  for (let y = Math.floor(B[1] / 44) - 1; y <= B[3] / 44 + 1; y++) for (let x = Math.floor(B[0] / 44) - 1; x <= B[2] / 44 + 1; x++) soft((x + hash2(x, y, 71)) * 44, (y + hash2(x, y, 72)) * 44, 22 + hash2(x, y, 73) * 30, [SG.g[2], SG.g[1], SG.g[3]][Math.floor(hash2(x, y, 74) * 3)]);
  g.globalAlpha = 1;
  if (V.park && P.forest) { // 숲 바닥(빽빽한 곳)
    g.globalAlpha = 0.5; st(P.forest, 14, { 봄: "#4f8a3f", 여름: "#3f7a38", 가을: "#8a7436", 겨울: "#c3cbc6" }[season]); g.globalAlpha = 1;
    g.fillStyle = { 봄: "#4c8440", 여름: "#376e36", 가을: "#8b6c34", 겨울: "#b9c2bd" }[season]; g.fill(P.forest, "evenodd");
  }
  if (fine) cells(1, (x, y, c) => {
    if (c === "X") return; const h = (s) => hash2(x, y, s), X = x * T, Y = y * T;
    if ("gtfpk".includes(c)) {
      g.lineWidth = 0.8;
      for (let i = 0; i < 2; i++) { const a = X + h(10 + i) * T, b = Y + h(20 + i) * T; g.strokeStyle = SG.g[i % 2 ? 1 : 3]; g.beginPath(); g.moveTo(a - 1.4, b - 2.2); g.lineTo(a, b); g.lineTo(a + 1.5, b - 2.6); g.stroke(); }
      if (c === "f" || (c === "t" && fall)) for (let i = 0; i < 4; i++) { g.fillStyle = (fall ? ["#d8782a", "#c84a2a", "#e8c04a", "#a8632a"] : winter ? ["#e9eff0", "#a59c8c", "#dfe7e8", "#c9d2d2"] : ["#2f6230", "#5f9a48", "#6b5a38", "#3f7a3a"])[i]; g.beginPath(); g.ellipse(X + h(30 + i) * T, Y + h(40 + i) * T, 2.2 + h(50 + i) * 1.6, 1.2, h(60 + i) * 3, 0, TAU); g.fill(); }
      if (c === "g" && SG.flowers && h(44) < SG.flowers * 1.2) { const a = X + 3 + h(45) * 10, b = Y + 3 + h(46) * 10, col = SG.fcol[Math.floor(h(47) * SG.fcol.length)]; for (let q = 0; q < 4; q++) smDot(g, a + Math.cos(q * 1.57) * 1.1, b + Math.sin(q * 1.57) * 1.1, 0.9, col); smDot(g, a, b, 0.7, "#f3c53c"); }
      if (c === "g" && SG.leaves && h(48) < 0.45) { g.fillStyle = ["#d8782a", "#c84a2a", "#e8c04a"][Math.floor(h(49) * 3)]; g.beginPath(); g.ellipse(X + h(51) * T, Y + h(52) * T, 1.7, 0.9, h(53) * 3, 0, TAU); g.fill(); }
    }
  });

  if (V.park) {
    // 갈대밭 바닥
    if (P.marsh) { g.globalAlpha = 0.6; st(P.marsh, 7, winter ? "#cdd5cf" : "#86995a"); g.globalAlpha = 1; g.fillStyle = { 봄: "#8a9c5c", 여름: "#74914f", 가을: "#a8975a", 겨울: "#c6c9b6" }[season]; g.fill(P.marsh, "evenodd"); }
    // 물
    if (P.water) {
      const C = { 봄: ["#4f9fce", "#3b86ba", "#8fcbe0"], 여름: ["#4699c9", "#317cb0", "#86c8de"], 가을: ["#4b90bb", "#3a789f", "#93c2d2"], 겨울: ["#7fa9c2", "#5f8dab", "#d5e8f0"] }[season];
      st(P.water, 9, winter ? "#dfe3dc" : "#a9a06a"); st(P.water, 5, winter ? "#c9c3b2" : "#c9b583");
      g.save(); g.clip(P.water, "evenodd"); g.fillStyle = C[0]; g.fillRect(B[0], B[1], B[2] - B[0], B[3] - B[1]);
      if (P.deep) { g.globalAlpha = 0.35; for (const w of [26, 13]) st(P.deep, w, C[1]); g.globalAlpha = 1; g.fillStyle = C[1]; g.fill(P.deep, "evenodd"); }
      g.globalAlpha = 0.3; for (const w of [30, 20, 12]) st(P.water, w, C[2]); g.globalAlpha = 1; st(P.water, 3, winter ? "#f2f9fb" : "#d6eef4");
      if (fine) cells(1, (x, y, c) => {
        if (!WATER.has(c)) return; const h = (s) => hash2(x, y, s), X = x * T, Y = y * T;
        if (h(80) < 0.4) { const a = X + h(81) * T, b = Y + h(82) * T, l = 3 + h(83) * 5; g.strokeStyle = "rgba(255,255,255,.28)"; g.lineWidth = 0.8; g.beginPath(); g.moveTo(a - l, b); g.quadraticCurveTo(a - l / 2, b - 1.6, a, b); g.quadraticCurveTo(a + l / 2, b + 1.6, a + l, b); g.stroke(); }
        if (c === "W" && !winter && h(90) < (season === "봄" ? 0.08 : 0.16)) for (let i = 0; i < 3; i++) { // 연잎
          const a = X + 3 + h(91 + i * 4) * 12, b = Y + 3 + h(92 + i * 4) * 10, r = (season === "봄" ? 2.2 : 3.4) * (0.7 + h(93 + i * 4) * 0.5), q = h(94 + i * 4) * 6;
          g.fillStyle = "rgba(15,50,70,.25)"; g.beginPath(); g.ellipse(a + 0.8, b + 1, r, r * 0.75, 0, 0, TAU); g.fill();
          g.fillStyle = fall ? "#9a9443" : "#4f9d49"; g.beginPath(); g.moveTo(a, b); g.ellipse(a, b, r, r * 0.75, 0, q, q + TAU - 0.5); g.closePath(); g.fill(); g.strokeStyle = fall ? "#bdb765" : "#86c56e"; g.lineWidth = 0.5; g.stroke();
          if (season === "여름" && i === 0 && h(93) < 0.4) { for (let k = 0; k < 6; k++) { g.fillStyle = k % 2 ? "#fbd3e0" : "#f093b4"; g.beginPath(); g.ellipse(a + Math.cos(k) * 1.4, b - 1 + Math.sin(k) * 1, 1.5, 0.8, k, 0, TAU); g.fill(); } smDot(g, a, b - 1, 0.7, "#f6d95c"); }
        }
        if (fall && h(95) < 0.1) { g.fillStyle = "#d8782a"; g.beginPath(); g.ellipse(X + h(96) * T, Y + h(97) * T, 1.6, 0.9, h(98) * 3, 0, TAU); g.fill(); }
        if (winter && c === "s") { g.strokeStyle = "rgba(255,255,255,.75)"; g.lineWidth = 0.6; g.beginPath(); g.moveTo(X + h(96) * T, Y + h(97) * T); g.lineTo(X + h(98) * T, Y + h(99) * T); g.lineTo(X + h(100) * T, Y + h(101) * T); g.stroke(); }
      });
      if (P.marsh) { g.globalAlpha = 0.72; g.fillStyle = { 봄: "#7d9a66", 여름: "#69905a", 가을: "#a1935f", 겨울: "#bcc4b6" }[season]; g.fill(P.marsh, "evenodd"); g.globalAlpha = 1; }
      g.restore();
    }
    // 광장·주차장·찻길·산책로
    const sand = winter ? ["#cfc7b4", "#eee8da"] : ["#c2a673", "#e6d2a4"], SK = vis(P.stroke), car = SK.filter((o) => o.s.k === "car"), foot = SK.filter((o) => o.s.k !== "car");
    if (P.plaz) { st(P.plaz, 2.4, "#a59c8a"); g.fillStyle = winter ? "#dddbd4" : "#d3cdc0"; g.fill(P.plaz, "evenodd");
      if (fine) { g.save(); g.clip(P.plaz, "evenodd"); g.strokeStyle = "rgba(115,105,85,.2)"; g.lineWidth = 0.6; g.beginPath(); for (let y = Math.floor(B[1] / 8) * 8; y < B[3]; y += 8) { g.moveTo(B[0], y); g.lineTo(B[2], y); for (let x = Math.floor(B[0] / 16) * 16 + (y / 8 % 2 ? 8 : 0); x < B[2]; x += 16) { g.moveTo(x, y); g.lineTo(x, y + 8); } } g.stroke(); g.restore(); } }
    for (const { s, q } of car) st(q, s.w * T + 3, "#e2dfd3");
    if (P.path) st(P.path, 2.6, sand[0]); for (const { s, q } of foot) st(q, s.w * T + 2.6, sand[0]);
    if (P.lot) { st(P.lot, 3, "#e2dfd3"); g.fillStyle = "#9aa0a2"; g.fill(P.lot, "evenodd"); }
    for (const { s, q } of car) st(q, s.w * T, "#959b9d");
    if (P.path) { g.fillStyle = sand[1]; g.fill(P.path, "evenodd"); } for (const { s, q } of foot) st(q, s.w * T, sand[1]);
    for (const { s, q } of car) if (s.w > 1.6) dashed([7, 8], q, 1, "#eef0ea");
    if (fine) { // 길의 흙 무늬
      cells(0, (x, y, c) => { if (c !== "p") return; for (let i = 0; i < 5; i++) { g.fillStyle = i % 2 ? "rgba(140,105,60,.2)" : "rgba(255,250,230,.4)"; g.fillRect((x + hash2(x, y, 120 + i)) * T, (y + hash2(x, y, 130 + i)) * T, 1, 0.8); } });
    }
    // 운동장·놀이터
    for (const s of V.pitch) {
      if (!smHit(smBox(s.p, 8), B)) continue;
      const C = { play: ["#d99a72", "#e9b48d"], soccer: ["#5d9a4e", "#79b45f"], tennis: ["#3f6d96", "#4f83b0"], basketball: ["#a8644a", "#c67d62"], badminton: ["#4a8568", "#5f9a80"], baseball: ["#b38f55", "#d8b87e"], track: ["#a8523f", "#c46b54"] }[s.k] || ["#b5915b", "#e0c48e"];
      roundP(s.p, C[0], 4); roundP(s.p, C[1], 1);
      const cx = s.p.reduce((a, p) => a + p[0], 0) / s.p.length, cy = s.p.reduce((a, p) => a + p[1], 0) / s.p.length;
      if (s.k === "play") { // 놀이터 바닥 무늬와 미끄럼틀
        smPath(g, s.p); g.save(); g.clip(); for (let i = 0; i < 4; i++) smDot(g, cx * T + (hash2(i, 1, 5) - 0.5) * 40, cy * T + (hash2(i, 2, 5) - 0.5) * 30, 7, ["#7fb8c9", "#f0c75a", "#9cc46a", "#e07f6a"][i]); g.restore();
        const X = cx * T, Y = cy * T; g.fillStyle = "rgba(30,40,30,.25)"; g.beginPath(); g.ellipse(X + 3, Y + 2, 14, 4, 0, 0, TAU); g.fill();
        g.strokeStyle = "#e3b23c"; g.lineWidth = 4; g.beginPath(); g.moveTo(X + 1, Y - 12); g.quadraticCurveTo(X + 7, Y - 3, X + 14, Y); g.stroke(); g.fillStyle = "#4f87b8"; g.fillRect(X - 8, Y - 13, 9, 14); g.fillStyle = "#d8604a"; g.beginPath(); g.moveTo(X - 10, Y - 13); g.lineTo(X - 3.5, Y - 21); g.lineTo(X + 3, Y - 13); g.fill();
      } else if (s.p.length === 4) {
        const W1 = "rgba(255,255,255,.9)", L1 = Math.hypot(s.p[0][0] - s.p[1][0], s.p[0][1] - s.p[1][1]), L2 = Math.hypot(s.p[1][0] - s.p[2][0], s.p[1][1] - s.p[2][1]), q = L1 > L2 ? [s.p[1], s.p[2], s.p[3], s.p[0]] : s.p, m = 0.05;
        g.strokeStyle = W1; g.lineWidth = 1.2; smLines(g, q, [[m, m], [m, 1 - m], [1 - m, 1 - m], [1 - m, m]], true); smLines(g, q, [[0.5, m], [0.5, 1 - m]]);
        if (s.k === "soccer" || s.k === "basketball") { const r = []; for (let i = 0; i < 40; i++) r.push([0.5 + 0.1 * Math.cos(i / 40 * TAU) , 0.5 + 0.1 * Math.max(L1, L2) / Math.min(L1, L2) * Math.sin(i / 40 * TAU)]); smLines(g, q, r, true); for (const e of [0, 1]) { const A = (v) => e ? 1 - v : v; smLines(g, q, [[A(m), 0.28], [A(0.18), 0.28], [A(0.18), 0.72], [A(m), 0.72]]); } }
      }
    }
    // 꽃밭
    if (P.flower) { st(P.flower, 3, "#8a6a4a"); g.fillStyle = winter ? "#cfd6cf" : fine ? "#4f8a3e" : fall ? "#c98f45" : "#cf7f93"; g.fill(P.flower, "evenodd");
      if (fine) cells(0, (x, y, c) => { if (c !== "l") return; for (let i = 0; i < (winter ? 5 : 18); i++) { const X = (x + 0.06 + hash2(x * 31 + i * 7, y * 17 + i * 3, 50) * 0.88) * T, Y = (y + 0.06 + hash2(x * 13 + i * 5, y * 29 + i * 11, 80) * 0.88) * T; smDot(g, X, Y + 1, 1.2, winter ? "#e9eeee" : "#3f7a34"); if (!winter) { smDot(g, X, Y, 1.45, (fall ? ["#f6c03a", "#e8782a", "#f6e05a", "#c84a2a"] : season === "봄" ? ["#e8303a", "#f8b8cc", "#f6e05a", "#ffffff"] : ["#f25a7a", "#f6e05a", "#ffffff", "#c86ad8"])[Math.floor(hash2(x * 7 + i * 19, y * 11 + i, 110) * 4)]); smDot(g, X, Y, 0.45, "rgba(120,60,20,.5)"); } } });
    }
    // 다리·데크
    const DK = vis(P.deck);
    for (const { s, q } of DK) { g.save(); g.lineCap = "butt"; g.translate(1, 4); st(q, s.w * T, "rgba(15,40,55,.3)"); g.restore(); }
    g.save(); g.lineCap = "butt";
    for (const { s, q } of DK) st(q, s.w * T + 2.6, "#6b4527");
    for (const { s, q } of DK) { st(q, s.w * T, "#94653e"); dashed([3, 1], q, s.w * T - 0.6, winter ? "#cdbda8" : "#b98a5c"); dashed([3, 13], q, s.w * T - 0.6, winter ? "#e8e2d8" : "#c89b6c", 5); }
    g.restore();
    for (const { s, q } of DK) { g.save(); g.lineCap = "butt"; g.setLineDash([1.6, 10.4]); st(q, s.w * T + 4.4, "#4f321b"); g.setLineDash([3, 1]); st(q, s.w * T - 1, winter ? "#cdbda8" : "#b98a5c"); g.restore(); }
  } else {
  const F = V.field;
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
  const ring = (a, c, ra, rc, e = 1) => { const f = (v) => Math.sign(v) * Math.pow(Math.abs(v), e), q = []; for (let i = 0; i < 80; i++) q.push([a + ra * f(Math.cos(i / 80 * TAU)), c + rc * f(Math.sin(i / 80 * TAU))]); return q; };
  roundP(F, "#b5915b", 13); roundP(F, winter ? "#e6d6b8" : "#e3c48b", 10);
  g.save(); smPath(g, F); g.clip(); g.globalAlpha = 0.45; if (fine) blot(90, ["#efd5a2", "#d5b077", "#ead0a0"], 30, 12); g.globalAlpha = 1;
  if (fine) for (let i = 0; i < 2600; i++) { g.fillStyle = i % 3 ? "rgba(150,110,60,.28)" : "rgba(255,245,215,.5)"; g.fillRect(hash2(i, 7, 9) * WW, hash2(i, 8, 9) * HH, 0.9, 0.9); }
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
  const fl = []; cells(3, (x, y, c) => { if (c === "l") fl.push([x + 0.5, y + 0.5]); });
  for (const [c, w] of [["#a9785a", 15], ["#6b4c36", 12.5], [winter ? "#cfd6cf" : "#4f8a3e", 11]]) {
    g.strokeStyle = c; g.lineWidth = w; g.beginPath();
    for (const a of fl) { g.moveTo(a[0] * T, a[1] * T); g.lineTo(a[0] * T + 0.01, a[1] * T); for (const b of fl) if (b[0] > a[0] && Math.hypot(a[0] - b[0], a[1] - b[1]) < 1.5) { g.moveTo(a[0] * T, a[1] * T); g.lineTo(b[0] * T, b[1] * T); } }
    g.stroke();
  }
  if (!winter) fl.forEach(([x, y]) => { for (let i = 0; i < 15; i++) { const a = hash2(x * 2, y * 2, i + 3) * TAU, r = hash2(x * 2, y * 2, i + 40) * 5.2, X = x * T + Math.cos(a) * r, Y = y * T + Math.sin(a) * r; smDot(g, X, Y, 1.3, ["#f2607e", "#ffd95a", "#ffffff", "#c98be0"][i % 4]); smDot(g, X, Y, 0.4, "rgba(120,60,20,.5)"); } });
  }

  // 그림자(건물·통로·나무)
  g.fillStyle = "rgba(20,48,42,.2)"; g.fill(P.shade); if (V.canopy) { smPath(g, V.canopy, 5, 2); g.fill(); }
  g.restore(); // 안쪽 끝
  for (const p of props) if ((p.kind === "tree" || p.kind === "deco") && p.x > B[0] - 24 && p.x < B[2] + 24 && p.y > B[1] - 12 && p.y < B[3] + 12) g.drawImage(SM.shade, p.x - 14, p.y - 8, 38, 16);

  if (V.park) { // 나무 울타리
    g.lineCap = "butt";
    for (const f of P.fence) for (let i = 0; i < f.length; i++) {
      const p = f[i], q = f[i + 1]; if (p[0] < B[0] - 14 || p[0] > B[2] + 14 || p[1] < B[1] - 14 || p[1] > B[3] + 14) continue;
      if (q) { g.strokeStyle = "#b08a5e"; g.lineWidth = 1.5; for (const h of [3, 7]) { g.beginPath(); g.moveTo(p[0], p[1] - h); g.lineTo(q[0], q[1] - h); g.stroke(); } }
      g.strokeStyle = "#7c5a38"; g.lineWidth = 2.2; g.beginPath(); g.moveTo(p[0], p[1] + 0.5); g.lineTo(p[0], p[1] - 9); g.stroke();
      if (winter) { g.strokeStyle = "#fff"; g.lineWidth = 2.4; g.beginPath(); g.moveTo(p[0], p[1] - 9); g.lineTo(p[0], p[1] - 10); g.stroke(); }
    }
    g.lineCap = "round";
  } else {
  const F = V.field;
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
  }
  for (const b of V.blds) if (smHit(smBox(b.p, b.h + 24), B)) smBuilding(g, b, winter);
  if (V.canopy) smCanopy(g, V.canopy, 13);
}
// 작은 지도·전체 지도 그림
function smMini(g, sc) {
  g.save(); g.scale(sc / T, sc / T); smPaint(g, [0, 0, MW * T, MH * T], false); g.restore();
  const q = sc / T; g.imageSmoothingQuality = "high";
  for (const p of props) if (p.kind === "tree" || p.kind === "deco") { const im = smTreeImg(p), w = im.width * trK(im) * q, h = im.height * trK(im) * q; g.drawImage(im, p.x * q - w / 2, p.y * q - h, w, h); }
}
