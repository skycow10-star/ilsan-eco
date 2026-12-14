// ───────────────────────── 탐험가 그림(부드러운 선 그림) ─────────────────────────
// tools/build.py가 game.html의 /*__HERO__*/ 자리에 넣는다. 그림 파일 없이 코드로 그림.
// 옷 두 가지: 탐험대 옷(모자·조끼·머리 색 고르기) / 동물 옷(나의 동물에 맞춰 저절로, SUITS)
// 그림 칸은 280×330(몸 가운데 x=140, 발끝 y=318), 게임에서는 10칸 = 1픽셀. 옆모습은 왼쪽을 본다(오른쪽은 뒤집어 그림)
const HERO_W = 280, HERO_H = 330, HERO_K = 0.8;
function hMix(a, b, t) { const n = (c) => [1, 3, 5].map((i) => parseInt(c.slice(i, i + 2), 16)), p = n(a), q = n(b); return "#" + p.map((v, i) => Math.round(v + (q[i] - v) * t).toString(16).padStart(2, "0")).join(""); }
const hP = (g, d, f, s, w = 4) => { const p = new Path2D(d); if (f) { g.fillStyle = f; g.fill(p); } if (s) { g.strokeStyle = s; g.lineWidth = w; g.stroke(p); } };
const hE = (g, x, y, a, b, f, s, w = 4, r = 0) => { g.beginPath(); g.ellipse(x, y, a, b, r, 0, 7); if (f) { g.fillStyle = f; g.fill(); } if (s) { g.strokeStyle = s; g.lineWidth = w; g.stroke(); } };
const hG = (g, y0, y1, a, b) => { const q = g.createLinearGradient(0, y0, 0, y1); q.addColorStop(0, a); q.addColorStop(1, b); return q; };
const hClip = (g, d, f) => { g.save(); g.clip(new Path2D(d)); f(); g.restore(); };
const hAt = (g, x, y, f, r = 0, sx = 1, sy = 1) => { g.save(); g.translate(x, y); g.rotate(r); g.scale(sx, sy); f(g); g.restore(); };
const hMir = (g, f) => { for (const k of [1, -1]) hAt(g, 120, 0, () => f(k), 0, k); }; // 좌우 대칭(가운데 x=120, 그리는 쪽은 오른쪽)
const H_SKIN = ["#ffe7cf", "#ffd6b3", "#c98562"];
const H_FACE = "M52 126C50 84 84 66 120 66C156 66 190 84 188 126C187 160 156 184 120 184C84 184 53 160 52 126Z";
const H_FACES = "M55 126C53 84 86 66 122 66C160 66 190 84 188 126C187 160 156 184 118 184C88 184 64 172 57 152C54 150 50 148 50 145C50 142 54 140 55 126Z";

