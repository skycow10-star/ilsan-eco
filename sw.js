// 인터넷 없이 쓰기(서비스 워커). tools/build.py가 __ASSETS_VER__(판 번호)와 __ASSETS__(파일마다 내용 해시)를 채워 루트 sw.js로 복사함.
// 게임 화면(index.html)은 인터넷이 되면 늘 새로 받고(3초 안에 안 오면 저장본), 사진·스티커·소리·음악은 한 번 받으면 저장본을 씀.
// 새 판이 나와도 내용이 그대로인 파일은 다시 받지 않음: 저장할 때 내용 해시를 같이 적어 두고, 지금 판의 목록(FILES)과 같을 때만 씀.
const PAGE = "ilsan-page";
const VER = "744b4f844c", FILES = {"photos/1.jpg":"b1b205470b","photos/10.jpg":"dbd8936323","photos/100.jpg":"ffcbbf1481","photos/101.jpg":"7e30cdc0b7","photos/102.jpg":"1186bfc31d","photos/103.jpg":"16618c4a3d","photos/104.jpg":"113ad8827f","photos/105.jpg":"3addce3cb5","photos/106.jpg":"5c6008c7c5","photos/107.jpg":"74b0b9c0f3","photos/108.jpg":"ef1611c2c8","photos/109.jpg":"f5b2ad989c","photos/11.jpg":"7e4af3b480","photos/110.jpg":"8648419f12","photos/111.jpg":"9a22a16b60","photos/112.jpg":"90cfa192db","photos/113.jpg":"dc5b83a95b","photos/114.jpg":"c472d5ad11","photos/115.jpg":"a41ce1f864","photos/116.jpg":"4a05033b43","photos/117.jpg":"a99810e265","photos/118.jpg":"6fd68f0c0d","photos/119.jpg":"04c2d84ff4","photos/12.jpg":"f19c5c82cd","photos/120.jpg":"852677e80b","photos/121.jpg":"4eb6c50112","photos/122.jpg":"b1f7135b3f","photos/123.jpg":"d1a16b6595","photos/124.jpg":"684aec9568","photos/125.jpg":"017c4a1157","photos/126.jpg":"cebcffe51a","photos/127.jpg":"12a3cd724c","photos/128.jpg":"5281ed759f","photos/129.jpg":"66792a007f","photos/13.jpg":"926ed91163","photos/130.jpg":"3d511664a4","photos/131.jpg":"2cf5f7e538","photos/132.jpg":"a900e617df","photos/133.jpg":"d65ce51f5c","photos/134.jpg":"1af691d256","photos/135.jpg":"be6e0d9a7c","photos/136.jpg":"6d013e03c4","photos/137.jpg":"5cc61fc394","photos/138.jpg":"ed4502e0b5","photos/139.jpg":"cb5df587a8","photos/14.jpg":"47609c79e2","photos/140.jpg":"63fa3fbfa3","photos/141.jpg":"f5f7a79da8","photos/142.jpg":"d7c033553f","photos/143.jpg":"d14f922e62","photos/144.jpg":"db34b4efa6","photos/145.jpg":"4f800e2ccb","photos/146.jpg":"b456db9671","photos/147.jpg":"a9b1e19e81","photos/148.jpg":"631a4c1935","photos/149.jpg":"7631e39bf8","photos/15.jpg":"12cdff826c","photos/150.jpg":"7520efb2ca","photos/151.jpg":"c3991a81f9","photos/152.jpg":"6f040730ce","photos/153.jpg":"d9d1b83fcb","photos/16.jpg":"e1d368d286","photos/17.jpg":"50f2e51e54","photos/18.jpg":"e7257391b1","photos/19.jpg":"5ea650199e","photos/2.jpg":"b609fdfe14","photos/20.jpg":"6899944199","photos/21.jpg":"eb95e604ce","photos/22.jpg":"b3fc336041","photos/23.jpg":"85fffbc31d","photos/24.jpg":"e28550fda1","photos/25.jpg":"d5e0784a2b","photos/26.jpg":"92aa21b4cf","photos/27.jpg":"b470054ef3","photos/28.jpg":"554d911e6c","photos/29.jpg":"fa699602b3","photos/3.jpg":"e6cc91326a","photos/30.jpg":"bcc3c8f32f","photos/31.jpg":"2639fad8c1","photos/32.jpg":"9963c83ffa","photos/33.jpg":"b188019510","photos/34.jpg":"c96ab516da","photos/35.jpg":"624d97a181","photos/36.jpg":"3b5bb560f9","photos/37.jpg":"03d7862a8b","photos/38.jpg":"146eab3a44","photos/39.jpg":"7b68259364","photos/4.jpg":"0d533c8b47","photos/40.jpg":"fecc68abd2","photos/41.jpg":"57ec830442","photos/42.jpg":"d360ad96ec","photos/43.jpg":"ca056f6d28","photos/44.jpg":"71223ece5c","photos/45.jpg":"5e6ef2f3ce","photos/46.jpg":"6c6711f3ad","photos/47.jpg":"cf7d798777","photos/48.jpg":"d79d06ae9d","photos/49.jpg":"11959d48af","photos/5.jpg":"07131c69c6","photos/50.jpg":"aec64b13d1","photos/51.jpg":"9b6fb1d004","photos/52.jpg":"ab35f5cae0","photos/53.jpg":"33c941902c","photos/54.jpg":"e0bf44f3c0","photos/55.jpg":"66c907b55f","photos/56.jpg":"eb2a0399ac","photos/57.jpg":"a8c84ce780","photos/58.jpg":"e9f5169d51","photos/59.jpg":"d63c86603f","photos/6.jpg":"8a2f31ca1a","photos/60.jpg":"357b5ada29","photos/61.jpg":"c7f730e248","photos/62.jpg":"6d1bc912c0","photos/63.jpg":"97e82dc0d9","photos/64.jpg":"290fe74d3e","photos/65.jpg":"55c396117a","photos/66.jpg":"b25980cb06","photos/67.jpg":"550ca29bbc","photos/68.jpg":"53aa72fbe1","photos/69.jpg":"d0397a9185","photos/7.jpg":"86ffc5eb0b","photos/70.jpg":"ecb2c438f5","photos/71.jpg":"1736c33a50","photos/72.jpg":"0d17441c61","photos/73.jpg":"14287c9d06","photos/74.jpg":"1461e55d56","photos/75.jpg":"3af296e1ae","photos/76.jpg":"82b9dbe325","photos/77.jpg":"f29b7355e4","photos/78.jpg":"301d294800","photos/79.jpg":"5fc0ad802f","photos/8.jpg":"baa1a67076","photos/80.jpg":"028479a784","photos/81.jpg":"4daf08f50d","photos/82.jpg":"a39c52d827","photos/83.jpg":"25c816055e","photos/84.jpg":"9b9d386d4a","photos/85.jpg":"37afb3e1c8","photos/86.jpg":"f8f9b1c397","photos/87.jpg":"e4ed2a221b","photos/88.jpg":"b432c89dfc","photos/89.jpg":"dcfcf3159b","photos/9.jpg":"01d67cf8f9","photos/90.jpg":"576381d612","photos/91.jpg":"35643c8fba","photos/92.jpg":"bb62aff7f1","photos/93.jpg":"a435bcb769","photos/94.jpg":"dd7d58aff0","photos/95.jpg":"2f4f071d3f","photos/96.jpg":"2bac7c0d7d","photos/97.jpg":"98314a361d","photos/98.jpg":"a0adfb2c77","photos/99.jpg":"687299220a","stickers/1.webp":"8ec6e94f0e","stickers/10.webp":"51ea266030","stickers/100.webp":"9d9d2f9998","stickers/101.webp":"3ced51d7a1","stickers/102.webp":"44a8b9f688","stickers/103.webp":"3bb53fb35b","stickers/104.webp":"c61c189e88","stickers/105.webp":"03f3ff655b","stickers/106.webp":"b59206267b","stickers/107.webp":"88b64a89c1","stickers/108.webp":"fa2203e999","stickers/109.webp":"a5067a7bda","stickers/11.webp":"2a5f9ec37e","stickers/110.webp":"a80fcbcf8e","stickers/111.webp":"edeb4c2ee4","stickers/112.webp":"f04762be36","stickers/113.webp":"79f114e9fb","stickers/114.webp":"f642aa634f","stickers/115.webp":"a99172cc7a","stickers/116.webp":"7a57391b5f","stickers/117.webp":"c6ae447e9a","stickers/118.webp":"4ce96f6abc","stickers/119.webp":"e457eb324a","stickers/12.webp":"33de9d739a","stickers/120.webp":"f7816ddb08","stickers/121.webp":"e9b103cea6","stickers/122.webp":"1475369c91","stickers/123.webp":"51c5348fc8","stickers/124.webp":"dd3f3dfa53","stickers/125.webp":"2bfa15ca7c","stickers/126.webp":"378d2b7e02","stickers/127.webp":"813219a641","stickers/128.webp":"a52314d028","stickers/129.webp":"104242169f","stickers/13.webp":"94845c45d2","stickers/130.webp":"2b8a46c7c5","stickers/131.webp":"bc785a7242","stickers/132.webp":"186bc2e017","stickers/133.webp":"cf99b60ffa","stickers/134.webp":"7ab7afd3b3","stickers/135.webp":"9a38f29f71","stickers/136.webp":"a1152fde96","stickers/137.webp":"1ab7920dd3","stickers/138.webp":"c8facfab0c","stickers/139.webp":"10b5c74c55","stickers/14.webp":"fd9da3fb1e","stickers/140.webp":"e3e214c702","stickers/15.webp":"8a6628d9f8","stickers/16.webp":"25a1f90e50","stickers/17.webp":"71f5eae93a","stickers/18.webp":"9600718d49","stickers/19.webp":"c8f6e71125","stickers/2.webp":"d714c84121","stickers/20.webp":"bb5faeaabc","stickers/21.webp":"176575080d","stickers/22.webp":"f1f6c94bdc","stickers/23.webp":"be767845dd","stickers/24.webp":"3cef760ac9","stickers/25.webp":"5d9f5b140c","stickers/26.webp":"ed7a43db02","stickers/27.webp":"03de793ddc","stickers/28.webp":"3c4d27b9d5","stickers/29.webp":"9eeed34c79","stickers/3.webp":"b2448336a0","stickers/30.webp":"fbf6eebe2c","stickers/31.webp":"39d25ca919","stickers/32.webp":"5ab2460f71","stickers/33.webp":"f390cf4be6","stickers/34.webp":"7b9d0d5e94","stickers/35.webp":"5248316ff5","stickers/36.webp":"fe6f21d6c9","stickers/37.webp":"d8b41376ae","stickers/38.webp":"e6c2613d8b","stickers/39.webp":"b47cafee82","stickers/4.webp":"a3ab92c37b","stickers/40.webp":"f08c8ee602","stickers/41.webp":"0be5ae8df1","stickers/42.webp":"191e14551e","stickers/43.webp":"c25f9980c7","stickers/44.webp":"61101e08ff","stickers/45.webp":"8c62083803","stickers/46.webp":"a4ee8f218f","stickers/47.webp":"2e22eb2d5f","stickers/48.webp":"7cac3045a7","stickers/49.webp":"dafd41962d","stickers/5.webp":"8699c7aa03","stickers/50.webp":"ebc09310f2","stickers/51.webp":"deac862d59","stickers/52.webp":"41c8296cf8","stickers/53.webp":"0bd6c1912c","stickers/54.webp":"c0add4331e","stickers/55.webp":"e28a3ce4ac","stickers/56.webp":"512d19c2b3","stickers/57.webp":"08ebb890e5","stickers/58.webp":"f535fc9549","stickers/59.webp":"2ca1cc5a51","stickers/6.webp":"ed7de2269a","stickers/60.webp":"08d76db749","stickers/61.webp":"02fcdb8be6","stickers/62.webp":"53cd465178","stickers/63.webp":"07ea346071","stickers/64.webp":"06bccc328d","stickers/65.webp":"2478a0964e","stickers/66.webp":"71387b170b","stickers/67.webp":"f2dfee3b4d","stickers/68.webp":"43028c791d","stickers/69.webp":"1c044819f8","stickers/7.webp":"245917d403","stickers/70.webp":"f4ba1c13eb","stickers/71.webp":"c37ca58278","stickers/72.webp":"295466b23d","stickers/73.webp":"2f60a75337","stickers/74.webp":"e0ec32097c","stickers/75.webp":"818192f651","stickers/76.webp":"a534fe2dd7","stickers/77.webp":"3bf5fba012","stickers/78.webp":"cedae99b09","stickers/79.webp":"2a32ffe1ca","stickers/8.webp":"1407d401dd","stickers/80.webp":"47b1d929b3","stickers/81.webp":"f9d2f87115","stickers/82.webp":"8e84eff15d","stickers/83.webp":"4454fc4f16","stickers/84.webp":"657b16755e","stickers/85.webp":"68ad9e5da2","stickers/86.webp":"d9bcef5297","stickers/87.webp":"c6267787a5","stickers/88.webp":"c5a9ec2969","stickers/89.webp":"3d4b01b78a","stickers/9.webp":"cc649a767f","stickers/90.webp":"f84c117d38","stickers/91.webp":"eaeb3fad8a","stickers/92.webp":"9d63dc1579","stickers/93.webp":"0a385a2f7f","stickers/94.webp":"58810d51e5","stickers/95.webp":"98de670721","stickers/96.webp":"0322e674f1","stickers/97.webp":"b874e767c3","stickers/98.webp":"05a3bc5232","stickers/99.webp":"dee7bff186","stickers/ani/0.webp":"b9e7fe3dbe","stickers/ani/1.webp":"223dca686a","stickers/ani/10.webp":"ff56ab74e5","stickers/ani/11.webp":"68f083bbbf","stickers/ani/12.webp":"81ccd5e778","stickers/ani/13.webp":"6337bb1883","stickers/ani/14.webp":"a66f49049a","stickers/ani/15.webp":"f704978c28","stickers/ani/2.webp":"789ccf5bf6","stickers/ani/3.webp":"b60b441f9e","stickers/ani/4.webp":"fac28f8c66","stickers/ani/5.webp":"bb80f81706","stickers/ani/6.webp":"0d008bbc95","stickers/ani/7.webp":"ca354ee2ca","stickers/ani/8.webp":"1bd76fbcf4","stickers/ani/9.webp":"613808666a","music/autumn.mp3":"19c6d6605b","music/evening.mp3":"4a90a9e9b5","music/spring.mp3":"761022499f","music/summer.mp3":"c96f1648b3","music/winter.mp3":"f14e43cc2f"};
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
