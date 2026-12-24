// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// The service worker of the app at /read. The build (vite.config.js) writes it to www/read-sw.js with the files of
// this build in ASSETS. Its scope is /read, so the rest of the site belongs to other workers.
//
// It keeps the empty page and the built files, and answers with them first: the app opens at once, with a weak
// signal and with none. The words of the Bible are in a store of the app (src/data/library.ts), never here,
// because the worker of another app on the site can clear these caches.
const VERSION = "dev";
const ASSETS = [];

const CACHE = `bibleit-${VERSION}`;
const PAGE = "/read?shell";
const FILES = "/assets/bibleit/frontend/";

self.addEventListener("install", (event) => {
	event.waitUntil(keepAll().then(() => self.skipWaiting()));
});

// Remove what older builds kept. Other apps of the site have caches of their own.
self.addEventListener("activate", (event) => {
	event.waitUntil(
		caches
			.keys()
			.then((keys) => keys.filter((key) => key.startsWith("bibleit-") && key !== CACHE))
			.then((old) => Promise.all(old.map((key) => caches.delete(key))))
			.then(() => self.clients.claim()),
	);
});

self.addEventListener("fetch", (event) => {
	const request = event.request;
	const url = new URL(request.url);
	if (request.method !== "GET" || url.origin !== self.location.origin) return;

	const isOurPage = url.pathname === "/read" || url.pathname.startsWith("/read/");
	if (request.mode === "navigate" && isOurPage) event.respondWith(openPage(event));
	else if (url.pathname.startsWith(FILES)) event.respondWith(getFile(request));
});

// The page comes in last. So where it is kept, its files are too.
async function keepAll() {
	const page = await fetch(PAGE);
	if (!page.ok || page.redirected) throw new Error("The page of the app did not come");
	const cache = await caches.open(CACHE);
	await cache.addAll(ASSETS);
	await cache.put(PAGE, page);
}

// Every address of the app gets the same page. When it is gone, the site answers, and all is kept again.
async function openPage(event) {
	const kept = await caches.match(PAGE, { cacheName: CACHE });
	if (kept) return kept;
	event.waitUntil(keepAll().catch(() => {}));
	return fetch(event.request);
}

// The names of built files change with their content, so a kept one is always right.
async function getFile(request) {
	return (await caches.match(request)) || fetch(request);
}
