// Game alerts: OneSignal's push worker runs inside this one.
try{importScripts('https://cdn.onesignal.com/sdks/web/v16/OneSignalSDK.sw.js')}catch(e){}
// UPSN offline support: the latest copy of the site is kept on the phone so it opens on bad gym Wi-Fi.
const CACHE='upsn-v2';
self.addEventListener('install',e=>{self.skipWaiting();e.waitUntil(caches.open(CACHE).then(c=>c.addAll(['/','/index.html']).catch(()=>{})))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k!==CACHE).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{
  const r=e.request;if(r.method!=='GET')return;const u=new URL(r.url);
  if(u.origin===location.origin){
    // Site files: try the network first so updates show right away, fall back to the saved copy offline.
    e.respondWith(fetch(r).then(res=>{if(res.ok){const cp=res.clone();caches.open(CACHE).then(c=>c.put(r.mode==='navigate'?'/index.html':r,cp))}return res}).catch(()=>caches.match(r.mode==='navigate'?'/index.html':r).then(m=>m||caches.match('/index.html'))));
  }else if(/fonts\.(googleapis|gstatic)\.com$|i\.ytimg\.com$/.test(u.hostname)){
    // Fonts and video thumbnails: use the saved copy, refresh it in the background.
    e.respondWith(caches.open(CACHE).then(c=>c.match(r).then(m=>{const net=fetch(r).then(res=>{if(res.ok||res.type==='opaque')c.put(r,res.clone());return res}).catch(()=>m);return m||net})));
  }
});
