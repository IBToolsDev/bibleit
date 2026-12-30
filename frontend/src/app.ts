// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import "./style.css";

import { createApp } from "vue";

import App from "./App.vue";
import { getSpan } from "./data/dress";
import { loadWanted } from "./data/library";
import { hasNewGuestMarks, startNotes } from "./data/notes";
import { keepStop } from "./data/settings";
import { translation } from "./data/translate";
import router from "./router";
import { openSheet, showError } from "./ui";

/** Start the app after the start data is there (main.ts). */
export function mountApp(): void {
	keepScrolledPlace();
	createApp(App).use(router).use(translation).mount("#app");

	startNotes()
		.then(hasNewGuestMarks)
		.then((isNew) => isNew && openSheet("mine"))
		.catch(showError);

	const goOn = () => loadWanted().catch(() => {});
	goOn();
	window.addEventListener("online", goOn);
}

/** Whoever has read on in the page from the server stays at the verse where they are. */
function keepScrolledPlace(): void {
	const words = document.querySelector<HTMLElement>(".scripture[data-chapter]");
	if (!words || window.scrollY === 0) return;
	const verses = Array.from(words.querySelectorAll<HTMLElement>("[data-v]"));
	const top = verses.find((node) => node.getBoundingClientRect().bottom > 60);
	const [work, chapter] = words.dataset.chapter!.split("/");
	if (top) keepStop(work, `${chapter}.${getSpan(top.dataset.v!)[0]}`);
}
