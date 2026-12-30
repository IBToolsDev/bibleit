// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { type UseStore, clear, createStore, get as read, getMany, promisifyRequest, set, setMany } from "idb-keyval";
import { reactive, ref, watch } from "vue";

import { get, isOffline } from "./api";
import { type Bible, type Work, getChapter } from "./bible";
import { boot } from "./boot";
import { undress } from "./dress";
import { BOOKS, readPassage } from "./passages";
import { type Found, getSearchText, searchBible } from "./search";
import { keep, readKept } from "./settings";
import { getQuote, getWords } from "./words";

/**
 * The words of the Bibles on this phone, in IndexedDB. A key such as "kjv/JHN.3" holds a chapter with the version of
 * its Bible. "books" holds the version of each book that is here as a whole, under a name such as "kjv/JHN".
 */
const database = createStore("bibleit-library", "chapters");
// Async, because a browser that refuses its storage throws at once, and every caller expects a promise.
const store: UseStore = async (mode, callback) => database(mode, callback);

interface Chapter {
	html: string;
	version: number;
}

/** Chapters with their keys, as the storage takes them. */
type Loaded = [string, Chapter][];

/** The chapters of this visit. They also serve a browser that refuses its storage. */
const chapters = new Map<string, Chapter>();

/** The books that are on their way, or that came and the browser has not taken yet, by code, book and version. */
const waiting = new Map<string, Promise<Loaded>>();

type Books = Record<string, number>;
const books = reactive<Books>({});

/** The codes of the Bibles that the person wants on this phone as a whole. */
export const wanted = reactive(new Set<string>(readKept<string[]>("bibleit-wanted") ?? []));
watch(wanted, () => keep("bibleit-wanted", [...wanted]));

/** Whether the whole book is on this phone, with the newest text. */
export function hasBook(bible: Work, book: string): boolean {
	return books[`${bible.name}/${book}`] === bible.version;
}

export function hasWholeBible(bible: Bible): boolean {
	return bible.books.every((book) => hasBook(bible, book.code));
}

/** A chapter on this phone. The storage can be refused. */
async function readChapter(key: string): Promise<Chapter | undefined> {
	return chapters.get(key) ?? (await read<Chapter>(key, store).catch(() => undefined));
}

/** Whether a chapter such as "JHN.3" opens with no signal. */
export async function hasChapter(bible: Work, chapter: string): Promise<boolean> {
	return Boolean(await readChapter(`${bible.name}/${chapter}`));
}

/** Get the newest text of one chapter, without the rest of its book. */
export async function keepChapter(bible: Work, chapter: string): Promise<void> {
	const kept = await readChapter(`${bible.name}/${chapter}`);
	if (kept?.version !== bible.version) await setMany(await loadPassage(bible, chapter, 20), store).catch(() => {});
}

/** The HTML of a chapter such as "JHN.3": from this phone, else from the server. Its book then comes behind it. */
export async function loadChapter(bible: Work, chapter: string): Promise<string> {
	const key = `${bible.name}/${chapter}`;
	const kept = await readChapter(key);
	const book = chapter.split(".")[0];
	if (kept?.version === bible.version) {
		if (!isOffline.value) loadBook(bible, book).catch(() => {});
		return kept.html;
	}

	try {
		await setMany(await loadPassage(bible, chapter, 20), store).catch(() => {});
	} catch (error) {
		// An older text is better than none.
		if (kept) return kept.html;
		throw error;
	}
	loadBook(bible, book).catch(() => {});
	return chapters.get(key)!.html;
}

/** The words of a passage, when all its chapters are on this phone. */
export async function getKeptWords(bible: Bible, passage: string): Promise<string | undefined> {
	const asked = readPassage(passage)!;
	const pages = new Map<number, string>();
	for (let number = asked.chapter; number <= asked.lastChapter; number++) {
		const kept = await readChapter(`${bible.name}/${asked.book}.${number}`);
		if (!kept) return undefined;
		pages.set(number, kept.html);
	}
	return getQuote(getWords(pages, asked));
}

