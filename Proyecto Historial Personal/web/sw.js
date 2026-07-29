const CACHE="mainin-pwa-5.0.0-reports";
const SHELL=["/","/web/styles.css","/web/app.js","/web/planner46.js","/web/planner47.js","/web/enablement48.js","/web/import49.js","/web/reports50.js","/web/plantilla_colaboradores.xlsx","/web/plantilla_experiencias.xlsx","/web/icon.svg","/manifest.webmanifest"];
self.addEventListener("install",event=>event.waitUntil(caches.open(CACHE).then(cache=>cache.addAll(SHELL)).then(()=>self.skipWaiting())));
self.addEventListener("activate",event=>event.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener("fetch",event=>{
  if(event.request.method!=="GET"||new URL(event.request.url).pathname.startsWith("/api/"))return;
  event.respondWith(fetch(event.request).then(response=>{const copy=response.clone();caches.open(CACHE).then(cache=>cache.put(event.request,copy));return response}).catch(()=>caches.match(event.request).then(r=>r||caches.match("/"))));
});
