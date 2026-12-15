// ───────── 배움 더하기(2026-12-15 선생님 '전부 해줘'): 내가 찍은 사진 · 눈으로 푸는 질문 · 먹이 잇기 · 탐험 일지 · 주제 수업 · 쉬운 탐험 ─────────
let snapClean = false; // true인 동안 render는 테두리·화살표·말풍선 없이 그린다(내 사진 찍기용)

// ── 1. 내가 찍은 사진: 찰칵 순간의 게임 화면을 잘라 이 기기 IndexedDB에만 저장(종마다 가장 잘 찍은 한 장) ──
const ALBUM_MEM = {};
function adb() {
  if (!adb.p) adb.p = new Promise((res, rej) => { const r = indexedDB.open("ilsan-eco-album", 1); r.onupgradeneeded = () => r.result.createObjectStore("p"); r.onsuccess = () => res(r.result); r.onerror = () => rej(r.error); });
  return adb.p.catch((e) => { adb.p = null; throw e; });
}
function adbDo(mode, f) { return adb().then((db) => new Promise((res, rej) => { const tx = db.transaction("p", mode), q = f(tx.objectStore("p")); tx.oncomplete = () => res(q && "result" in q ? q.result : undefined); tx.onerror = () => rej(tx.error); })); }
const albumKey = (id) => profile + "|" + id;
function albumGet(id) { const k = albumKey(id); return ALBUM_MEM[k] ? Promise.resolve(ALBUM_MEM[k]) : adbDo("readonly", (st) => st.get(k)).catch(() => null); }
function albumAll() {
  const who = profile; return adbDo("readonly", (st) => st.getAll()).then((l) => {
    const m = {}; for (const r of l || []) if (r && r.who === who) m[r.id] = r;
    for (const [k, r] of Object.entries(ALBUM_MEM)) if (k.startsWith(who + "|")) m[r.id] = r;
    return Object.values(m).filter((r) => SPECIES.some((s) => s.id === r.id));
  }).catch(() => Object.values(ALBUM_MEM).filter((r) => r.who === who));
}
function albumPut(rec) {
  const k = albumKey(rec.id);
  albumGet(rec.id).then((old) => { if (old && old.stars > rec.stars) return; ALBUM_MEM[k] = rec; return adbDo("readwrite", (st) => st.put(rec, k)); }).catch(() => { ALBUM_MEM[k] = rec; });
}
function albumClear() { const who = profile; for (const k of Object.keys(ALBUM_MEM)) if (k.startsWith(who + "|")) delete ALBUM_MEM[k]; adbDo("readwrite", (st) => { const q = st.openCursor(); q.onsuccess = () => { const c = q.result; if (!c) return; if (c.value && c.value.who === who) c.delete(); c.continue(); }; }).catch(() => {}); }
function albumSnap(c, stars) {
  if (!profile || !cv.width || tut) return null;
  try {
    snapClean = true; render();
    const img = c.isTree ? spTreeImg(c.sp) : SPR[c.sp.id], sc = c.isTree ? 1 : c.sp.scale, w = img.width * sc, h = img.height * sc;
    const lift = c.airborne ? 10 : c.trunk ? 7 : c.perch ? 15 : 0, cx = (c.x - camX) * Z, cy = (c.y - lift - h / 2 - camY) * Z;
    let W = Math.max(w * 2.4, h * 3.2, 84) * Z, H = W * 0.75;
    if (W > cv.width) { W = cv.width; H = W * 0.75; } if (H > cv.height) { H = cv.height; W = H / 0.75; }
    const x0 = Math.max(0, Math.min(cv.width - W, cx - W / 2)), y0 = Math.max(0, Math.min(cv.height - H, cy - H / 2));
    const out = document.createElement("canvas"); out.width = 480; out.height = 360;
    const g = out.getContext("2d"); g.imageSmoothingEnabled = true; g.imageSmoothingQuality = "high"; g.drawImage(cv, x0, y0, W, H, 0, 0, 480, 360);
    g.strokeStyle = "rgba(255,255,255,.92)"; g.lineWidth = 5; g.lineCap = "round"; // 뷰파인더 모서리
    for (const [x, y, sx, sy] of [[18, 18, 1, 1], [462, 18, -1, 1], [18, 342, 1, -1], [462, 342, -1, -1]]) { g.beginPath(); g.moveTo(x, y + 30 * sy); g.lineTo(x, y); g.lineTo(x + 30 * sx, y); g.stroke(); }
    const rec = { id: c.sp.id, who: profile, t: Date.now(), m: save.month, z: ZONES[ZI].key, stars, img: out.toDataURL("image/jpeg", 0.82) };
    albumPut(rec); return rec;
  } catch (e) { return null; } finally { snapClean = false; }
}
const zoneName = (k) => { const z = ZONES.find((x) => x.key === k); return z ? z.label : ""; };
// 생물 카드 사진 자리: 진짜 사진 위에 '내 사진' 폴라로이드. 누르면 크게 ↔ 진짜 사진
function albumAttach(sp, holder, fresh) {
  if (!holder) return;
  const put = (rec) => {
    if (!rec || !holder.isConnected || rec.id !== sp.id) return;
    holder.querySelectorAll(".mine, .minebig").forEach((e) => e.remove());
    const big = document.createElement("div"); big.className = "minebig"; big.innerHTML = `<img src="${rec.img}" alt="내가 찍은 ${esc(sp.name)}"><span>내가 찍은 사진 · ${rec.m}월 ${esc(zoneName(rec.z))} ${"★".repeat(rec.stars)}</span>`;
    const b = document.createElement("button"); b.className = "mine"; b.setAttribute("aria-label", "내 사진과 진짜 사진 바꿔 보기");
    holder.append(big, b);
    const show = (mine) => {
      holder.classList.toggle("showmine", mine);
      const real = holder.querySelector(".pic img"), src = mine ? (real && real.src) : rec.img;
      b.innerHTML = (src ? `<img src="${src}" alt="">` : "") + `<span>${mine ? "진짜 사진" : "내 사진"}</span>`;
    };
    b.onclick = () => show(!holder.classList.contains("showmine"));
    holder.showReal = () => show(false);
    show(!!fresh);
  };
  if (fresh) put(fresh); else albumGet(sp.id).then(put);
}
function openAlbum(back) {
  albumAll().then((L) => {
    L.sort((a, b) => b.t - a.t);
    const sp = (id) => SPECIES.find((s) => s.id === id);
    openModal(`<h2>📷 내 사진첩</h2>
      <p class="dim">${L.length ? `내가 찍은 사진 <b>${L.length}</b>장 · 누르면 도감이 열려요` : "아직 사진이 없어요. 생물을 찍으면 여기에 모여요."}</p>
      <div class="album">${L.map((r) => `<button class="pola" data-id="${r.id}"><img src="${r.img}" alt=""><b>${esc(sp(r.id).name)}</b><small>${r.m}월 ${esc(zoneName(r.z))} ${"★".repeat(r.stars)}</small></button>`).join("")}</div>
      <div class="btnrow two"><button class="btn" data-back>뒤로</button><button class="btn primary" data-close>닫기</button></div>`);
    box.querySelectorAll("[data-id]").forEach((b) => b.onclick = () => openDex(+b.dataset.id));
    box.querySelector("[data-back]").onclick = () => (back || closeModal)();
    modalRe = () => openAlbum(back);
  });
}
// 창을 내리면 ✕가 질문 답을 가리지 않게 숨김(아래 '계속 탐험하기'로 닫을 수 있음)
box.addEventListener("scroll", () => { const x = box.querySelector(".mclose"); if (x) x.classList.toggle("away", box.scrollTop > 140 && !!box.querySelector(".spcard")); }, { passive: true });

