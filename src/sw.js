// 인터넷 없이 쓰기(서비스 워커). tools/build.py가 __ASSETS_VER__(판 번호)와 __ASSETS__(파일마다 내용 해시)를 채워 루트 sw.js로 복사함.
// 게임 화면(index.html)은 인터넷이 되면 늘 새로 받고(3초 안에 안 오면 저장본), 사진·스티커·소리·음악은 한 번 받으면 저장본을 씀.
// 새 판이 나와도 내용이 그대로인 파일은 다시 받지 않음: 저장할 때 내용 해시를 같이 적어 두고, 지금 판의 목록(FILES)과 같을 때만 씀.
const PAGE = "ilsan-page";
const VER = "__ASSETS_VER__", FILES = /*__ASSETS__*/{};
const STORE = "ilsan-assets-files"; // 2026-12-14부터 이름이 바뀌지 않는 저장본
const OLD = /^ilsan-assets-[0-9a-f]{10}$/; // 그 전 저장본(해시가 없음). 같은 주소의 다른 앱 저장본은 건드리지 않게 정확히 이 모양만
const MARK = "x-ilsan-hash", DONE = "__ver";
const QR = "https://cdnjs.cloudflare.com/ajax/libs/qrcodejs/1.0.0/qrcode.min.js";
const keyOf = (path) => new URL(path, self.registration.scope).href;
const pathOf = (url) => { const u = new URL(url), s = new URL(self.registration.scope); return u.origin === s.origin && u.pathname.startsWith(s.pathname) ? u.pathname.slice(s.pathname.length) : ""; };
const pause = (ms) => new Promise((ok) => setTimeout(ok, ms));
async function hashOf(buf) { return [...new Uint8Array(await crypto.subtle.digest("SHA-256", buf))].slice(0, 5).map((b) => b.toString(16).padStart(2, "0")).join(""); }
function pack(buf, type, hash) { return new Response(buf, { headers: { "Content-Type": type || "", "Content-Length": String(buf.byteLength), [MARK]: hash } }); }
const oldNames = async () => (await caches.keys()).filter((k) => OLD.test(k));

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(PAGE).then((c) => c.addAll(["./"])).catch(() => {}).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => { e.waitUntil(self.clients.claim()); tidy(); }); // 옮기기를 기다리게 하면 그동안 게임이 안 열리므로 기다리지 않음

// 예전 저장본의 파일 하나: 내용이 지금 판과 같으면 새 저장본으로 옮기고 돌려줌
async function moveOld(old, req, path) {
  const r = await old.match(req, { ignoreVary: true }); if (!r || !FILES[path]) return null;
  const buf = await r.arrayBuffer(), type = r.headers.get("Content-Type"); if (await hashOf(buf) !== FILES[path]) return null;
  const c = await caches.open(STORE), put = () => c.put(keyOf(path), pack(buf, type, FILES[path]));
  try { await put(); } catch (err) { await old.delete(req); await put().catch(() => {}); } // 공간이 모자라면 예전 것을 먼저 지우고 다시
  return pack(buf, type, FILES[path]);
}
// 새 판이 켜진 뒤 한 번: 예전 저장본을 옮기고, 내용이 바뀌었거나 없어진 파일을 지움. 하나씩 하므로 중간에 끊겨도 다음에 이어서 함
let tidying = null;
function tidy() { return tidying || (tidying = tidyRun().catch(() => { tidying = null; })); }
async function tidyRun() {
  const c = await caches.open(STORE), was = await c.match(keyOf(DONE)), olds = await oldNames();
  if (!olds.length && was && await was.text() === VER) return;
  for (const name of olds) {
    const old = await caches.open(name);
    for (const req of await old.keys()) {
      try {
        if (req.url === QR) { const r = await old.match(req); if (r) await c.put(QR, r); }
        else { const path = pathOf(req.url), now = await c.match(keyOf(path)); if (!now || now.headers.get(MARK) !== FILES[path]) await moveOld(old, req, path); }
      } catch (err) { /* 이 파일은 다시 받으면 됨 */ }
      await old.delete(req);
    }
    await caches.delete(name);
  }
  for (const req of await c.keys()) {
    const path = pathOf(req.url); if (req.url === QR || path === DONE) continue;
    const r = await c.match(req); if (r && r.headers.get(MARK) !== FILES[path]) await c.delete(req);
  }
  await c.put(keyOf(DONE), new Response(VER));
}