function hEye(g, x, y, rx, k, o) {
  hE(g, x, y, rx, 18, "#fff"); g.save(); g.beginPath(); g.ellipse(x, y, rx, 18, 0, 0, 7); g.clip(); g.fillStyle = hG(g, y - 18, y + 18, o.eye[0], o.eye[1]); g.fillRect(x - 14, y - 19, 28, 40); hE(g, x, y + 1, rx * 0.5, 9, o.eye[0]); hE(g, x, y + 13, rx * 0.65, 5, o.eye[2]); g.restore();
  hE(g, x - rx * 0.32, y - 7, rx * 0.38, 6, "#fff"); hE(g, x + rx * 0.4, y + 7, 2.4, 2.8, "#fff");
  g.strokeStyle = "#4a2a22"; g.lineWidth = 5; g.beginPath(); g.moveTo(x - k * rx, y - 12); g.quadraticCurveTo(x + k * 2, y - 24, x + k * (rx + 1.5), y - 9); g.stroke();
  if (o.girl) { g.lineWidth = 3.5; g.beginPath(); g.moveTo(x + k * (rx + 0.5), y - 10); g.lineTo(x + k * (rx + 7.5), y - 14); g.moveTo(x + k * (rx + 1.5), y - 5); g.lineTo(x + k * (rx + 7.5), y - 6); g.stroke(); }
  g.strokeStyle = o.h[2]; g.lineWidth = 4; g.beginPath(); g.moveTo(x - k * 8, y - 30); g.quadraticCurveTo(x + k * 3, y - 36, x + k * 12, y - 29); g.stroke();
}
function hCheek(g, x, y) { const q = g.createRadialGradient(x, y, 1, x, y, 16); q.addColorStop(0, "rgba(255,112,112,.62)"); q.addColorStop(1, "rgba(255,112,112,0)"); g.fillStyle = q; g.fillRect(x - 18, y - 18, 36, 36); }
function hFace(g, o, side) {
  const F = side ? H_FACES : H_FACE;
  if (!side && !o.suit) hMir(g, () => { hE(g, 69, 132, 11, 14, H_SKIN[1], H_SKIN[2], 3.5); hE(g, 70, 133, 5, 7, "#f3a98a"); });
  hP(g, F, hG(g, 70, 184, H_SKIN[0], H_SKIN[1]), H_SKIN[2]);
  hClip(g, F, () => hE(g, 120, 82, 82, 30, "rgba(214,130,96,.28)"));
  if (side) {
    hCheek(g, 104, 157); hEye(g, 82, 137, 11, 1, o);
    const M = "M66 161Q76 165 87 160Q86 174 76 174Q67 173 66 161Z"; hP(g, M, "#a53c3c", "#8c3434", 2.5); hClip(g, M, () => hE(g, 77, 175, 6, 5, "#ff8f8f"));
  } else {
    hCheek(g, 75, 156); hCheek(g, 165, 156); for (const k of [-1, 1]) hEye(g, 120 + k * 31, 137, 12.5, k, o);
    hP(g, "M116 151q4 3 8 0", null, "#e39a78", 3);
    const M = "M108 160Q120 164 132 160Q130 174 120 174Q110 174 108 160Z"; hP(g, M, "#a53c3c", "#8c3434", 2.5); hClip(g, M, () => hE(g, 120, 174, 8, 6, "#ff8f8f"));
  }
}
function hShine(g, d, o, x, a, b) { hClip(g, d, () => { g.globalAlpha = 0.75; g.strokeStyle = o.h[3]; g.lineWidth = 7; g.setLineDash([26, 9, 12, 14]); g.beginPath(); g.arc(x, 150, 66, a, b); g.stroke(); g.setLineDash([]); g.globalAlpha = 1; }); }
function hBangs(g, o, side) {
  const D = side ? "M60 124C48 80 82 50 126 50C172 50 200 84 196 130C194 160 180 176 160 182C158 168 158 156 160 146C152 138 148 126 148 112C142 118 134 120 126 119C130 114 132 109 132 104C122 115 106 119 94 116C98 111 100 106 100 101C92 112 78 116 70 112C68 118 64 122 60 124Z"
    : o.girl ? "M50 128C42 78 78 52 120 52C162 52 198 78 190 128C184 120 180 112 178 102C172 110 160 113 150 112C154 106 155 100 154 95C142 110 118 116 96 113C101 108 104 102 104 97C92 110 76 112 66 106C64 116 58 124 50 128Z"
    : "M50 126C44 78 78 52 120 52C162 52 196 78 190 126C184 118 182 110 181 104C174 114 166 116 158 116C160 110 160 104 159 99C148 115 134 119 120 117C125 112 128 106 128 101C116 115 98 118 84 114C89 109 91 104 91 99C82 110 70 112 62 108C60 116 56 122 50 126Z";
  hP(g, D, hG(g, 52, side ? 180 : 126, o.h[0], o.h[1]), o.h[2]); hShine(g, D, o, side ? 126 : 120, 3.75, 5.75);
  if (side && !o.suit) { hE(g, 148, 138, 11, 14, H_SKIN[1], H_SKIN[2], 3.5); hE(g, 147, 139, 5, 7, "#f3a98a"); }
}
function hBraid(g, o, x, lean) { [[176, 15], [196, 14], [214, 12]].forEach(([y, r]) => hE(g, x + (y - 176) * lean, y, r, 12, hG(g, y - 12, y + 12, o.h[0], o.h[1]), o.h[2])); hP(g, `M${x - 6 + 46 * lean} 226h14l5 16q-12 8 -24 0z`, o.h[0], o.h[2]); hP(g, `M${x - 10 + 46 * lean} 221h22v8h-22z`, o.acc, o.h[2], 3); }
function hHat(g, o, dir) {
  hAt(g, 120, 62, () => {
    hE(g, 0, 8, 94, 21, hG(g, -12, 30, o.t[0], o.t[1]), o.t[2]); hE(g, 0, 14, 72, 9, "rgba(90,50,10,.14)");
    const K = "M-58 4C-62 -44 -34 -56 -14 -52Q0 -46 14 -52C36 -56 62 -44 58 4Q0 20 -58 4Z"; hP(g, K, hG(g, -54, 12, o.t[0], o.t[1]), o.t[2]);
    g.globalAlpha = 0.22; for (const y of [-38, -28]) hP(g, `M-50 ${y}Q0 ${y + 13} 50 ${y}`, null, o.t[2], 2.5); g.globalAlpha = 1;
    hP(g, "M-59 -14Q0 4 59 -14L58 4Q0 20 -58 4Z", o.acc, o.acc2, 3.5);
    if (dir === "up") { hP(g, "M0 0l-20 -10v22zM0 0l20 -10v22z", o.acc, o.acc2, 3); return; }
    hAt(g, dir === "side" ? -14 : 0, dir === "side" ? 5 : 0, () => {
      if (o.girl) for (const [x, y, r, f] of [[34, -6, 9, "#fff"], [50, -14, 7, "#ffd9e6"]]) { for (let i = 0; i < 5; i++) hE(g, x + Math.cos(i * 1.257) * r * 0.75, y + Math.sin(i * 1.257) * r * 0.75, r * 0.55, r * 0.55, f, "#d8909f", 2); hE(g, x, y, r * 0.42, r * 0.42, "#ffc93c"); }
      else { hP(g, "M34 -2q-2 -28 24 -34q4 26 -24 34z", "#8fd06a", "#4b8a3a", 3); hP(g, "M36 -6q8 -14 18 -24", null, "#4b8a3a", 2.5); }
    });
  }, dir === "side" ? 0 : dir === "up" ? 0.05 : -0.07);
}
function hShoe(g, o) { hP(g, "M6 244h28v28h-27z", "#ffdcbc", H_SKIN[2]); hP(g, "M4 236h34l1 20h-34z", o.pt, o.pt2); hP(g, "M7 264h26v10h-26z", "#fff", "#c9c2b4", 3); hP(g, "M5 272h29q11 5 8 16q-1 4 -6 4h-30q-4 0 -4 -4z", hG(g, 272, 292, o.bt[0], o.bt[1]), o.bt[2]); hP(g, "M9 279h18", null, "rgba(255,255,255,.22)", 4); }
function hLegs(g, o, side, s) { // s: 걸음(-1·0·1). 앞·뒤는 한 발씩 들고, 옆은 앞뒤로 벌린다
  if (side) for (const k of [1, -1]) { hAt(g, 120, 236, () => { g.translate(16, -236); g.scale(-1, 1); hShoe(g, k === 1 ? Object.assign({}, o, { pt: hMix(o.pt, "#000000", 0.18) }) : o); }, s * k * 0.42, 1, s ? 0.97 : 1); if (!s) continue; }
  else hMir(g, (k) => hAt(g, 0, s * k > 0 ? -10 : 0, () => hShoe(g, o)));
}
function hCam(g, x, y, side) {
  hAt(g, x - 120, y, () => {
    if (side) { hP(g, "M110 4h-9q-5 0 -5 5v13q0 5 5 5h9z", "#dfe6ee", "#2b3044", 3.5); hP(g, "M98 9v13", null, "#74d0ee", 4); }
    hP(g, side ? "M112 0h4l4 -7h10l4 7q6 0 6 6v19q0 6 -6 6h-22q-6 0 -6 -6v-19q0 -6 6 -6z" : "M98 0h9l5 -7h16l5 7h9q6 0 6 6v19q0 6 -6 6h-44q-6 0 -6 -6v-19q0 -6 6 -6z", hG(g, -7, 31, "#5d6580", "#3d435a"), "#2b3044");
    if (!side) { hE(g, 120, 15, 12.5, 12.5, "#dfe6ee", "#2b3044", 3.5); hE(g, 120, 15, 8, 8, hG(g, 7, 23, "#2d6f9e", "#74d0ee")); hE(g, 117, 12, 2.6, 2.6, "#fff"); hE(g, 139, 6, 3, 3, "#ffcf4a"); }
  });
}
const H_BODY = "M86 184Q120 174 154 184Q166 214 164 246Q120 258 76 246Q74 214 86 184Z", H_BODYS = "M92 184Q120 173 146 184Q160 214 156 246Q120 257 86 246Q80 214 92 184Z", H_ARM = "M33 190q16 10 12 30q-4 12 -16 10q-7 -4 -3 -12q4 -8 -1 -16z", H_ARMS = "M112 192q14 -6 22 6q4 18 -16 32q-12 8 -22 10q-9 -2 -5 -12q14 -10 14 -22z";
const hHand = (g, x, y, c = "#ffdcbc", s = H_SKIN[2]) => hE(g, x, y, 10, 9.5, c, s, 3.5);