/** So many passages the server answers at once. */
const MOST_PASSAGES = 20;

/** The words of passages: from this phone, and the rest from the server. A verse that the Bible does not have has "".
 * What no answer came for is left out, and so is a whole chapter that is not here, because the server gives only verses. */
export async function loadWords(bible: Bible, passages: string[]): Promise<Record<string, string>> {
	const kept = await Promise.all(passages.map(async (passage) => [passage, await getKeptWords(bible, passage)] as const));
	const words = Object.fromEntries(kept.filter(([, found]) => found !== undefined)) as Record<string, string>;
	const missing = passages.filter((passage) => !(passage in words) && readPassage(passage)!.verse);
	for (let start = 0; start < missing.length; start += MOST_PASSAGES) {
		const asked = missing.slice(start, start + MOST_PASSAGES);
		const params = { work: bible.name, passages: asked.join(" ") };
		const answer = await get<Record<string, string>>("library.get_passages", params).catch(() => undefined);
		if (answer) for (const passage of asked) words[passage] = getQuote(answer[passage] ?? "");
	}
	return words;
}

/** The passages that shed light on the first verse of this one, the best first. */
export async function loadRelated(passage: string): Promise<string[]> {
	const lists: Record<string, string> = JSON.parse(await loadChapter(boot.cross_references!, getChapter(passage)));
	return lists[readPassage(passage)!.verse!]?.split(" ") ?? [];
}

/** Get the related passages of a book behind the chapter that somebody reads, so that they are there with no signal. */
export async function keepRelated(chapter: string): Promise<void> {
	const book = chapter.split(".")[0];
	if (boot.cross_references && BOOKS.includes(book)) await loadBook(boot.cross_references, book);
}

/** Change chapters and the list of whole books in one step or not at all, so no book counts without its chapters. */
function write(change: (rows: IDBObjectStore) => void, changeList: (list: Books) => Books): Promise<void> {
	return store("readwrite", (rows) => {
		change(rows);
		// Another window can change the list at the same time.
		const list = rows.get("books");
		list.onsuccess = () => rows.put(changeList(list.result ?? {}), "books");
		return promisifyRequest(rows.transaction);
	});
}

/** Get a whole book, unless it is here. This fails when the browser has no room for it. The next call then tries again
 * with what came, and asks the server for nothing. */
export async function loadBook(bible: Work, book: string): Promise<void> {
	if (hasBook(bible, book)) return;
	const key = `${bible.name}/${book}`;
	const place = `${key}/${bible.version}`;
	const coming = waiting.get(place) ?? loadPassage(bible, book, 120);
	waiting.set(place, coming);
	// Whoever deletes the Bible takes its books out, so none of them comes after it.
	const isWaiting = () => waiting.get(place) === coming;

	const loaded = await coming.catch((error) => {
		if (isWaiting()) waiting.delete(place);
		throw error;
	});
	if (!isWaiting()) return;
	const [[, { version }]] = loaded;
	await write(
		(rows) => loaded.forEach(([name, chapter]) => rows.put(chapter, name)),
		(list) => ({ ...list, [key]: version }),
	);
	if (!isWaiting()) return;
	books[key] = version;
	waiting.delete(place);
}

/** Get a chapter or a book from the server, for this visit. */
async function loadPassage(bible: Work, passage: string, seconds: number): Promise<Loaded> {
	const params = { work: bible.name, passage };
	const answer = await get<{ version: number; chapters: Record<string, string> }>("library.get_chapters", params, seconds);
	const loaded: Loaded = Object.entries(answer.chapters).map(([chapter, html]) => [
		`${bible.name}/${chapter}`,
		{ html, version: answer.version },
	]);
	for (const [key, chapter] of loaded) chapters.set(key, chapter);
	return loaded;
}

/** True while wanted Bibles are on their way to this phone. */
export const isLoading = ref(false);
/** The person can want a second Bible while the first one loads. */
let isAskedAgain = false;

