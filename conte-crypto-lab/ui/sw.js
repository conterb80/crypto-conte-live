/* Only cache the UI shell and explicitly labelled snapshots. Network-first. */
const CACHE="conte-crypto-lab-shell-v4";
const ASSETS=["/","/core.js","/wallet-core.js","/wallet.js","/app.js","/style.css","/manifest.webmanifest","/icon.svg","/icon-192.png","/icon-512.png","/icons/live-192.png","/icons/live-512.png","/lab-snapshot.json","/lab-assessment.json"];
self.addEventListener("install",e=>e.waitUntil(caches.open(CACHE).then(c=>c.addAll(ASSETS)).then(()=>self.skipWaiting())));
self.addEventListener("activate",e=>e.waitUntil(caches.keys().then(keys=>Promise.all(keys.filter(k=>k.startsWith("conte-crypto-lab-shell-")&&k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim())));
self.addEventListener("fetch",e=>{if(e.request.method!=="GET"||new URL(e.request.url).origin!==self.location.origin)return;e.respondWith(fetch(e.request).catch(()=>caches.match(e.request).then(r=>r||new Response("Offline",{status:503}))));});