// ── 탐험대 옷
function heroTeam(g, o, dir, s) {
  const V = hG(g, 180, 250, o.v[0], o.v[1]), BP = () => hG(g, 186, 246, "#e8a45c", "#c97f3c"), B0 = "#8d5424";
  if (dir === "up") {
    hLegs(g, o, false, s); hP(g, H_BODY, V, o.v[2]); hMir(g, () => { hP(g, H_ARM, V, o.v[2]); hHand(g, 31, 234); });
    hP(g, "M88 190q32 -10 64 0q8 28 4 52q-36 10 -72 0q-4 -24 4 -52z", BP(), B0); hP(g, "M86 190q34 -10 68 0l-3 22q-31 10 -62 0z", "#f0b672", B0, 3.5); hP(g, "M100 222h40v16q-20 5 -40 0z", "#dc9850", B0, 3.5); hE(g, 120, 214, 5, 5, "#ffcf4a", B0, 3);
    const H = o.girl ? "M46 120C40 76 78 50 120 50C162 50 200 76 194 120C198 160 184 182 160 186Q120 194 80 186C56 182 42 160 46 120Z" : "M48 120C42 76 78 50 120 50C162 50 198 76 192 120C192 156 178 178 160 184L148 178L136 188L120 180L104 188L92 178L80 184C62 178 48 156 48 120Z";
    hP(g, H, hG(g, 60, 186, o.h[0], o.h[1]), o.h[2]); hShine(g, H, o, 120, 3.75, 5.75);
    g.globalAlpha = 0.5; hP(g, "M120 110v60M96 112q-4 34 -2 56M144 112q4 34 2 56", null, o.h[2], 3); g.globalAlpha = 1;
    if (o.girl) { hBraid(g, o, 66, -0.16); hBraid(g, o, 174, 0.16); }
    return hHat(g, o, dir);
  }
  if (dir === "side") {
    hLegs(g, o, true, s); hP(g, "M140 186q42 -4 46 26v16q-2 16 -24 16h-22z", BP(), B0); hP(g, "M166 214q16 -2 19 4v12q-3 10 -19 9z", "#dc9850", B0, 3.5);
    hP(g, H_BODYS, V, o.v[2]); hP(g, "M92 184l-7 62q-3 -32 7 -62z", "#fffaf0", o.v[2], 3); hP(g, "M126 184q14 24 2 60", null, B0, 5);
    hP(g, "M88 184Q118 198 148 182L150 192Q120 208 96 202L88 214L84 200Z", o.acc, o.acc2, 3.5); hCam(g, 82, 212, true); hP(g, H_ARMS, V, o.v[2]); hHand(g, 92, 234);
    hFace(g, o, true); hBangs(g, o, true); if (o.girl) hBraid(g, o, 170, 0.1); return hHat(g, o, dir);
  }
  if (o.girl) { hE(g, 120, 124, 74, 62, o.h[1], o.h[2]); hBraid(g, o, 54, -0.16); hBraid(g, o, 186, 0.16); } else hE(g, 120, 124, 74, 60, o.h[1], o.h[2]);
  hMir(g, () => hP(g, "M34 186q26 4 24 34q-1 22 -18 24z", BP(), B0)); hLegs(g, o, false, s); hP(g, H_BODY, V, o.v[2]);
  hP(g, "M108 182h24l-4 66h-16z", "#fffaf0"); hMir(g, () => { hP(g, "M12 184L8 248", null, o.v[2], 3); hP(g, "M16 228h22v14q-11 4 -22 2z", o.v[1], o.v[2], 3); });
  hP(g, "M92 184Q120 200 148 184L150 193Q134 203 126 204L130 216L120 209L110 216L114 204Q104 203 90 193Z", o.acc, o.acc2, 3.5);
  hMir(g, () => hP(g, H_ARM, V, o.v[2])); hCam(g, 120, 214); hHand(g, 89, 231); hHand(g, 151, 231);
  hFace(g, o); hBangs(g, o); hHat(g, o, dir);
}