// ── 2. 눈으로 푸는 질문: 사진을 봐야 답할 수 있게, 보기는 색·그림 카드 ──
function lqVis(v) {
  if (v == null) return "";
  if (typeof v === "number") return `<img src="stickers/${v}.webp" alt="" onerror="this.remove()">`;
  return `<i class="sw">${v.split(",").map((c) => `<i style="background:${c}"></i>`).join("")}</i>`;
}
function lqBlock(sp, holder) {
  const d = save.dex[sp.id]; if (!holder || !d) return;
  const { q, o } = sp.lq, ans = o[0][0];
  holder.classList.add("quiz", "lq"); holder.classList.toggle("done", !!d.obs);
  if (d.obs) { holder.innerHTML = `<b class="q">🔍 관찰 완료!</b><span class="dim">${esc(q)} → <b>${esc(ans)}</b></span>`; return; }
  const opts = o.map((x) => [x, rand()]).sort((a, b) => a[1] - b[1]).map((x) => x[0]), pic = opts.filter((x) => x[1] != null).length >= 2;
  holder.innerHTML = `<small class="qt">🔍 눈으로 관찰하기</small><b class="q">사진을 잘 봐요. ${esc(q)}</b><div class="lqo${pic ? " lqpic" : ""}">${opts.map(([t, v]) => `<button class="opt">${pic ? lqVis(v) : ""}<span>${esc(t)}</span></button>`).join("")}</div><div class="msg"></div>`;
  const msg = holder.querySelector(".msg"), bs = holder.querySelectorAll("button.opt");
  bs.forEach((b, i) => b.onclick = () => {
    if (opts[i][0] === ans) {
      SFX.correct(); missionAdd("obs"); if (!save.dex[sp.id]) return;
      b.classList.add("ok"); save.dex[sp.id].obs = true; persist(); updateHud(); missionCheck();
      msg.innerHTML = "<b>정답! 관찰 완료 🔍</b> 잘 봤어요.";
      { const card = holder.closest(".spcard"), s = card && card.querySelector(".says.later"), sb = card && card.querySelector("[data-says]"); if (s) s.classList.remove("later"); if (sb) sb.remove(); }
      bs.forEach((x) => x.disabled = true);
      setTimeout(() => lqBlock(sp, holder), 1600);
    } else {
      b.classList.add("no"); b.disabled = true; SFX.wrong();
      msg.innerHTML = "아쉬워요! <b>진짜 사진</b>을 다시 자세히 봐요.";
      const card = holder.closest(".spcard"), ph = card && card.querySelector(".ph");
      if (ph) { if (ph.showReal) ph.showReal(); ph.scrollIntoView({ block: "start", behavior: "smooth" }); }
    }
  });
}

