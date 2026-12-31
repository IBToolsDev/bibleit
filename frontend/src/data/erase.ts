// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { eraseLibrary } from "./library";
import { eraseNotes } from "./notes";
import { close } from "./player";

/** Delete everything of Bibleit on this device: Bibles, notes, the worker with its files, the settings and the place. */
export async function eraseAll(): Promise<void> {
	// A sound that plays would store its place once more.
	close();
	await eraseLibrary();
	await eraseNotes();
	const worker = await navigator.serviceWorker?.getRegistration("/read");
	await worker?.unregister();
	for (const key of (await window.caches?.keys()) ?? []) if (key.startsWith("bibleit-")) await caches.delete(key);

	// The page stores the place once more as it closes, so the settings go after that.
	window.addEventListener("pagehide", () => {
		for (const key of Object.keys(localStorage)) if (key.startsWith("bibleit-")) localStorage.removeItem(key);
	});
	window.location.replace("/read");
}
