// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { hasPage } from "./data/api";
import { loadBoot } from "./data/boot";
import { startLibrary } from "./data/library";
import { __ } from "./data/translate";

if (import.meta.env.PROD && "serviceWorker" in navigator) {
	navigator.serviceWorker.register("/read-sw.js", { scope: "/read" }).catch(() => {});
}

// An update removes the files of the build before it. A page that needs one of them reloads, once a minute at most.
window.addEventListener("vite:preloadError", async () => {
	const last = Number(sessionStorage.getItem("bibleit-reloaded"));
	if (Date.now() - last < 60_000 || !(await hasPage())) return;
	sessionStorage.setItem("bibleit-reloaded", String(Date.now()));
	window.location.reload();
});

start();

async function start(): Promise<void> {
	try {
		await loadBoot();
		await startLibrary();
		// The styles come with the app, so they never hold back the words that the server wrote into the page.
		const { mountApp } = await import("./app");
		mountApp();
	} catch (error) {
		showStartError();
		throw error;
	}
}

/** The app did not open. Words that the server wrote stay, and the opening screen says what to do. */
function showStartError(): void {
	const opening = document.querySelector("#app .opening");
	if (!opening) return;
	const message = document.createElement("p");
	message.textContent = __("Bibleit could not open. Check your signal, then try again.");
	const button = document.createElement("button");
	button.textContent = __("Try again");
	button.addEventListener("click", () => window.location.reload());
	opening.append(message, button);
}