// ── 3. 먹이 잇기: 누가 누구를 먹을까(먹히는 생물 → 먹는 생물). Claude 초안, 선생님 확인 전 ──
const FOOD = [[7, 17, 11], [62, 99, 63, 120], [5, 3, 25], [61, 51, 44, 36], [101, 48, 36], [73, 54, 55], [54, 104, 11], [14, 152, 11], [28, 2], [45, 41], [45, 142], [46, 41], [17, 12], [17, 20], [67, 103], [132, 39], [85, 117], [119, 146], [84, 151]];
const FOOD_EATS = new Set(FOOD.flatMap((ch) => ch.slice(1).map((id, i) => ch[i] + ">" + id)));
const FOOD_HUNT = [11, 12, 55, 44, 120, 146, 20, 105, 24]; // 식물을 먹지 않는 생물(식물 다음 칸의 틀린 보기)
const FOOD_PLANTEAT = [151, 51, 48, 99, 49, 50, 7, 14, 60, 68, 45, 62]; // 동물을 먹지 않는 생물·식물(동물 다음 칸의 틀린 보기)
function openFood(back, pick) {
  const spOf = (id) => SPECIES.find((s) => s.id === id), have = (id) => !!save.dex[id];
  const done = save.food || [];
  const order = FOOD.map((ch, i) => [i, ch.filter(have).length * 10 - (done.includes(i) ? 100 : 0) + rand()]).sort((a, b) => b[1] - a[1]);
  const ci = pick !== undefined ? pick : order[0][0], ch = FOOD[ci];
  let k = 1;
  const card = (id, cls = "") => { const s = spOf(id); return `<div class="fc ${cls}"><img src="stickers/${id}.webp" alt="" onerror="this.remove()"><b>${esc(s.name)}</b>${have(id) ? '<em>내가 찍음</em>' : ""}</div>`; };
  const draw = () => {
    const end = k >= ch.length, prev = spOf(ch[k - 1]);
    const row = ch.map((id, j) => j < k ? card(id, j === k - 1 && j > 0 ? "pop" : "") : j === k ? '<div class="fc q">?</div>' : "").filter(Boolean).join('<i class="arr">→</i>');
    let opts = "";
    if (!end) {
      const pool = (prev.cat === "식물" ? FOOD_HUNT : FOOD_PLANTEAT).filter((id) => !ch.includes(id) && !FOOD_EATS.has(prev.id + ">" + id) && spOf(id));
      const wrong = pool.map((id) => [id, rand()]).sort((a, b) => a[1] - b[1]).slice(0, 2).map((x) => x[0]);
      opts = [ch[k], ...wrong].map((id) => [id, rand()]).sort((a, b) => a[1] - b[1]).map((x) => `<button class="fo" data-f="${x[0]}">${card(x[0])}</button>`).join("");
    }
    const say = end ? ch.slice(1).reverse().map((id, j, a) => { const eat = spOf(id).name, food = spOf(ch[ch.length - 2 - j]).name; return `${esc(eat)}${josa(eat, "은", "는")} ${esc(food)}${josa(food, "을", "를")}`; }).join(", ") + " 먹어요." : "";
    openModal(`<h2>🍃 누가 누구를 먹을까?</h2>
      <p class="dim">화살표(→)는 '먹혀요'예요. 앞의 생물을 먹는 생물을 골라요.</p>
      <div class="chain">${row}</div>
      ${end ? `<div class="fsay"><b>다 이었어요! 🎉</b><p>${say}</p><p class="dim">한 생물이 사라지면 이 사슬의 다른 생물도 살기 어려워져요.</p></div>`
        : `<b class="fq">${esc(prev.name)}${josa(prev.name, "을", "를")} 먹는 생물은?</b><div class="fopts">${opts}</div><div class="msg"></div>`}
      <div class="btnrow two"><button class="btn" data-back>뒤로</button>${end ? '<button class="btn primary" data-again>다른 사슬 잇기</button>' : '<button class="btn primary" data-close>닫기</button>'}</div>`);
    box.querySelector("[data-back]").onclick = () => (back || closeModal)();
    const ag = box.querySelector("[data-again]"); if (ag) ag.onclick = () => openFood(back);
    if (end) { if (!done.includes(ci)) { save.food = [...done, ci]; persist(); } SFX.mission(); }
    box.querySelectorAll("[data-f]").forEach((b) => b.onclick = () => {
      if (+b.dataset.f === ch[k]) { SFX.correct(); k++; draw(); return; }
      SFX.wrong(); b.disabled = true; b.classList.add("no"); const s = spOf(+b.dataset.f);
      box.querySelector(".msg").innerHTML = `${esc(s.name)}${josa(s.name, "은", "는")} ${esc(prev.name)}${josa(prev.name, "을", "를")} 먹지 않아요. 다시 골라 봐요!`;
    });
    modalRe = () => openFood(back, ci);
  };
  draw();
}

