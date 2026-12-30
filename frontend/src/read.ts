// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import type { RouteLocationRaw } from "vue-router";

import { type Bible, getChapter, getFirstChapter, hasStart } from "@/data/bible";
import { getSpan } from "@/data/dress";
import { readPassage } from "@/data/passages";
import { place } from "@/data/settings";

/** The verses on the screen of Read. */
export const getVerseNodes = (): HTMLElement[] => Array.from(document.querySelectorAll<HTMLElement>(".scripture [data-v]"));

/** The way from an open passage to the same words in another Bible: the page stays at the verses of the address while
 * they are in sight, else at the verse at the top. A Bible without this chapter opens at its first one. */
export function getWay(bible: Bible, passage: string): RouteLocationRaw {
	const asked = readPassage(passage)!;
	if (!hasStart(bible, asked)) return `/${bible.name}/${getFirstChapter(bible)}`;

	const path = `/${bible.name}/${passage}`;
	const isRead = place.passage && getChapter(place.passage) === getChapter(passage);
	const start = asked.verse && getVerseNodes().find((node) => getSpan(node.dataset.v!)[1] >= asked.verse!);
	const top = start ? start.getBoundingClientRect().top : -1;
	if (!isRead || (top >= 0 && top < window.innerHeight)) return path;
	return { path, state: { place: { work: bible.name, passage: place.passage } } };
}
