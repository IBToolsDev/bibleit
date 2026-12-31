// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { toast } from "frappe-ui";
import { type Ref, computed, reactive, ref, watch } from "vue";

import { ApiError } from "@/data/api";
import type { Bible } from "@/data/bible";
import { __ } from "@/data/translate";

/** Follows a media query. */
function media(query: string): Ref<boolean> {
	const list = window.matchMedia(query);
	const matches = ref(list.matches);
	list.addEventListener("change", () => (matches.value = list.matches));
	return matches;
}

/** Phones and tablets get sheets from below, and a wide screen gets the bar at the side and dialogs. */
export const isMobile = media("(max-width: 1023.98px)");

/** Room for two Bibles side by side, also on a tablet that lies on its side: 900px, and more with larger text in the browser. */
export const isWide = media("(min-width: 56.25em)");

/** What the words call it: this phone, and on a tablet or a computer this device. */
export const isPhone = media("(max-width: 639.98px)");

export type SheetName = "" | "goto" | "bibles" | "text" | "credit" | "share" | "you" | "device" | "language" | "erase" | "note" | "related" | "study" | "topic" | "compare" | "second" | "signin" | "mine" | "signout" | "sees" | "startplan" | "makeplan" | "goon" | "shareplan" | "reminder" | "learnverse" | "verse" | "listen" | "readers" | "timer" | GroupSheetName;
type GroupSheetName = "namegroup" | "groupreading" | "groupplan" | "reading" | "readings" | "groupverses" | "addverses" | "groupverse" | "person" | "newlink" | "invite" | "leavegroup" | "deletegroup" | "showreading";

/** The open sheet and what it is about. *name* is that of a note, a plan, a group or a topic, or the key of a memory verse.
 * *part* is what of the group: the place of a reading or of a verse, a person, or a plan for it. One is open at a time. */
export const sheet = reactive({ open: "" as SheetName, bible: null as Bible | null, passage: "", words: "", name: "", part: "" });

export function openSheet(name: SheetName, about: Partial<Omit<typeof sheet, "open">> = {}): void {
	Object.assign(sheet, about, { open: name });

	// On the first page of a visit Back would leave the app, and what was typed would go. router.ts knows this entry.
	const { state } = window.history;
	if (!state?.back && !state?.isForSheet) window.history.pushState({ ...state, isForSheet: true }, "");
}

export function closeSheet(): void {
	sheet.open = "";
}

/* A sheet comes and goes under the finger, and so do a row and the button "More". The second tap of a double tap would hit
 * what lies there now, so a tap on the same spot counts again only after a moment. A click from the keys has the detail 0. */
let lastMove = -Infinity;
let lastTap: { x: number; y: number; time: number; control: Element | null } | null = null;
const isGone = () => !!lastTap?.control && performance.now() - lastTap.time < 400 && !lastTap.control.contains(document.elementFromPoint(lastTap.x, lastTap.y));
window.addEventListener("keydown", () => (lastTap = null), true);
window.addEventListener(
	"click",
	(event) => {
		if (!event.detail) return;
		const [before, wasGone, x, y, time] = [lastTap, isGone(), event.clientX, event.clientY, performance.now()];
		lastTap = { x, y, time, control: (event.target as Element).closest("a, button") };
		if (!before || Math.hypot(x - before.x, y - before.y) >= 40 || (time - lastMove > 400 && !wasGone)) return;
		event.preventDefault();
		event.stopPropagation();
	},
	true,
);

/** What had the focus before the first sheet. A sheet gives the focus back to the sheet before it, which is gone. */
let opener: Element | null = null;
watch(
	() => sheet.open,
	(now, before) => {
		if (before) lastMove = performance.now();
		else opener = document.activeElement;
		if (now) return;
		setTimeout(() => {
			if (!sheet.open && document.activeElement === document.body && opener instanceof HTMLElement) opener.focus({ preventScroll: true });
		}, 400);
	},
	{ flush: "sync" },
);

/* Escape, or a tap beside it, closes a small window of the note editor. Frappe UI does that, and the sheet stays. A tap
 * of a finger comes in two parts. */
let smallWindow = -Infinity;
for (const type of ["keydown", "pointerdown"]) {
	window.addEventListener(type, () => document.querySelector(".editor-popover") && (smallWindow = performance.now()), true);
}
/** The person wants to leave the sheet without one of its buttons. The second press of a mouse beside the sheet that has
 * just come or shrunk means no such thing, and it comes before its click. */
export function dismissSheet(): void {
	if (performance.now() - smallWindow > 500 && !isGone()) closeSheet();
}

/** The four colors of a highlight, with their names for whoever does not see them. */
export const colors = computed(() => [
	{ value: "Yellow", label: __("Yellow") },
	{ value: "Green", label: __("Green") },
	{ value: "Blue", label: __("Blue") },
	{ value: "Pink", label: __("Pink") },
]);

/** Several colors on one verse: a stripe of each along every line. */
export function getStripes(colors: string[]): string {
	const stripes = colors.map((color, place) => `var(--${color.toLowerCase()}) ${(place * 100) / colors.length}% ${((place + 1) * 100) / colors.length}%`);
	return `linear-gradient(${stripes.join(", ")})`;
}

/** The keys of an iPhone lie over the page and do not make it smaller, so a sheet with a box makes room for them. */
const view = window.visualViewport;
const onKeys = () => document.documentElement.style.setProperty("--keys", `${Math.max(0, Math.round(window.innerHeight - view!.height - view!.offsetTop))}px`);
view?.addEventListener("resize", onKeys);
view?.addEventListener("scroll", onKeys);

/** The bars slide away on the way down the page. */
export const isBarHidden = ref(false);

let ownMove = 0;
let last = 0;

/** Move the page for the person. The bar stays, because this is nobody on the way down. */
export function moveTo(top: number): void {
	ownMove = performance.now();
	isBarHidden.value = false;
	window.scrollTo(0, top);
}

window.addEventListener(
	"scroll",
	() => {
		const top = Math.max(0, window.scrollY);
		const isNearEnd = top + window.innerHeight > document.documentElement.scrollHeight - 40;
		const isSmall = Math.abs(top - last) < 8 && !isNearEnd;
		if (isSmall && performance.now() - ownMove > 250) return;
		if (performance.now() - ownMove > 250) isBarHidden.value = top > last && top > 72 && !isNearEnd;
		last = top;
	},
	{ passive: true },
);

/** Something went wrong that the person should know about. */
export function showError(error: unknown): void {
	console.error(error);
	toast.error(getErrorText(error));
}

export function getErrorText(error: unknown): string {
	const isNoAnswer = error instanceof ApiError && error.isNoAnswer;
	return isNoAnswer ? __("This needs a signal.") : __("Something went wrong. Please try again.");
}