// ── 4. 탐험 일지 한 장: 사진 3장 + 고르는 한 문장 → 그림 저장·인쇄 (이름 없이 '나의 동물'만) ──
const WHY = ["색이 예뻐서", "생김새가 신기해서", "처음 봐서", "가까이에서 찍어서", "움직임이 재미있어서", "이름이 재미있어서"];
function openJournal(back) {
  albumAll().then((L) => {
    const today = new Date().toDateString();
    L.sort((a, b) => (new Date(b.t).toDateString() === today) - (new Date(a.t).toDateString() === today) || b.stars - a.stars || b.t - a.t);
    let pool = L.map((r) => ({ id: r.id, img: r.img, m: r.m, z: r.z }));
    for (const id of Object.keys(save.dex).map(Number)) if (pool.length < 3 && !pool.some((p) => p.id === id) && SPECIES.some((s) => s.id === id)) pool.push({ id, img: null, m: save.month, z: ZONES[ZI].key });
    if (!pool.length) { openModal(`<h2>📔 탐험 일지</h2><p>먼저 생물을 찍어 보세요. 찍은 사진으로 일지를 만들어요.</p><div class="btnrow two"><button class="btn" data-back>뒤로</button><button class="btn primary" data-close>닫기</button></div>`); box.querySelector("[data-back]").onclick = () => (back || closeModal)(); return; }
    let off = 0, pick = 0, why = null;
    const who = aniOf(profile) ? profile + " 탐험가" : "탐험가", d = new Date(), date = `${d.getMonth() + 1}월 ${d.getDate()}일`;
    const three = () => [0, 1, 2].map((i) => pool[(off + i) % pool.length]).filter((x, i, a) => a.indexOf(x) === i);
    const nm = (p) => SPECIES.find((s) => s.id === p.id).name;
    const draw = () => {
      const T3 = three(), sel = T3[Math.min(pick, T3.length - 1)], n = nm(sel), place = `${sel.m}월 ${zoneName(sel.z)}`;
      openModal(`<h2>📔 오늘의 탐험 일지</h2>
        <p class="dim">${esc(who)} · ${date} · ${esc(place)}</p>
        <p class="jhint">사진을 눌러 가장 기억에 남는 생물을 골라요${pool.length > 3 ? ' · <button class="lnk" data-more>다른 사진</button>' : ""}</p>
        <div class="jph">${T3.map((p, i) => `<button data-p="${i}" class="${i === pick ? "on" : ""}">${p.img ? `<img src="${p.img}" alt="">` : `<img class="stk" src="stickers/${p.id}.webp" alt="">`}<small>${esc(nm(p))}</small></button>`).join("")}</div>
        <div class="jsay">오늘 가장 기억에 남는 생물은 <b>${esc(n)}</b>${josa(n, "이에요", "예요")}.<br>왜냐하면 <b>${why ? esc(why) : "______"}</b>.</div>
        <div class="jwhy">${WHY.map((w) => `<button class="${w === why ? "on" : ""}">${w}</button>`).join("")}</div>
        <div class="btnrow two"><button class="btn" data-print>인쇄하기</button><button class="btn primary" data-save>일지 저장하기</button></div>
        <div class="btnrow"><button class="btn" data-back>뒤로</button></div>`);
      box.querySelectorAll("[data-p]").forEach((b) => b.onclick = () => { pick = +b.dataset.p; draw(); });
      box.querySelectorAll(".jwhy button").forEach((b) => b.onclick = () => { why = b.textContent; draw(); });
      const mb = box.querySelector("[data-more]"); if (mb) mb.onclick = () => { off = (off + 3) % pool.length; pick = 0; draw(); };
      box.querySelector("[data-back]").onclick = () => (back || closeModal)();
      const make = () => journalCard(T3, pick, who, date, place, n, why);
      box.querySelector("[data-save]").onclick = () => make().then((c) => saveCanvas(c, `일산탐험일지_${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, "0")}${String(d.getDate()).padStart(2, "0")}.png`));
      box.querySelector("[data-print]").onclick = () => make().then(printCanvas);
      modalRe = draw;
    };
    draw();
  });
}
function loadImg(src) { return new Promise((res) => { const i = new Image(); i.onload = () => res(i); i.onerror = () => res(null); i.src = src; }); }
async function journalCard(T3, pick, who, date, place, n, why) {
  const W = 1080, H = 1350, c = document.createElement("canvas"); c.width = W; c.height = H; const g = c.getContext("2d");
  const F = (w, s) => `${w} ${s}px "Pretendard","Apple SD Gothic Neo","Noto Sans KR",sans-serif`;
  g.fillStyle = "#fbf6e6"; g.fillRect(0, 0, W, H);
  g.fillStyle = "#2f7a3e"; g.fillRect(0, 0, W, 150); g.fillStyle = "#fff"; g.font = F(900, 62); g.textBaseline = "middle"; g.fillText("오늘의 탐험 일지", 60, 80);
  g.fillStyle = "#5a6a4a"; g.font = F(700, 34); g.fillText(`${who} · ${date} · ${place}`, 60, 200);
  const order = [T3[pick], ...T3.filter((_, i) => i !== pick)];
  const box2 = [[60, 250, 960, 600], ...(order.length > 2 ? [[60, 870, 470, 260], [550, 870, 470, 260]] : order.length > 1 ? [[60, 870, 960, 260]] : [])];
  for (let i = 0; i < order.length; i++) {
    const [x, y, w, h] = box2[i], p = order[i], im = await loadImg(p.img || `stickers/${p.id}.webp`);
    g.fillStyle = "#fff"; g.fillRect(x - 10, y - 10, w + 20, h + 20); g.fillStyle = "#e8eedd"; g.fillRect(x, y, w, h);
    if (im) { const k = p.img ? Math.max(w / im.width, h / im.height) : Math.min(w / im.width, h / im.height) * 0.86, iw = im.width * k, ih = im.height * k; g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip(); g.drawImage(im, x + (w - iw) / 2, y + (h - ih) / 2, iw, ih); g.restore(); }
    const label = SPECIES.find((s) => s.id === p.id).name; g.font = F(800, i ? 30 : 38); const tw = g.measureText(label).width + 30;
    g.fillStyle = "rgba(29,58,42,.85)"; g.fillRect(x + 14, y + h - (i ? 56 : 66), tw, i ? 44 : 52); g.fillStyle = "#fff"; g.fillText(label, x + 29, y + h - (i ? 34 : 40));
  }
  g.fillStyle = "#3a2a10"; g.font = F(800, 44);
  g.fillText(`오늘 가장 기억에 남는 생물은 ${n}${josa(n, "이에요", "예요")}.`, 60, 1200);
  g.fillText(`왜냐하면 ${why || "______"}.`, 60, 1265);
  g.fillStyle = "#8a9a7a"; g.font = F(700, 26); g.textAlign = "right"; g.fillText("일산 생태 탐험", W - 50, H - 28); g.textAlign = "left";
  return c;
}
function saveCanvas(c, name) {
  c.toBlob(async (b) => {
    if (!b) { toast("그림을 만들지 못했어요", true); return; }
    const f = new File([b], name, { type: "image/png" });
    try { if (navigator.canShare && navigator.canShare({ files: [f] })) { await navigator.share({ files: [f], title: "탐험 일지" }); return; } } catch (e) { if (e && e.name === "AbortError") return; }
    const a = document.createElement("a"); a.href = URL.createObjectURL(b); a.download = name; document.body.appendChild(a); a.click(); a.remove(); setTimeout(() => URL.revokeObjectURL(a.href), 4000);
    toast("일지 그림을 저장했어요");
  }, "image/png");
}
function printCanvas(c) {
  let pa = document.getElementById("printArea"); if (!pa) { pa = document.createElement("div"); pa.id = "printArea"; document.body.appendChild(pa); }
  pa.innerHTML = `<img src="${c.toDataURL("image/png")}" alt="탐험 일지">`;
  const img = pa.querySelector("img"); const go = () => { window.print(); }; if (img.complete) go(); else img.onload = go;
}

