/* Offline-First ERP service worker.
   - App shell + built assets: cache-first (they are content-hashed).
   - Page navigations: network-first, cache fallback when offline.
   - API GET reads: network-first, cache fallback so lists still open offline. */
const SHELL = "offline-erp-shell-v1";
const PAGES = "offline-erp-pages-v1";
const API = "offline-erp-api-v1";

self.addEventListener("install", (event) => {
  event.waitUntil(self.skipWaiting());
});

self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys().then((keys) =>
      Promise.all(keys.filter((k) => ![SHELL, PAGES, API].includes(k)).map((k) => caches.delete(k)))
    ).then(() => self.clients.claim())
  );
});

self.addEventListener("fetch", (event) => {
  const req = event.request;
  if (req.method !== "GET") return;
  const url = new URL(req.url);

  if (url.origin === self.location.origin && url.pathname.startsWith("/_nuxt/")) {
    event.respondWith(
      caches.open(SHELL).then(async (cache) => {
        const hit = await cache.match(req);
        if (hit) return hit;
        const resp = await fetch(req);
        if (resp.ok) cache.put(req, resp.clone());
        return resp;
      })
    );
    return;
  }

  if (req.mode === "navigate") {
    event.respondWith(
      caches.open(PAGES).then(async (cache) => {
        try {
          const resp = await fetch(req);
          if (resp.ok) cache.put(req, resp.clone());
          return resp;
        } catch {
          const hit = (await cache.match(req)) || (await cache.match("/"));
          if (hit) return hit;
          throw new Response("Offline and page not cached", { status: 503 });
        }
      })
    );
    return;
  }

  if (url.pathname.startsWith("/api/")) {
    event.respondWith(
      caches.open(API).then(async (cache) => {
        try {
          const resp = await fetch(req);
          if (resp.ok) cache.put(req, resp.clone());
          return resp;
        } catch {
          const hit = await cache.match(req);
          if (hit) return hit;
          throw new Response("Offline and data not cached", { status: 503 });
        }
      })
    );
  }
});