/** Load what is missing of the Bibles that the person wants, book by book. It goes on where it stopped. */
export async function loadWanted(): Promise<void> {
	isAskedAgain = true;
	if (isLoading.value) return;
	isLoading.value = true;
	try {
		while (isAskedAgain) {
			isAskedAgain = false;
			await loadMissing();
		}
	} finally {
		isLoading.value = false;
	}
}

async function loadMissing(): Promise<void> {
	for (const bible of boot.bibles) {
		for (const book of bible.books) {
			if (wanted.has(bible.name)) await loadBook(bible, book.code);
		}
	}
	if (wanted.size) for (const book of BOOKS) await keepRelated(book);
}

/** What a search in a whole Bible needs. It stays for this visit, because making it takes a moment. */
interface Searched {
	key: string;
	pages: Map<string, string>;
	texts: [string, string][];
}
let searched: Searched | undefined;

/** Search a Bible: here when the whole Bible is on this phone, else on the server. */
export async function searchLibrary(bible: Bible, question: string, options: { together?: boolean; book?: string; offset?: number }): Promise<Found> {
	// When the phone has lost a chapter, the server answers.
	const pages = hasWholeBible(bible) ? await loadPages(bible).catch(() => undefined) : undefined;
	if (pages) return searchBible(pages.texts, (chapter) => pages.pages.get(chapter)!, question, options);

	const { together, book, offset } = options;
	const params: Record<string, string> = { work: bible.name, question, offset: String(offset ?? 0) };
	if (together !== undefined) params.together = together ? "1" : "0";
	if (book) params.book = book;
	return get<Found>("library.search", params);
}

async function loadPages(bible: Bible): Promise<Searched> {
	const key = `${bible.name}/${bible.version}`;
	if (searched?.key === key) return searched;

	const names = bible.books.flatMap((book) => Object.keys(book.last_verses).map((number) => `${book.code}.${number}`));
	const kept = await getMany<Chapter>(names.map((name) => `${bible.name}/${name}`), store);
	const pages = new Map(names.map((name, place) => [name, kept[place]!.html]));
	return (searched = { key, pages, texts: Array.from(pages, ([name, html]) => [name, getSearchText(html)]) });
}

/** Delete a Bible from this phone. */
export async function deleteBible(code: string): Promise<void> {
	wanted.delete(code);
	searched = undefined;
	for (const key of Object.keys(books)) if (isOf(code, key)) delete books[key];
	for (const map of [chapters, waiting]) for (const key of map.keys()) if (isOf(code, key)) map.delete(key);

	await write(
		(rows) => rows.delete(IDBKeyRange.bound(`${code}/`, `${code}/\uffff`)),
		(list) => Object.fromEntries(Object.entries(list).filter(([key]) => !isOf(code, key))),
	);
}

/** Delete every Bible from this phone. */
export async function eraseLibrary(): Promise<void> {
	wanted.clear();
	await clear(store);
}

const isOf = (code: string, key: string) => key.startsWith(`${code}/`);

/** Take the chapter that the server wrote into the page, and find what this phone has. */
export async function startLibrary(): Promise<void> {
	const page = document.querySelector<HTMLElement>(".scripture[data-chapter]");
	if (page) {
		const { chapter, version } = page.dataset;
		chapters.set(chapter!, { html: undress(page.innerHTML), version: Number(version) });
		set(chapter!, chapters.get(chapter!), store).catch(() => {});
	}

	Object.assign(books, await read<Books>("books", store).catch(() => undefined));
	watch(() => [boot.bibles, boot.cross_references], deleteGone, { immediate: true });
}

/** What is no longer on the site goes from the phone too. */
function deleteGone(): void {
	const here = [...boot.bibles.map((bible) => bible.name), boot.cross_references?.name];
	const kept = new Set(Object.keys(books).map((key) => key.split("/")[0]));
	for (const code of kept) if (!here.includes(code)) deleteBible(code).catch(() => {});
}