// ── 동물 옷: f=[밝은 털, 짙은 털, 테두리, 배]. ear 귀 하나(귀뿌리가 0,0, 위로 자람), at=[가운데에서 옆으로, 높이, 기울기], tail 꼬리(0,0에서 오른쪽 위로),
// top 머리 위 장식(이마 가운데 위가 0,0), spots(g, b: 1 몸·0 머리) 무늬, back 몸 뒤(날개·등딱지), eyes 모자에 붙은 눈, mark 이마 무늬
const hDots = (a, c, rx, ry) => (g, b) => { for (const [x, y] of a[b]) hE(g, x, y, rx, ry, c, 0, 0, (x % 7) * 0.3); };
const H_SP = [[[60, 72], [46, 112], [180, 72], [194, 112], [56, 158], [186, 158], [88, 54], [152, 54], [70, 100], [170, 100]], [[84, 206], [92, 244], [156, 206], [150, 246], [80, 230], [162, 232]]];
const hRound = (a, b, c, r = 22) => (g, d) => { hE(g, 0, -10, r, r, a, c); if (d !== "up") hE(g, 0, -9, r * 0.56, r * 0.56, b); };
const hBeak = (c, s, long) => (g) => { hP(g, long ? "M-13 -2Q0 -12 13 -2Q13 14 3 26Q-6 22 -5 14Q-13 10 -13 -2Z" : "M-13 2Q0 -8 13 2Q8 16 0 22Q-8 16 -13 2Z", c, s, 3.5); };
const SUITS = {
  "삵": { dots: true, f: ["#e9c08a", "#cf9a5c", "#7c5228", "#fff1da"], at: [58, 66, 0.2], ear: (g, d) => { hP(g, "M-24 8Q-20 -44 0 -56Q22 -40 24 8Z", "#d8a468", "#7c5228"); if (d !== "up") hP(g, "M-13 0Q-10 -30 0 -40Q11 -28 13 0Z", "#ffcdb8"); }, spots: hDots(H_SP, "#8a5a2c", 7, 5),
    mark: (g) => { for (const k of [-1, 0, 1]) hP(g, `M${k * 15} -6q${k * 2} 10 ${k} 19`, null, "#7c5228", 6); }, tail: (g) => { hP(g, "M0 0q44 4 40 -38q12 -2 16 8q2 48 -56 46z", "#cf9a5c", "#7c5228"); hP(g, "M39 -32q8 -10 17 1v8q-10 -4 -17 -2z", "#7c5228"); } },
  "너구리": { f: ["#b5a08a", "#8f7862", "#4e3d30", "#efe2d0"], at: [56, 58, 0.5], ear: hRound("#6b5848", "#e8d6c2", "#4e3d30", 19), spots: (g, b) => { if (!b) { for (const x of [52, 188]) hE(g, x, 122, 20, 30, "#5d4a3c", 0); } },
    mark: (g) => { for (const k of [-1, 1]) hP(g, `M${k * 8} 12Q${k * 24} -6 ${k * 44} 12`, null, "#f7ecdc", 8); hP(g, "M0 -10v22", null, "#5d4a3c", 9); }, tail: (g) => { hP(g, "M-4 4Q10 -34 42 -40Q70 -38 62 -8Q44 18 -4 14Z", "#8f7862", "#4e3d30"); hP(g, "M40 -40Q72 -40 62 -8Q44 -14 40 -40Z", "#4e3d30"); } },
  "뻐꾸기": { f: ["#b3c0cc", "#8799a9", "#46566a", "#f6f4ee"], spots: (g, b) => { if (b) for (const y of [210, 222, 234]) hP(g, `M96 ${y}q24 8 48 0`, null, "#8a94a0", 4); }, eyes: ["#ffcf4a", "#2b2420"], top: (g) => { for (const r of [-0.5, 0, 0.5]) hAt(g, 0, 2, () => hP(g, "M-5 0Q-6 -22 0 -28Q7 -20 5 0Z", "#9fb0be", "#46566a", 3.5), r); }, mark: hBeak("#ffc23d", "#8a5a14"),
    tail: (g) => { for (const r of [0.5, 0.15, -0.2]) hAt(g, 0, 0, () => hP(g, "M0 -8L56 -12Q64 -2 56 8L0 8Z", "#6c7f92", "#46566a"), r); hE(g, 50, 2, 4, 4, "#fff"); }, wing: ["#7e91a3", "#46566a"] },
  "연어": { dots: true, f: ["#a9c6d8", "#7ea3bb", "#3e5d76", "#ffd5cf"], spots: (g, b) => { hDots(H_SP, "#5d8199", 4.5, 4)(g, b); if (!b) for (const x of [44, 196]) hP(g, `M${x} 100q4 40 ${x < 99 ? 10 : -10} 70`, null, "#ff9f98", 12); }, eyes: ["#fff", "#2b2420"],
    top: (g) => hP(g, "M-22 6Q-20 -26 14 -36Q8 -14 24 4Q0 -4 -22 6Z", "#ff9f98", "#3e5d76"), at: [82, 118, 1.35], ear: (g) => { hP(g, "M-14 4Q-22 -26 -2 -40Q18 -26 14 4Z", "#ff9f98", "#3e5d76"); hP(g, "M-4 -4v-22M5 -4v-18", null, "#c9625c", 3); }, tail: (g) => { hP(g, "M-4 8Q22 4 34 -8L62 -36Q62 -8 54 2Q66 14 62 34Q44 24 34 14Q18 20 -4 14Z", "#ff9f98", "#3e5d76"); } },
  "개구리": { f: ["#a6dd78", "#6fb84e", "#38702e", "#f4fbd8"], at: [72, 62, 0], ear: (g, k) => { hE(g, 0, -12, 25, 25, "#8fce64", "#38702e"); if (k === "up") return; hE(g, 0, -13, 15, 16, "#fff", "#38702e", 3); hE(g, -1, -12, 8, 10, "#2b2420"); hE(g, -4, -16, 3, 3.5, "#fff"); }, spots: hDots([[[58, 100], [184, 96], [52, 150], [190, 146], [120, 60]], []], "#5ca23e", 8, 6), mark: (g) => hP(g, "M-24 6q24 11 48 0", null, "#38702e", 4) },
  "나비": { f: ["#ffe07a", "#f7bd3c", "#5a4118", "#fff6d2"], spots: (g, b) => { if (!b) hMir(g, () => hP(g, "M34 42Q58 70 62 106M54 60Q74 84 76 120", null, "#3b2f22", 5)); else for (const y of [208, 224, 240]) hP(g, `M70 ${y}q50 12 100 0`, null, "#3b2f22", 5); },
    top: (g) => { for (const k of [-1, 1]) { hP(g, `M${k * 12} 2Q${k * 16} -34 ${k * 38} -42`, null, "#3b2f22", 5); hE(g, k * 40, -43, 7, 7, "#3b2f22"); } },
    back: (g, dir) => { const w = () => { hP(g, "M10 214Q30 138 96 156Q122 176 100 216Q70 240 10 232Z", "#ffd95a", "#3b2f22", 5); hP(g, "M14 228Q76 224 88 250Q88 284 58 284Q24 274 12 240Z", "#ffc53a", "#3b2f22", 5); hP(g, "M22 212Q54 190 92 176M26 220Q60 210 98 206M28 238Q52 246 66 268", null, "#3b2f22", 4.5); hE(g, 72, 264, 6, 6, "#4a8fd8"); hE(g, 56, 272, 5, 5, "#f0704a"); }; if (dir === "side") hAt(g, 128, 0, w, 0, 0.82); else hMir(g, w); } },
  "산양": { f: ["#b09e8c", "#8d7b6a", "#4d4036", "#f2e8da"], at: [74, 92, 1.15], ear: (g, d) => { hP(g, "M-13 6Q-20 -26 0 -44Q20 -26 13 6Z", "#9b8877", "#4d4036"); if (d !== "up") hP(g, "M-5 0Q-8 -18 0 -30Q9 -18 5 0Z", "#f2d3c2"); }, top: (g) => { for (const k of [-1, 1]) { hP(g, `M${k * 14} 6Q${k * 12} -34 ${k * 44} -48Q${k * 34} -22 ${k * 36} 4Z`, "#6a6058", "#332b26"); hP(g, `M${k * 17} -8q${k * 10} -4 ${k * 18} 0M${k * 20} -22q${k * 8} -4 ${k * 14} 0`, null, "#332b26", 3); } },
    mark: (g) => { for (const x of [-10, 0, 10]) hP(g, `M${x} -4q-3 10 0 18`, null, "#6b5a4b", 5); }, tail: (g) => hP(g, "M-4 4Q8 -22 30 -24Q34 -4 18 8Z", "#8d7b6a", "#4d4036") },
  "눈표범": { dots: true, f: ["#f1efe9", "#cfcac1", "#6a655f", "#ffffff"], at: [58, 60, 0.45], ear: hRound("#dcd7cd", "#ffd8cf", "#6a655f", 20), spots: (g, b) => { for (const [x, y] of H_SP[b]) hE(g, x, y, 6.5, 5.5, "#cfc6b8", "#6f6a66", 4); }, mark: (g) => { for (const [x, y] of [[-16, -2], [16, -2], [0, 2], [-8, 12], [8, 12]]) hE(g, x, y, 3.5, 4.5, "#6f6a66"); },
    tail: (g) => { hP(g, "M0 -6Q44 -4 36 -50Q50 -70 66 -50Q74 20 0 14Z", "#e4e0d8", "#6a655f"); for (const [x, y] of [[26, 2], [46, -10], [52, -32]]) hE(g, x, y, 6, 5, "#6f6a66"); hP(g, "M36 -50Q50 -70 66 -50L66 -44Q50 -54 37 -42Z", "#6a655f"); } },
  "코끼리": { f: ["#c6ccd6", "#9ea6b4", "#59616f", "#eef0f4"], at: [70, 120, 1.25], ear: (g, d) => { hP(g, "M-34 10Q-52 -34 -16 -58Q22 -68 42 -34Q50 0 26 12Z", "#b3bac6", "#59616f"); if (d !== "up") hP(g, "M-20 4Q-32 -26 -8 -42Q16 -48 28 -26Q32 -4 16 6Z", "#f5c3c0"); }, front: true, top: (g) => { hP(g, "M-15 18Q-18 -12 -6 -26Q10 -42 30 -30Q36 -22 30 -16Q16 -24 10 -12Q8 2 14 18Z", "#b3bac6", "#59616f"); hP(g, "M-11 4q10 4 20 0M-9 -10q8 4 16 2", null, "#7b8493", 3); }, tail: (g) => { hP(g, "M0 4Q24 2 34 -20", null, "#59616f", 8); hP(g, "M28 -18l14 -14l2 20z", "#59616f", "#59616f"); } },
  "독수리": { f: ["#7d6a5e", "#574840", "#2e2520", "#e9d9c6"], spots: (g, b) => { if (b) for (const [x, y] of [[84, 214], [156, 214], [92, 236], [148, 236]]) hP(g, `M${x - 7} ${y}q7 9 14 0`, null, "#2e2520", 3.5); }, eyes: ["#fff", "#2b2420"], mark: hBeak("#8d93a0", "#3a3d46", true), ruff: "#b79c82", wing: ["#4a3c34", "#2e2520"],
    tail: (g) => { for (const r of [0.6, 0.25, -0.1]) hAt(g, 0, 0, () => hP(g, "M0 -8L50 -12Q60 -2 50 8L0 8Z", "#574840", "#2e2520"), r); }, top: (g) => { for (const x of [-8, 0, 8]) hP(g, `M${x} 4q${x * 0.4} -10 ${x * 0.8} -16`, null, "#5a4a40", 5); } },
  "코알라": { f: ["#c3c8d0", "#9da4af", "#565d69", "#ffffff"], at: [70, 74, 0.7], ear: (g, d) => { hP(g, "M-30 8Q-42 -14 -30 -24Q-30 -42 -12 -42Q0 -56 14 -44Q32 -42 32 -24Q44 -10 30 8Z", "#b3b9c4", "#565d69"); if (d !== "up") hP(g, "M-16 2Q-24 -12 -14 -20Q-8 -32 2 -28Q16 -30 18 -16Q24 -6 16 2Z", "#fff"); }, mark: (g) => { hE(g, 0, 8, 10, 13, "#3b3f4a", "#2b2e36", 3); hE(g, -3, 2, 3, 3.5, "#8b92a2"); } },
  "거북": { f: ["#c2d07a", "#93a852", "#4d5c26", "#fbf6d4"], spots: (g, b) => { if (!b) hMir(g, () => hP(g, "M44 60Q64 84 66 116M60 80Q74 104 74 136", null, "#f2e68c", 6)); }, eyes: ["#fff", "#2b2420"], mark: (g) => hP(g, "M-18 8q18 8 36 0", null, "#4d5c26", 3.5),
    back: (g, dir) => { const c = "#9a6b42", s = "#573819"; if (dir === "side") { hP(g, "M138 180Q196 180 200 220Q198 250 140 250Z", c, s); hP(g, "M150 196l22 4l6 20l-14 14l-20 -4M178 220l20 -2", null, s, 3.5); } else hE(g, 120, 218, 70, 46, c, s, 5); }, over: (g) => { hE(g, 120, 216, 56, 42, "#a87748", "#573819", 5); hP(g, "M104 198h32l12 20l-12 20h-32l-12 -20zM104 198l-12 -14M136 198l12 -14M148 218h26M92 218h-26M104 238l-10 14M136 238l10 14", "#bd8a55", "#573819", 4); }, tail: (g) => hP(g, "M-2 -4Q22 -6 30 6Q14 14 -2 10Z", "#93a852", "#4d5c26") },
  "이구아나": { dots: true, f: ["#8f9aa8", "#677282", "#333c49", "#dfe6e2"], spots: hDots(H_SP, "#525d6c", 6, 5), eyes: ["#ffcf6a", "#2b2420"], crest: ["#ff9c6a", "#9c4420"], mark: (g) => { for (const k of [-1, 1]) hE(g, k * 8, 8, 2.5, 3.5, "#333c49"); }, tail: (g) => { hP(g, "M0 -10Q44 -4 66 -40Q70 -46 72 -38Q68 16 0 14Z", "#677282", "#333c49"); hP(g, "M22 -8l6 -13l8 8l8 -12l4 10l10 -12l2 12", "#ff9c6a", "#9c4420", 3); } },
  "상괭이": { f: ["#c9d8e6", "#9db4ca", "#4f6a85", "#ffffff"], eyes: ["smile", "#2f4357"], at: [82, 128, 1.75], ear: (g) => hP(g, "M-15 4Q-20 -30 4 -46Q20 -22 13 4Z", "#a9bfd3", "#4f6a85"), mark: (g) => { hE(g, 0, -6, 6, 3, "#4f6a85"); hP(g, "M-18 8q18 11 36 0", null, "#4f6a85", 3.5); }, tail: (g) => hP(g, "M-4 -6Q26 -4 36 -24Q22 -44 34 -54Q50 -50 52 -36Q66 -44 78 -30Q74 -16 54 -18Q42 16 -4 14Z", "#9db4ca", "#4f6a85") },
  "오랑우탄": { f: ["#e58a52", "#c4602c", "#73300f", "#f6cfa8"], at: [78, 110, 1.3], ear: hRound("#d9a077", "#f2c6a2", "#73300f", 15), spots: (g, b) => { g.globalAlpha = 0.55; for (const [x, y] of H_SP[b]) hP(g, `M${x - 5} ${y - 10}q8 10 4 20M${x + 5} ${y - 8}q6 8 2 16`, null, "#9c4518", 4); g.globalAlpha = 1; }, top: (g) => hP(g, "M-30 10Q-30 -10 -20 -20Q-14 -10 -10 -12Q-8 -28 2 -34Q4 -20 10 -14Q16 -22 24 -22Q24 -4 32 10Z", "#d8743c", "#73300f"), fuzzy: true },
  // 알락하늘소: 검게 그리면 바퀴벌레 같아 보여서(2026-12-15 선생님) 밝은 파랑에 큰 흰 점, 위로 뻗은 마디 더듬이로
  "하늘소": { dots: true, f: ["#7fb6e6", "#4a86c5", "#234a7c", "#fff6dc"], spots: (g, b) => { const a = b ? [[86, 204, 7], [154, 204, 7], [80, 236, 8], [160, 236, 8]] : [[62, 74, 10], [178, 74, 10], [47, 112, 8], [193, 112, 8], [54, 156, 9], [186, 156, 9], [96, 54, 7], [144, 54, 7]]; for (const [x, y, r] of a) hE(g, x, y, r, r * 0.9, "#fff"); },
    mark: (g) => { for (const k of [-1, 1]) hP(g, `M${k * 3} 8q${k * 2} -12 ${k * 14} -12q${k * 2} 12 ${k * -14} 12z`, "#ffcf4a", "#234a7c", 3); },
    top: (g) => { for (const k of [-1, 1]) { const p = [[14, 2], [24, -14], [38, -27], [55, -37], [74, -43], [94, -44]]; for (let i = 0; i < 5; i++) { const [x, y] = p[i], [u, v] = p[i + 1], w = 11 - i; g.lineWidth = w + 5; g.strokeStyle = "#234a7c"; g.beginPath(); g.moveTo(k * x, y); g.lineTo(k * u, v); g.stroke(); } for (let i = 0; i < 5; i++) { const [x, y] = p[i], [u, v] = p[i + 1]; g.lineWidth = 11 - i; g.strokeStyle = i % 2 ? "#fff" : "#4a86c5"; g.beginPath(); g.moveTo(k * x, y); g.lineTo(k * u, v); g.stroke(); } hE(g, k * 95, -44, 8, 8, "#ffcf4a", "#234a7c", 3); } },
    back: (g, dir) => { if (dir === "side") hP(g, "M132 180Q186 186 190 250Q168 272 140 254Z", "#4a86c5", "#234a7c"); else hMir(g, () => hP(g, "M6 182Q62 184 66 236Q58 268 20 264Z", "#4a86c5", "#234a7c")); if (dir === "side") hE(g, 168, 222, 8, 8, "#fff"); else hMir(g, () => hE(g, 54, 236, 6, 7, "#fff")); },
    over: (g) => { hMir(g, () => { hP(g, "M0 186Q52 180 58 230Q50 262 4 264L0 262Z", hG(g, 184, 264, "#6ba5da", "#4a86c5"), "#234a7c"); hE(g, 28, 206, 8, 7, "#fff"); hE(g, 42, 230, 7, 7, "#fff"); hE(g, 20, 240, 8, 7, "#fff"); }); } },
};
const H_HOOD = "M40 130C34 74 70 40 120 40C170 40 206 74 200 130C200 172 164 196 120 196C76 196 40 172 40 130Z";
function hFuzz(g, F) { g.save(); g.strokeStyle = F[2]; g.lineWidth = 4; for (let i = 0; i < 22; i++) { const a = i / 22 * Math.PI * 2, x = 120 + Math.cos(a) * 78, y = 118 + Math.sin(a) * 76; hAt(g, x, y, () => hP(g, "M-14 4Q-6 -5 5 -9Q7 -2 14 4Z", F[1], F[2]), a + Math.PI / 2); } g.restore(); }
function heroSuit(g, o, dir, s) {
  const S = o.suit, F = S.f, side = dir === "side", up = dir === "up", fur = () => hG(g, 180, 252, F[0], F[1]);
  const lo = Object.assign({}, o, { pt: F[1], pt2: F[2] }), B = side ? H_BODYS : "M84 184Q120 172 156 184Q172 216 168 248Q120 262 72 248Q68 216 84 184Z";
  const ears = (a) => { if (!S.ear) return; const [x, y, r] = S.at; if (!side) { hMir(g, () => hAt(g, x, y, () => S.ear(g, dir), r)); return; } const low = y > 85; if (a === "far" && !low) hAt(g, 88, y - 4, () => S.ear(g, "up"), -r * 0.4, 0.8); if (a === "near") low ? hAt(g, 166, y + 8, () => S.ear(g, dir), r, 0.95, 0.95) : hAt(g, 146, y - 6, () => S.ear(g, dir), r * 0.5, 0.9); };
  const eyes = () => { if (!S.eyes || up) return; for (const [x, y] of side ? [[92, 58]] : [[82, 60], [158, 60]]) { if (S.eyes[0] === "smile") { hP(g, `M${x - 9} ${y + 3}q9 -11 18 0`, null, S.eyes[1], 5); continue; } hE(g, x, y, 10, 10.5, S.eyes[0], F[2], 3.5); hE(g, x + (side ? -2 : 0), y, 5, 6.5, S.eyes[1]); hE(g, x - 2, y - 3, 2, 2.2, "#fff"); } };
  const crest = () => { if (S.crest) hP(g, side ? "M74 54l4 -26l18 10l8 -26l18 12l14 -20l12 20l20 -8l2 22l22 4l-4 20l16 14l-14 14z" : "M92 46l2 -24l14 8l12 -24l12 24l14 -8l2 24z", S.crest[0], S.crest[1]); };
  if (S.back && !up) S.back(g, dir);
  if (!up && o.girl) { const lock = () => hP(g, "M44 160q18 22 10 56q-14 8 -24 -2q6 -24 -4 -44z", hG(g, 160, 216, o.h[0], o.h[1]), o.h[2]); if (side) hAt(g, 128, 4, lock, 0, -1); else hMir(g, lock); }
  if (S.tail && !up) hAt(g, side ? 148 : 160, 240, () => S.tail(g));
  hLegs(g, lo, side, s); hP(g, B, fur(), F[2]);
  if (!up) { if (side) hClip(g, B, () => hE(g, 86, 226, 22, 30, F[3])); else hE(g, 120, 226, 29, 27, F[3]); }
  if (S.spots && !(side && S.ruff)) hClip(g, B, () => S.spots(g, 1));
  const W = S.wing, arm = () => { if (W) hP(g, "M33 188Q62 204 52 240Q40 246 34 236Q26 232 28 220Q32 206 27 198Z", W[0], W[1]); else hP(g, "M35 190q18 10 14 32q-4 12 -17 9q-7 -4 -3 -12q3 -8 -2 -16z", fur(), F[2]); };
  if (side) { hCam(g, 82, 212, true); hP(g, H_ARMS, W ? W[0] : fur(), W ? W[1] : F[2]); hHand(g, 92, 234, F[0], F[2]); }
  else { hMir(g, arm); if (!up) { hCam(g, 120, 214); hHand(g, 89, 231, F[0], F[2]); hHand(g, 151, 231, F[0], F[2]); } }
  if (up) { if (S.over) S.over(g); if (S.back && !S.over) { S.back(g, dir); hP(g, "M112 186h16v66h-16z", F[1], F[2]); } if (S.tail) hAt(g, 122, 238, () => S.tail(g), 0, 0.9, 0.9); }
  const ruff = () => { if (S.ruff) for (let i = -3; i <= 3; i++) hE(g, 120 + i * 17, 190 - Math.abs(i) * 3, 14, 12, S.ruff, F[2], 3.5); };
  ruff(); crest(); if (S.top) hAt(g, side ? 108 : 120, 42, () => S.top(g, dir), 0, side ? 0.85 : 1); if (!S.front) ears("far"); if (!S.front && !side) ears(); if (S.front && !side) ears();
  if (S.fuzzy) hFuzz(g, F);
  hP(g, H_HOOD, hG(g, 42, 196, F[0], F[1]), F[2]); if (S.spots) hClip(g, H_HOOD, () => S.spots(g, 0));
  if (up) { if (S.dots) hAt(g, 120, 118, () => { g.translate(-120, -118); S.spots(g, 0); }, 0, 0.5, 0.55); if (S.crest) hP(g, "M120 44l12 16l-12 8l12 14l-12 8l12 14l-12 8l12 14l-12 8l12 14l-12 10l-12 -10l12 -14z", S.crest[0], S.crest[1], 3); return; }
  if (side) {
    g.save(); g.beginPath(); g.ellipse(84, 134, 54, 58, 0, 0, 7); g.clip(); hP(g, H_HOOD, F[3], F[2], 5); hAt(g, 92, 137, () => { g.translate(-112, -130); hFace(g, o, true); hBangs(g, o, true); }, 0, 0.86, 0.88); g.restore();
    g.strokeStyle = F[2]; g.lineWidth = 4; g.beginPath(); g.ellipse(84, 134, 54, 58, 0, -2.05, 1.75); g.stroke();
    ears("near"); eyes(); if (S.mark) hAt(g, 70, 58, () => S.mark(g), -0.5, 0.62, 0.9); return;
  }
  hAt(g, 120, 130, () => { g.translate(-120, -124); hE(g, 120, 126, 73, 62, F[3], F[2], 3.5); hFace(g, o); hBangs(g, o); }, 0, 0.88, 0.9);
  eyes(); if (S.mark) hAt(g, 120, 54, () => S.mark(g));
}