function pageFirst(req) {
  return new Promise((ok) => {
    let done = false;
    const fromCache = () => caches.open(PAGE).then((c) => c.match("./")).catch(() => null);
    const t = setTimeout(() => fromCache().then((r) => { if (r && !done) { done = true; ok(r); } }), 3000);
    fetch(req).then((r) => {
      if (r.ok) { const cp = r.clone(); caches.open(PAGE).then((c) => c.put("./", cp)).catch(() => {}); }
      if (!done) { done = true; clearTimeout(t); ok(r); }
    }).catch(() => fromCache().then((r) => { if (!done) { done = true; clearTimeout(t); ok(r || Response.error()); } }));
  });
}
async function findAsset(path) { // fresh: 지금 판과 내용이 같음이 확인된 것
  const r = await (await caches.open(STORE)).match(keyOf(path));
  if (r && r.headers.get(MARK) === FILES[path]) return { r, fresh: true };
  for (const name of await oldNames()) { const m = await moveOld(await caches.open(name), keyOf(path), path); if (m) return { r: m, fresh: true }; } // 아직 안 옮긴 것
  return r ? { r, fresh: false } : null;
}
const saving = new Set();
async function assetFirst(e, path) {
  const req = e.request, hit = await findAsset(path).catch(() => null); // 저장소를 못 써도 인터넷에서 받음
  if (hit && hit.fresh) return hit.r;
  try {
    const r = await (req.headers.has("range") ? fetch(req) : fetch(req, { cache: "no-cache" })); // 브라우저가 따로 기억한 예전 파일을 받지 않게
    if (r.status === 200) {
      const cp = r.clone(), p = (async () => { const buf = await cp.arrayBuffer(); await (await caches.open(STORE)).put(keyOf(path), pack(buf, cp.headers.get("Content-Type"), await hashOf(buf))); })().catch(() => {}).then(() => saving.delete(p));
      saving.add(p); e.waitUntil(p);
    } else if (!r.ok && hit) return hit.r;
    return r;
  } catch (err) { if (hit) return hit.r; throw err; }
}
async function qrFirst(req) {
  const c = await caches.open(STORE).catch(() => null), hit = c && await c.match(QR).catch(() => null); if (hit) return hit;
  for (const name of await oldNames().catch(() => [])) { const r = await (await caches.open(name)).match(QR); if (r) return r; }
  const r = await fetch(req); if (r.ok && c) c.put(QR, r.clone()).catch(() => {}); return r;
}
self.addEventListener("fetch", (e) => {
  const req = e.request; if (req.method !== "GET") return;
  const u = new URL(req.url);
  if (u.origin === location.origin) {
    const path = u.pathname.slice(new URL(self.registration.scope).pathname.length);
    if (path === "smooth.html") return; // 부드러운 지도 시험판은 저장본(./)과 섞이지 않게 그대로 인터넷에서
    if (req.mode === "navigate" || path === "" || path === "index.html") { e.respondWith(pageFirst(req)); e.waitUntil(tidy()); return; }
    if (/^(photos|stickers|sounds|music)\//.test(path)) { e.respondWith(assetFirst(e, path)); return; }
  } else if (req.url === QR) { e.respondWith(qrFirst(req)); }
});
// 게임이 "몇 개 저장돼 있어?"라고 물음. 옮기기와 저장이 끝나기를 wait만큼 기다렸다가 셈
self.addEventListener("message", (e) => {
  const d = e.data, port = e.ports && e.ports[0]; if (!d || d.op !== "ilsan-have" || !port) return;
  port.postMessage({ ack: true });
  e.waitUntil((async () => {
    await Promise.race([tidy().then(() => Promise.all([...saving])), pause(d.wait || 0)]);
    let n = 0;
    try { const has = new Set((await (await caches.open(STORE)).keys()).map((q) => q.url)); n = d.list.filter((p) => has.has(keyOf(p))).length; } catch (err) { /* 저장소를 못 씀 */ }
    port.postMessage({ n, ver: VER });
  })());
});
