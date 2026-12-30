// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { toast } from "frappe-ui";
import { type Ref, computed, reactive, ref } from "vue";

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

/** What the words call it: this phone, and on a tablet or a computer this device. */
export const isPhone = media("(max-width: 639.98px)");

export type SheetName = "" | "goto" | "text" | "credit" | "share" | "you" | "device" | "erase" | "note" | "related" | "signin" | "mine" | "signout" | "sees" | "startplan" | "makeplan" | "goon" | "shareplan" | "reminder" | "learnverse" | "verse";

/** The open sheet and what it is about. *name* is that of a note or of a plan, or the key of a memory verse. One is open at a time. */
export const sheet = reactive({ open: "" as SheetName, bible: null as Bible | null, passage: "", words: "", name: "" });

export function openSheet(name: SheetName, about: Partial<Omit<typeof sheet, "open">> = {}): void {
	Object.assign(sheet, about, { open: name });

	// On the first page of a visit Back would leave the app, and what was typed would go. router.ts knows this entry.
	const { state } = window.history;
	if (!state?.back && !state?.isForSheet) window.history.pushState({ ...state, isForSheet: true }, "");
}

export function closeSheet(): void {
	sheet.open = "";
}

/* Escape, or a tap beside it, closes a small window of the note editor. Frappe UI does that, and the sheet stays. A tap
 * of a finger comes in two parts. */
let smallWindow = -Infinity;
for (const type of ["keydown", "pointerdown"]) {
	window.addEventListener(type, () => document.querySelector(".editor-popover") && (smallWindow = performance.now()), true);
}
/** The person wants to leave the sheet without one of its buttons. */
export function dismissSheet(): void {
	if (performance.now() - smallWindow > 500) closeSheet();
}

/** The four colors of a highlight, with their names for whoever does not see them. */
export const colors = computed(() => [
	{ value: "Yellow", label: __("Yellow") },
	{ value: "Green", label: __("Green") },
	{ value: "Blue", label: __("Blue") },
	{ value: "Pink", label: __("Pink") },
]);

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
	toast.error(__("Something went wrong. Please try again."));
}