const HERO_CACHE = new Map();
function heroFrames(cfg) { // → { down, side, up } 걷기 그림 4장씩
  const key = [cfg.look, cfg.hat, cfg.vest, cfg.hair, cfg.ani || ""].join(); let out = HERO_CACHE.get(key); if (out) return out;
  const hat = HERO_OPTS.hat[cfg.hat], vest = HERO_OPTS.vest[cfg.vest], hair = HERO_OPTS.hair[cfg.hair], girl = cfg.look === "g";
  const o = { girl, suit: SUITS[cfg.ani] || null, eye: girl ? ["#2c3a24", "#4f8a4a", "#a5d97c"] : ["#3a2018", "#8a5230", "#d99a5c"],
    t: [hMix(hat[1], "#ffffff", 0.35), hat[1], hMix(hat[2], "#3a2410", 0.3)], v: [hMix(vest[1], "#ffffff", 0.3), vest[1], hMix(vest[2], "#101820", 0.35)], h: [hMix(hair[1], "#ffffff", 0.16), hair[1], hMix(hair[2], "#140a06", 0.35), hMix(hair[1], "#ffd9b8", 0.5)],
    acc: girl ? "#ff8fa8" : "#ff8a5c", acc2: girl ? "#c04f70" : "#b8502c", pt: girl ? "#8a7ab8" : "#b98a56", pt2: girl ? "#5c4e88" : "#7a5630", bt: ["#c98a52", "#99602f", "#5f3a1c"] };
  out = {};
  for (const dir of ["down", "side", "up"]) out[dir] = [0, 1, 0, -1].map((s, i) => {
    if (i === 2) return null; const c = document.createElement("canvas"); c.width = HERO_W * HERO_K; c.height = HERO_H * HERO_K;
    const g = c.getContext("2d"); g.scale(HERO_K, HERO_K); c.sc = 1 / (10 * HERO_K); g.translate(20, 26); g.lineCap = g.lineJoin = "round"; (o.suit ? heroSuit : heroTeam)(g, o, dir, s); return c;
  });
  for (const d in out) out[d][2] = out[d][0];
  if (HERO_CACHE.size > 5) { const k = HERO_CACHE.keys().next().value; for (const d of Object.values(HERO_CACHE.get(k))) for (const c of d) c.width = c.height = 0; HERO_CACHE.delete(k); } // 꾸미기에서 색을 여러 번 바꿔도 메모리를 쓰지 않게
  HERO_CACHE.set(key, out); return out;
}

