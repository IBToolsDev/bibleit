// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import type { Bible } from "./bible.ts";

/** The Bible of the person on this device. The app never changes it for them. */
export interface MyBible {
	/** Its code, or "" while nothing is known. */
	work: string;
	/** For the day when it is no longer on the site. */
	short_title: string;
	/** Whether the person chose it on this device. Else they only began to read in it, or it is the one of their account. */
	isChosen: boolean;
}

export const choose = (bible: Bible): MyBible => ({ work: bible.name, short_title: bible.short_title, isChosen: true });

/** The first Bible in which somebody reads a chapter becomes theirs. */
export const takeFirst = (mine: MyBible, bible: Bible | undefined): MyBible => (mine.work || !bible ? mine : { ...choose(bible), isChosen: false });

/** The Bible of the account counts until the person chooses one on this device. */
export const takeAccount = (mine: MyBible, bible: Bible | undefined): MyBible => (mine.isChosen || !bible ? mine : { ...choose(bible), isChosen: false });

/** Whether to ask "Which Bible do you read?": of somebody "new", or because the Bible of the person is "gone". */
export function getQuestion(mine: MyBible, bibles: Bible[], startingBible: string | null): "" | "new" | "gone" {
	const isHere = (code: string | null) => bibles.some((bible) => bible.name === code);
	if (!bibles.length || isHere(mine.work)) return "";
	if (mine.work) return "gone";
	return bibles.length > 1 && !isHere(startingBible) ? "new" : "";
}

/** By title, as the page of the server sorts them. The ones in *language* come first. */
export function sortBibles(bibles: Bible[], language = ""): Bible[] {
	const isOther = (bible: Bible) => Number(bible.language !== language);
	return [...bibles].sort((a, b) => isOther(a) - isOther(b) || (a.title < b.title ? -1 : 1));
}

/** The name of the language of a Bible in that language, such as "Español". */
export function getLanguageName({ language }: Bible): string {
	try {
		const name = new Intl.DisplayNames([language], { type: "language" }).of(language)!;
		return name.charAt(0).toLocaleUpperCase(language) + name.slice(1);
	} catch {
		// The code is typed by hand in the desk, and no language is called "en_US".
		return language;
	}
}
