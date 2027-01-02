// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// The Bible in Hebrew and Greek, word by word, as `bibleit/library/interlinear.py` writes it.

import type { Entry, TaggedVerse } from "./strongs.ts";
import type { Credited } from "./study.ts";

/** The Hebrew Old Testament or the Greek New Testament of the site, as `library.get_interlinear` gives it. */
export interface Interlinear extends Credited {
	language: string;
}

/** A word, how to say it, what it means there, its number in the dictionary or "", and the places of its forms in the
 * list of all forms. */
export type Original = [word: string, say: string, meaning: string, number: string, ...forms: number[]];

/** The part of a chapter. `kjv` has the verses in which the Greek text behind the KJV has other words. */
export interface OriginalChapter {
	verses: Record<string, Original[]>;
	kjv: Record<string, Original[]>;
}

/** A verse of a Bible with the words that it translates, each with the name that opens it, such as "JHN.3.16#2". */
export interface StudiedVerse extends TaggedVerse {
	originals: { article: string; word: Original }[];
}

/** A word that somebody opened, with its forms, and what the dictionary says about it when the site has one. */
export interface OriginalWord {
	word: string;
	lang: string;
	say: string;
	meaning: string;
	forms: [name: string, explanation: string][];
	number: string;
	entry?: Entry;
}

/** The words of a verse in the text behind this Bible. Verse 0 is the title of a psalm. */
export function getOriginals({ verses, kjv }: OriginalChapter, bible: string, verse: number): Original[] {
	return (bible === "kjv" ? kjv[verse] : undefined) ?? verses[verse] ?? [];
}

/** The words of verses that follow each other, with their names. *chapter* is a passage such as "JHN.3". */
export function nameOriginals(part: OriginalChapter, bible: string, chapter: string, first: number, last: number): StudiedVerse["originals"] {
	const verses = Array.from({ length: last - first + 1 }, (_, index) => first + index);
	return verses.flatMap((verse) => getOriginals(part, bible, verse).map((word, place) => ({ article: `${chapter}.${verse}#${place}`, word })));
}

/** The chapter, the verse and the place in a name such as "JHN.3.16#2". */
export function readName(article: string): { chapter: string; verse: number; place: number } {
	const [book, chapter, verse, place] = article.split(/[.#]/);
	return { chapter: `${book}.${chapter}`, verse: Number(verse), place: Number(place) };
}
