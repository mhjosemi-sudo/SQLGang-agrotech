// Service worker mínimo: hace la app instalable y guarda las páginas visitadas para verlas sin conexión.
self.addEventListener("install", () => self.skipWaiting());
self.addEventListener("fetch", (e) => {
  if (e.request.method !== "GET" || e.request.url.includes("/_event") || e.request.url.includes("/api/")) return;
  e.respondWith(fetch(e.request).then((r) => {
    const c = r.clone();
    caches.open("agrovivo-v1").then((k) => k.put(e.request, c));
    return r;
  }).catch(() => caches.match(e.request)));
});
