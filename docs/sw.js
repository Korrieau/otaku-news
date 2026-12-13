/* OTAKU NEWS service worker: offline shell, fresh data, push */
const V = "on-v60";
const SHELL = ["./", "index.html", "app.css", "app.js", "manifest.webmanifest", "icons/icon-192.png", "icons/apple-touch-icon.png", "fonts/MiSansLatin-Regular.woff2", "fonts/MiSansLatin-Bold.woff2", "fonts/MiSansLatin-Heavy.woff2"];

self.addEventListener("install", (e) => {
  e.waitUntil(caches.open(V).then((c) => c.addAll(SHELL)).then(() => self.skipWaiting()));
});
self.addEventListener("activate", (e) => {
  e.waitUntil(caches.keys().then((ks) => Promise.all(ks.filter((k) => k !== V).map((k) => caches.delete(k)))).then(() => self.clients.claim()));
});
self.addEventListener("fetch", (e) => {
  const u = new URL(e.request.url);
  if (e.request.method !== "GET" || u.origin !== location.origin) return;
  if (u.pathname.includes("/th/")) return;  // thumbnails: plain browser cache (file names are content hashes)
  if (u.pathname.includes("/data/")) {
    // network first, cached copy when offline
    e.respondWith(fetch(e.request).then((r) => { const c = r.clone(); caches.open(V).then((ca) => ca.put(u.pathname, c)); return r; })
      .catch(() => caches.match(u.pathname)));
    return;
  }
  // app shell: network first (always the newest version), cached copy when offline
  e.respondWith(fetch(e.request.mode === "navigate" ? e.request : new Request(e.request.url, { cache: "no-cache" })).then((r) => { if (r.ok) { const c = r.clone(); caches.open(V).then((ca) => ca.put(e.request, c)); } return r; })
    .catch(() => caches.match(e.request).then((hit) => hit || caches.match("index.html"))));
});
self.addEventListener("push", (e) => {
  let d = {};
  try { d = e.data ? e.data.json() : {}; } catch (_) { d = { title: "OTAKU NEWS", body: e.data && e.data.text() }; }
  e.waitUntil(self.registration.showNotification(d.title || "OTAKU NEWS", {
    body: d.body || "새 소식이 있어요", icon: "icons/icon-192.png", badge: "icons/icon-192.png", data: { url: d.url || "./" }, tag: d.tag || undefined,
  }));
});
self.addEventListener("notificationclick", (e) => {
  e.notification.close();
  const url = (e.notification.data && e.notification.data.url) || "./";
  e.waitUntil((async () => {
    const all = await clients.matchAll({ type: "window", includeUncontrolled: true });
    if (url === "./" && all.length) return all[0].focus();
    return clients.openWindow(url);
  })());
});
