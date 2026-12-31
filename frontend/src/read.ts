// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import type { LocationQuery, RouteLocationNormalizedLoaded, RouteLocationRaw } from "vue-router";

import { type Bible, getChapter, getFirstChapter, hasStart } from "@/data/bible";
import { findBible, getOwnBible } from "@/data/boot";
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

/** The address of a passage in the Bible of the person. While they can read none, the page there says why. */
export const getOwnAddress = (passage: string): string => [getOwnBible() ? `/${getOwnBible()!.name}` : "", passage].join("/");

/** The way from a sheet to a passage in the Bible that the sheet is about. Two Bibles side by side keep their places, also
 * when that is the second one. The words of a search stay behind. */
export function getLinkWay(bible: Bible, passage: string, { params, query: { with: second } }: RouteLocationNormalizedLoaded): RouteLocationRaw {
	const first = second === bible.name ? (findBible([params.address].flat()[0]) ?? getOwnBible())! : bible;
	// Forced, so that the page also moves back to a passage that it already has as its address.
	return { path: `/${first.name}/${passage}`, query: second ? { with: second } : {}, force: true };
}