// ── 5. 주제 수업: 선생님이 고른 주제의 5종이 오늘의 미션 ──
const WATERY = ["deep", "pond", "shallow", "reed", "shoreTree"];
const THEMES = [["", "주제 없음 (오늘의 미션)"], ["wbird", "물가의 새", (s) => s.cat === "새" && s.hab.some((h) => WATERY.includes(h))], ["fbird", "숲과 공원의 새", (s) => s.cat === "새" && !s.hab.some((h) => WATERY.includes(h))],
  ["bug", "곤충", (s) => s.cat === "곤충"], ["flower", "풀과 꽃", (s) => s.cat === "식물" && !TREE_STYLE[s.name]], ["tree", "나무", (s) => s.cat === "식물" && !!TREE_STYLE[s.name]],
  ["water", "물속과 물가 생물", (s) => !["새", "식물"].includes(s.cat) && s.hab.some((h) => WATERY.includes(h))]];
function themePick(key, m, tod, zk, seed) {
  const th = THEMES.find((x) => x[0] === key); if (!th || !th[2]) return [];
  const z = ZONES.find((x) => x.key === zk) || ZONES[0], r = seeded(seed + "|" + key + m + tod + zk);
  const lives = (s) => z.far ? (s.zone === z.label || (z.homes || []).includes(s.zone) || (z.stars || []).includes(s.name)) : ZONES.some((q) => !q.far && s.zone === q.label);
  return SPECIES.filter((s) => th[2](s) && !s.only && activeIn(s, m) && todsOf(s).includes(tod) && lives(s))
    .map((s) => [s, (s.zone === z.label ? 0 : 3) + s.diff + r() * 2.5]).sort((a, b) => a[1] - b[1]).slice(0, 5).map((x) => x[0]);
}
let themeSeed = 0, themeNow = [];
function themeWire() {
  const sel = box.querySelector("#tTh"), out = box.querySelector("#tThPick"); if (!sel) return;
  const upd = () => {
    themeNow = themePick(sel.value, +box.querySelector("#tMonth").value, box.querySelector("#tTod").value, box.querySelector("#tZone").value, themeSeed);
    out.innerHTML = !sel.value ? "" : themeNow.length ? `<div class="thpick">${themeNow.map((s) => `<span><img src="stickers/${s.id}.webp" alt="">${esc(s.name)}</span>`).join("")}</div><button class="btn" id="tThRe" type="button">다른 생물로 다시 고르기</button>`
      : '<p class="dim">이 달·시간대·구역에는 이 주제 생물이 없어요. 다른 주제를 골라 주세요.</p>';
    const re = out.querySelector("#tThRe"); if (re) re.onclick = () => { themeSeed++; upd(); };
  };
  ["#tTh", "#tMonth", "#tTod", "#tZone"].forEach((q) => box.querySelector(q).addEventListener("change", upd));
  upd();
}
function themeParams(q) {
  const sel = box.querySelector("#tTh"); if (!sel || !sel.value || !themeNow.length) return;
  q.set("th", themeNow.map((s) => s.id).join(".")); q.set("tn", THEMES.find((x) => x[0] === sel.value)[1]);
}
