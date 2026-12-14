// 인터넷 없이 쓰기(서비스 워커). tools/build.py가 __ASSETS_VER__를 그림·사진·소리 파일 목록으로 채워 루트 sw.js로 복사함.
// 게임 화면(index.html)은 인터넷이 되면 늘 새로 받고(3초 안에 안 오면 저장본), 사진·스티커·소리·음악은 한 번 받으면 저장본을 씀.
const PAGE = "ilsan-page";
const ASSETS = "ilsan-assets-__ASSETS_VER__";
const QR = "https://cdnjs.cloudflare.com/ajax/libs/qrcodejs/1.0.0/qrcode.min.js";
self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(PAGE).then((c) => c.addAll(["./"])).catch(() => {}).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k.startsWith("ilsan-assets-") && k !== ASSETS).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});
function pageFirst(req) {
  return new Promise((ok) => {
    let done = false;
    const fromCache = () => caches.open(PAGE).then((c) => c.match("./")).then((r) => r);
    const t = setTimeout(() => fromCache().then((r) => { if (r && !done) { done = true; ok(r); } }), 3000);
    fetch(req).then((r) => {
      if (r.ok) { const cp = r.clone(); caches.open(PAGE).then((c) => c.put("./", cp)); }
      if (!done) { done = true; clearTimeout(t); ok(r); }
    }).catch(() => fromCache().then((r) => { if (!done) { done = true; clearTimeout(t); ok(r || Response.error()); } }));
  });
}
function assetFirst(req) {
  return caches.open(ASSETS).then((c) => c.match(req).then((hit) => hit || fetch(req).then((r) => { if (r.ok) c.put(req, r.clone()); return r; })));
}
self.addEventListener("fetch", (e) => {
  const req = e.request; if (req.method !== "GET") return;
  const u = new URL(req.url);
  if (u.origin === location.origin) {
    const path = u.pathname.slice(new URL(self.registration.scope).pathname.length);
    if (path === "smooth.html") return; // 부드러운 지도 시험판은 저장본(./)과 섞이지 않게 그대로 인터넷에서
    if (req.mode === "navigate" || path === "" || path === "index.html") { e.respondWith(pageFirst(req)); return; }
    if (/^(photos|stickers|sounds|music)\//.test(path)) { e.respondWith(assetFirst(req)); return; }
  } else if (req.url === QR) { e.respondWith(assetFirst(req)); }
});
