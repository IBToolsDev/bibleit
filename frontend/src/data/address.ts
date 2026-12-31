// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// What an address behind /read/ shows: the same answers as `bibleit/www/read.py`, so that a link opens the same
// words with the app and without it.

import { type Bible, getBook, getFirstChapter, hasStart } from "./bible.ts";
import { findPassage } from "./names.ts";
import { OUR_WORDS, readPassage } from "./passages.ts";
import { __ } from "./translate.ts";

export interface Address {
	bible: Bible;
	/** A chapter, or verses to mark in it. */
	passage: string;
	/** The address names a passage. Otherwise the reader opens where the person stopped. */
	isAsked?: boolean;
	/** What is wrong with the address, and a way on. */
	message?: string;
	link?: { to: string; label: string };
	/** The address in its own form, for a passage that somebody typed. */
	redirect?: string;
	/** The address of a Bible alone: the list of its books. */
	showsBooks?: boolean;
}

/** *own* is the Bible of the person, and *place* the passage in it where they stopped. A guest does not see each Bible. */
export function readAddress(path: string, bibles: Bible[], own: Bible, place = getFirstChapter(own), isGuest = false): Address {
	if (!path) return { bible: own, passage: place };

	const [first, ...others] = path.split("/");
	const rest = others.join("/");
	const named = bibles.find((bible) => bible.name === first);
	if (named && !rest) return { bible: named, passage: named === own ? place : getFirstChapter(named), showsBooks: true };
	if (named) return readRest(named, rest, `/${named.name}`);
	return rest ? getMissingBible(own, first, rest, isGuest) : readRest(own, path, "");
}

function readRest(bible: Bible, text: string, base: string): Address {
	const book = getBook(bible, text);
	const passage = readPassage(book ? `${text}.${Object.keys(book.last_verses)[0]}` : text);
	if (!passage) {
		const found = findPassage(text, bible);
		return found ? { bible, passage: getFirstChapter(bible), redirect: `${base}/${found}` } : getFault(bible, __("We could not read this address."));
	}
	if (!hasStart(bible, passage)) return getFault(bible, __("The {0} has no such passage.", [bible.short_title]));
	return { bible, passage: book ? `${passage.book}.${passage.chapter}` : text, isAsked: true };
}

function getMissingBible(own: Bible, code: string, rest: string, isGuest: boolean): Address {
	if (OUR_WORDS.includes(code) || !/^[a-z0-9_-]{1,40}$/.test(code) || !readPassage(rest)) {
		return getFault(own, __("We could not read this address."));
	}
	const message = isGuest
		? __("This link is for the {0}. This site does not have it, or you need to sign in to read it.", [code.toUpperCase()])
		: __("This link is for the {0}, which is not on this site.", [code.toUpperCase()]);
	return {
		...getFault(own, message),
		link: { to: `/${own.name}/${rest}`, label: __("Open it in the {0}", [own.short_title]) },
	};
}

function getFault(bible: Bible, message: string): Address {
	return { bible, passage: getFirstChapter(bible), message };
}