// ── 안내 친구와 반짝이 박사(물총새). 원점은 발끝, 1 = 게임 1픽셀
const H_OL = "#3b2c26";
function shp(g, d, fill, lw = 0.7, st = H_OL) { hP(g, d, fill, lw ? st : null, lw); }
function elp(g, x, y, rx, ry, fill, lw = 0, rot = 0) { hE(g, x, y, rx, ry, fill, lw ? H_OL : null, lw, rot); }
const hbEye=(g,x,y,r=.9)=>{elp(g,x,y,r,r*1.2,"#2b211c");elp(g,x-r*.3,y-r*.4,r*.38,r*.42,"#fff");},hbChk=(g,x,y)=>elp(g,x,y,1,.6,"rgba(240,110,100,.5)"),hbSmile=(g,x,y,r=.9)=>{g.strokeStyle="#5a3426";g.lineWidth=.5;g.beginPath();g.arc(x,y,r,.3,2.84);g.stroke();};
const hbFly=w=>g=>{for(const k of [-1,1]){g.save();g.scale(k*w,1);shp(g,"M.6 -6 q2 -7.4 6.6 -6.2 q2.6 2.4 .2 6 q-3 2 -6.8 1.4z","#ffdf52",.6);shp(g,"M.6 -5 q5 -.6 5.4 2 q-.6 3.4 -3.4 2.6 q-2 -1.4 -2 -4.6z","#ffc62e",.6);elp(g,5.2,-9,1,1.2,"#f09a1a");g.restore();}
  elp(g,0,-5,1.2,3.6,"#6a4c30",.5);elp(g,0,-9,2,1.9,"#7c5a3a",.5);hbEye(g,-.8,-9,.5);hbEye(g,.8,-9,.5);g.strokeStyle=H_OL;g.lineWidth=.5;for(const k of [-1,1]){g.beginPath();g.moveTo(k*.7,-10.6);g.quadraticCurveTo(k*1.2,-12.6,k*2.6,-12.8);g.stroke();}};
