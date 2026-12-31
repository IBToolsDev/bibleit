// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import "./style.css";

import { toast } from "frappe-ui";
import { createApp, watch } from "vue";

import App from "./App.vue";
import { getChapter, getChapterTitle } from "./data/bible";
import { boot, findBible, refreshBoot } from "./data/boot";
import { getSpan } from "./data/dress";
import { loadWanted } from "./data/library";
import { startMine } from "./data/mine";
import { takeFirst } from "./data/mybible";
import { startPlace } from "./data/place";
import { isEnded } from "./data/server";
import { keepStop, myBible } from "./data/settings";
import { __, translation } from "./data/translate";
import router from "./router";
import { openSheet, showError } from "./ui";

/** Start the app after the start data is there (main.ts). */
export function mountApp(): void {
	takePage();
	createApp(App).use(router).use(translation).mount("#app");

	startMine()
		.then((hasGuest) => hasGuest && openSheet("mine"))
		.catch(showError)
		.finally(() =>
			startPlace((bible, passage) =>
				toast(__("You were at {0}", [getChapterTitle(bible, getChapter(passage))]), {
					id: "place",
					duration: 12_000,
					action: { label: __("Go there"), onClick: () => router.push(`/${bible.name}/${getChapter(passage)}`) },
				}),
			),
		);

	const goOn = () => loadWanted().catch(() => {});
	// The kept start data can be older than what the site has now.
	watch(() => [boot.bibles, boot.cross_references, boot.studies], goOn, { immediate: true });
	window.addEventListener("online", goOn);
	// A Bible can need an account.
	watch(isEnded, () => refreshBoot().catch(() => {}));
}

/** The page from the server is in the Bible of the account. Whoever has read on in it stays at the verse where they are. */
function takePage(): void {
	const words = document.querySelector<HTMLElement>(".scripture[data-chapter]");
	if (!words) return;
	const [work, chapter] = words.dataset.chapter!.split("/");
	// Nobody asked for the page that a wrong address shows.
	if (!document.querySelector(".plain .line")) Object.assign(myBible, takeFirst(myBible, findBible(work)));

	if (window.scrollY === 0) return;
	const verses = Array.from(words.querySelectorAll<HTMLElement>("[data-v]"));
	const top = verses.find((node) => node.getBoundingClientRect().bottom > 60);
	if (top) keepStop(work, `${chapter}.${getSpan(top.dataset.v!)[0]}`);
}
