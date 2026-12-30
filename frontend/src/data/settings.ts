// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { reactive, ref, watch, watchEffect } from "vue";

import type { MyBible } from "./mybible";

// What stays on this device. When the browser refuses its storage, the values last until the page closes.

/** The sizes of the words of a Bible, in pixels. */
export const SIZES = [16, 18, 20, 23, 27, 32];

export function readKept<T>(key: string): T | null {
	try {
		return JSON.parse(localStorage.getItem(key) ?? "null");
	} catch {
		return null;
	}
}

/** False when there is no storage, or a full one. */
export function keep(key: string, value: unknown): boolean {
	try {
		localStorage.setItem(key, JSON.stringify(value));
		return true;
	} catch {
		return false;
	}
}

/** The text settings. */
export const text = reactive({ size: 20, lines: false, red: false, ...readKept<object>("bibleit-text") });
watch(text, () => keep("bibleit-text", text));
watch(
	() => text.size,
	(size) => document.documentElement.style.setProperty("--size", `${size}px`),
	{ immediate: true },
);

export type Scheme = "light" | "dark" | "system";
const SYSTEM_IS_DARK = window.matchMedia("(prefers-color-scheme: dark)");
const systemIsDark = ref(SYSTEM_IS_DARK.matches);
SYSTEM_IS_DARK.addEventListener("change", () => (systemIsDark.value = SYSTEM_IS_DARK.matches));

/** Light, dark, or as the phone. Not with Frappe UI's useColorScheme, which stops where the storage is refused. */
export const scheme = ref<Scheme>(readKept<Scheme>("bibleit-colors") ?? "system");
watch(scheme, () => keep("bibleit-colors", scheme.value));
watchEffect(() => {
	const isDark = scheme.value === "dark" || (scheme.value === "system" && systemIsDark.value);
	document.documentElement.dataset.theme = isDark ? "dark" : "light";
});

/** Where the person stopped: the code of the Bible, and the verse at the top of the screen, such as "JHN.3.16". */
export const place = reactive({ work: "", passage: "", ...readKept<object>("bibleit-place") });
watch(place, () => keep("bibleit-place", place));

/** My Bible. Whoever read here before the app kept it has it from their place. */
export const myBible = reactive<MyBible>({ work: place.work, short_title: "", isChosen: false, ...readKept<object>("bibleit-bible") });
watch(myBible, () => keep("bibleit-bible", myBible), { immediate: true });
// Another window must not write over a choice.
window.addEventListener("storage", (event) => event.key === "bibleit-bible" && Object.assign(myBible, readKept("bibleit-bible")));

/** Where the person stopped on this page of the browser's history, so that Back and a reload return to the verse. */
export const getStop = (): typeof place | undefined => window.history.state?.place;
export function keepStop(work: string, passage: string): void {
	Object.assign(place, { work, passage });
	window.history.replaceState({ ...window.history.state, place: { work, passage } }, "");
}
