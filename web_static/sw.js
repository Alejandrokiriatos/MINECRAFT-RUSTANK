/* Service worker: guarda la cáscara de la app para abrir rápido y con
   conexión mala. La API nunca se cachea: el juego siempre va al servidor. */
const CACHE = "game-ank-shell-v11";
const SHELL = ["/app", "/app/app.css", "/app/app.js", "/app/icon.svg",
               "/app/manifest.webmanifest"];

self.addEventListener("install", event => {
  event.waitUntil(caches.open(CACHE).then(cache => cache.addAll(SHELL)));
  self.skipWaiting();
});

self.addEventListener("activate", event => {
  event.waitUntil(
    caches.keys().then(keys =>
      Promise.all(keys.filter(k => k !== CACHE).map(k => caches.delete(k))))
  );
  self.clients.claim();
});

self.addEventListener("fetch", event => {
  const url = new URL(event.request.url);
  if (event.request.method !== "GET" || url.pathname.startsWith("/api/")) return;
  if (url.pathname.startsWith("/app/assets/")) {
    // Arte: caché primero (es inmutable y pesado para datos móviles).
    event.respondWith(
      caches.match(event.request).then(hit => hit || fetch(event.request).then(res => {
        const copy = res.clone();
        caches.open(CACHE).then(cache => cache.put(event.request, copy));
        return res;
      }))
    );
    return;
  }
  // Cáscara: red primero, caché si no hay conexión.
  event.respondWith(
    fetch(event.request)
      .then(res => {
        const copy = res.clone();
        caches.open(CACHE).then(cache => cache.put(event.request, copy));
        return res;
      })
      .catch(() => caches.match(event.request))
  );
});