const hbFrog=j=>g=>{for(const k of [-1,1])elp(g,k*5,-1.4-j*.4,2.4,1.5,"#8f7d3c",.6);shp(g,"M-6.4 -4.6 q-.2 -5.6 6.4 -5.8 q6.6 .2 6.4 5.8 q-.6 4 -6.4 4 q-5.8 0 -6.4 -4z","#b9a558");elp(g,0,-2.7,4.4,2,"#efe5bd");for(const k of [-1,1]){elp(g,k*3.4,-9.6,2,2,"#b9a558",.6);elp(g,k*3.4,-9.7,1.35,1.45,"#fff");hbEye(g,k*3.3,-9.6,.8);hbChk(g,k*4.4,-5.4);elp(g,k*1.6,-8.4,.6,.5,"#8f7d3c");}hbSmile(g,0,-6.4,1.6);};
const hbSqui=j=>g=>{shp(g,"M2 -1.4 q7.4 .6 6.4 -6.6 q-.4 -5.6 -4.8 -5 q-3.2 1.2 -1.4 4.6 q1.6 3.4 -1.6 5z","#b5702f");g.strokeStyle="#e8bd80";g.lineWidth=.8;g.beginPath();g.moveTo(3.6,-2.6);g.quadraticCurveTo(7.4,-4,6,-10.4);g.stroke();elp(g,.6,-3.8,3.6,3.5,"#cf8743",.6);elp(g,-.4,-3.2,2.2,2.6,"#fbe7c4");for(const k of [-1,1])elp(g,-1.4+k*2.6,-12,1.1,1.5,"#cf8743",.55);elp(g,-1.4,-8.8,4.2,3.6,"#cf8743",.6);g.strokeStyle="#5f3a1c";g.lineWidth=.7;for(const x of [-2.2,-1.4,-.6]){g.beginPath();g.moveTo(x,-12.1);g.lineTo(x*.9,-10.4);g.stroke();}elp(g,-2,-7.4,2.5,1.6,"#fbe7c4");hbEye(g,-3.4,-9,.75);hbEye(g,.3,-9,.75);elp(g,-2,-8,.5,.4,"#4a2c1a");hbChk(g,.9,-7.5);for(const x of [-1.6,1.8])elp(g,x,-.8-j*.6,1.5,.8,"#b5702f",.5);};
const hbTit=j=>g=>{shp(g,"M3.6 -4 l6 -1.6 l-.6 2.6 l-5 1z","#566779");elp(g,0,-4.4,5,4.2,"#f6f4ea",.6);shp(g,"M0 -7.6 q5.6 .2 5.2 3.8 q-2.4 2 -5 .4z","#8395a7",.5);elp(g,-1.4,-9,3.7,3.4,"#26282e",.6);elp(g,-2,-7.9,1.9,1.5,"#fff");elp(g,1.4,-7.6,1.4,.9,"#a8b65c");elp(g,-2.7,-9.5,.95,1.1,"#fff");hbEye(g,-2.7,-9.4,.7);shp(g,"M-4.8 -9 l-2 .9 l2 .7z","#4a4a50",.4);g.strokeStyle="#26282e";g.lineWidth=1.2;g.beginPath();g.moveTo(-1.6,-5.8);g.lineTo(-1.4,-1.4);g.stroke();g.lineWidth=.7;g.strokeStyle="#6a5a50";for(const x of [-.8,1.4]){g.beginPath();g.moveTo(x,-.6);g.lineTo(x,.4+j*-.4);g.stroke();}};
function buddyPic(f) { const c = document.createElement("canvas"), g = c.getContext("2d"); c.width = 160; c.height = 128; c.sc = 1 / 8; g.scale(8, 8); g.translate(10, 15); g.lineJoin = g.lineCap = "round"; f(g); return c; }
const BUDDY_PICS = { "봄": [hbFly(1), hbFly(0.6)], "여름": [hbFrog(0), hbFrog(1)], "가을": [hbSqui(0), hbSqui(1)], "겨울": [hbTit(0), hbTit(1)] };
function tutBird(c) { const g = c.getContext("2d"); c.width = c.height = 228; g.scale(9.5, 9.5); g.translate(12, 13); g.lineJoin = "round"; shp(g,"M-7 11 q-1 -9 7 -9.4 q8 .4 7 9.4z","#f08a3c",.6);shp(g,"M2 2.4 q6.4 1 5.6 8.6 l-3 0 q-.4 -5 -2.6 -8.6z","#2b86c9",.5);elp(g,0,-2.4,6.6,6,"#3a9ad9",.6);elp(g,-.4,.8,3.6,2.2,"#fff");elp(g,3.8,-.8,2,1.6,"#f08a3c");for(const [x,y] of [[-2,-6.6],[1,-7],[3.6,-5.4]])elp(g,x,y,.55,.5,"#a9defa");shp(g,"M-1.6 -1.2 l-8 2.2 l8 1.4z","#454a55",.5);hbEye(g,.6,-2.6,1.4);g.strokeStyle="#6a4a26";g.lineWidth=.6;g.beginPath();g.arc(.6,-2.5,2.4,0,7);g.stroke();shp(g,"M-6.4 -7 L0 -10.4 L6.6 -7 L0 -4.6z","#33415e",.5);g.beginPath();g.moveTo(5,-7);g.lineTo(6,-3.6);g.strokeStyle="#ffcf4a";g.lineWidth=.8;g.stroke();; }
