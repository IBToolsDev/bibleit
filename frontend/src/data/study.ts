// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// What helps with a verse, as `bibleit/library/study.py` writes it: short notes, and articles to open. And topics, as
// `bibleit/library/topics.py` writes them: a name and its passages, to open like an article.

import { type Bible, type Work, hasStart } from "./bible.ts";
import { type Passage, readPassage } from "./passages.ts";
import { fold } from "./search.ts";

/** A work that names who made it, below what it shows. */
export interface Credited extends Work {
	credit: string;
}

/** Study notes or a dictionary of the site, as `library.get_studies` gives it. */
export interface Study extends Credited {
	title: string;
	kind: "Study notes" | "Dictionary";
}

export interface Note {
	passage: string;
	html: string;
}

/** An article that helps with a passage, by the name that opens it. */
export interface Link {
	passage: string;
	title: string;
	article: string;
}

export interface Article {
	title: string;
	html: string;
}

/** The passages stand with a space between two of them, the best one first. */
export interface Topic {
	title: string;
	passages: string;
}

/** A topic or an article of a dictionary, as `library.find_articles` gives it. */
export interface Titled {
	work: string;
	article: string;
	title: string;
}

/** The topics whose name begins with these words as whole words, so "sin" finds "Sin and Death" and no "Single". */
export function findWhole(topics: Titled[], words: string): Titled[] {
	// Their names have no apostrophes.
	const start = `${fold(words).replaceAll("'", "")} `;
	return topics.filter(({ title }) => `${fold(title)} `.startsWith(start));
}

/** The entries of a chapter that touch these verses, in their order. An article stands once. */
export function findHelp(entries: (Note | Link)[], verses: string): { notes: Note[]; links: Link[] } {
	const asked = readPassage(verses)!;
	const notes: Note[] = [];
	const links = new Map<string, Link>();
	for (const entry of entries) {
		if (!isTouching(readPassage(entry.passage)!, asked)) continue;
		if ("html" in entry) notes.push(entry);
		else if (!links.has(entry.article)) links.set(entry.article, entry);
	}
	return { notes, links: [...links.values()] };
}

/** Whether two passages of verses in the same book share a verse. */
export function isTouching(one: Passage, other: Passage): boolean {
	const [start, end] = getEnds(one);
	const [otherStart, otherEnd] = getEnds(other);
	return start <= otherEnd && otherStart <= end;
}

// No chapter has a thousand verses.
const getEnds = ({ chapter, verse, lastChapter, lastVerse }: Passage) => [chapter * 1000 + verse!, lastChapter * 1000 + lastVerse!];

/** The HTML of a note or an article for a sheet: its headings stand below the title of the article, the keyboard reaches
 * the links to other articles, a wide table moves to the side, and a passage that the Bible does not have is no link.
 * Every word in it is escaped. */
export function dressStudy(html: string, bible: Bible): string {
	return html
		.replace(/<a href="\/read\/([^"]+)">([^]*?)<\/a>/g, (link, passage, words) => (hasStart(bible, readPassage(passage)!) ? link : words))
		.replace(/<(\/?)h([23])>/g, (_tag, slash, level) => `<${slash}h${Number(level) + 2}>`)
		.replaceAll("<a data-article=", '<a role="link" tabindex="0" data-article=')
		.replaceAll("<table>", '<div class="wide" tabindex="0"><table>')
		.replaceAll("</table>", "</table></div>");
}
