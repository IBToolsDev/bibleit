// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import type { LocationQuery, RouteLocationRaw } from "vue-router";

import { type Bible, getChapter, getFirstChapter, hasStart } from "@/data/bible";
import { getSpan } from "@/data/dress";
import { readPassage } from "@/data/passages";
import { place } from "@/data/settings";

/** The words on the screen of Read, of one Bible or of two. */
export const getWordsBox = () => document.querySelector<HTMLElement>(".scripture");

/** Their verses. Of two Bibles side by side, first a verse of the one, then the same verse of the other. */
export const getVerseNodes = (): HTMLElement[] => Array.from(document.querySelectorAll<HTMLElement>(".scripture [data-v]"));

/** The way from an open passage to the same words in another Bible: the page stays at the verses of the address while
 * they are in sight, else at the verse at the top. A Bible without this chapter opens at its first one. A second Bible
 * beside the open one, *from*, stays, and when it is this one, the two change places. */
export function getWay(bible: Bible, passage: string, from: Bible, { with: second }: LocationQuery): RouteLocationRaw {
	const asked = readPassage(passage)!;
	const query = second ? { with: second === bible.name ? from.name : second } : {};
	if (!hasStart(bible, asked)) return { path: `/${bible.name}/${getFirstChapter(bible)}`, query };

	const path = `/${bible.name}/${passage}`;
	const isRead = place.passage && getChapter(place.passage) === getChapter(passage);
	const start = asked.verse && getVerseNodes().find((node) => getSpan(node.dataset.v!)[1] >= asked.verse!);
	const top = start ? start.getBoundingClientRect().top : -1;
	if (!isRead || (top >= 0 && top < window.innerHeight)) return { path, query };
	return { path, query, state: { place: { work: bible.name, passage: place.passage } } };
}
