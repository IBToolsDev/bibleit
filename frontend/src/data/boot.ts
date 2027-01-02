// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { reactive } from "vue";

import { get } from "./api";
import type { Bible } from "./bible";
import type { Interlinear } from "./interlinear";
import { sortBibles } from "./mybible";
import { setNamesLanguage } from "./names";
import { keep, myBible, readKept } from "./settings";
import { type OriginalWords, getLanguage } from "./strongs";
import type { Credited, Study } from "./study";
import { setTranslations } from "./translate";

/** What `bibleit.api.boot.get_boot` answers. Nothing private is in it, so the phone keeps a copy. */
export interface Boot {
	bibles: Bible[];
	/** The lists of related passages, when the site has them. A kept copy from before them has no such field. */
	cross_references?: Credited | null;
	/** The topics with their passages, when the site has them. A kept copy from before them has no such field. */
	topics?: Credited | null;
	/** The study notes and the dictionaries. A kept copy from before them has no such field. */
	studies?: Study[];
	/** The Hebrew and Greek words, when the site has them and their Bible. A kept copy from before them has no such field. */
	words?: OriginalWords | null;
	/** The Hebrew and the Greek text word by word. A kept copy from before them has no such field. */
	interlinear?: Interlinear[];
	/** The code of the Bible for new readers, when the site has chosen one. */
	starting_bible: string | null;
	can_add_bibles: boolean;
	/** Whether people can make an account themselves, which needs a site that sends email. */
	can_sign_up: boolean;
	manual_url: string;
	lang: string;
	/** What the app speaks. A kept copy from before the choice has no such field. */
	languages?: { name: string; title: string }[];
	rtl: boolean;
	translations: Record<string, string>;
}

const KEPT = "bibleit-boot";

export const boot = reactive({ bibles: [] }) as unknown as Boot;

/** Start with the copy on this phone, and get a new one behind it. Without a copy, wait for the server. */
export async function loadBoot(): Promise<void> {
	const kept = readKept<Boot>(KEPT);
	if (!kept) return applyBoot(await get<Boot>("boot.get_boot"));

	applyBoot(kept);
	refreshBoot()
		.then(() => {
			// Words that are on the screen do not change by themselves. A phone that keeps nothing would do this forever.
			if (boot.lang !== kept.lang && readKept<Boot>(KEPT)?.lang === boot.lang) window.location.reload();
		})
		.catch(() => {});
}

export async function refreshBoot(): Promise<void> {
	applyBoot(await get<Boot>("boot.get_boot"));
}

/** Go on with these Bibles only. */
export const keepBibles = (bibles: Bible[]): void => applyBoot({ ...boot, bibles });

// Signing out in one window counts in all of them.
window.addEventListener("storage", (event) => {
	const kept = event.key === KEPT && readKept<Boot>(KEPT);
	if (kept) boot.bibles = kept.bibles;
});

function applyBoot(loaded: Boot): void {
	Object.assign(boot, loaded);
	myBible.short_title = findBible(myBible.work)?.short_title ?? myBible.short_title;
	setTranslations(loaded.translations);
	setNamesLanguage(loaded.lang);
	document.documentElement.lang = loaded.lang;
	document.documentElement.dir = loaded.rtl ? "rtl" : "ltr";
	keep(KEPT, loaded);
}

export const findBible = (code: string | null | undefined): Bible | undefined => boot.bibles.find((bible) => bible.name === code);

/** Whether a word of this Bible opens the Hebrew or Greek word behind it. */
export const hasNumbers = (bible: Bible): boolean => boot.words?.bible === bible.name;

/** The Hebrew or Greek text that has these verses word by word, when the site has it. */
export function findInterlinear(passage: string): Interlinear | undefined {
	const language = getLanguage(passage) === "Greek" ? "grc" : "he";
	return boot.interlinear?.find((work) => work.language === language);
}

/** Whether the site has the Hebrew or Greek words of these verses. */
export const hasOriginalWords = (bible: Bible, passage: string): boolean => hasNumbers(bible) || Boolean(findInterlinear(passage));

/** The Bibles in the order of the sheet Bibles: the language of the app first, then by title. */
export const listBibles = (): Bible[] => sortBibles(boot.bibles, boot.lang.split("-")[0]);

/** The Bible of the person. While there is none, the one for new readers, else the first one that the site added. */
export function getOwnBible(): Bible | undefined {
	return findBible(myBible.work) ?? findBible(boot.starting_bible) ?? boot.bibles[0];
}
