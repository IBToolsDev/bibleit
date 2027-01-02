// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { type UseStore, clear, createStore, get as read, getMany, keys, promisifyRequest, set, setMany } from "idb-keyval";
import { reactive, ref, watch } from "vue";

import { ApiError, get, isOffline } from "./api";
import { type Bible, type Work, getChapter, needsAccount } from "./bible";
import { boot, findBible, findInterlinear, hasNumbers, keepBibles } from "./boot";
import { getSpan, undress } from "./dress";
import { type Interlinear, type OriginalChapter, type OriginalWord, type StudiedVerse, getOriginals, nameOriginals, readName } from "./interlinear";
import { BOOKS, readPassage } from "./passages";
import { type Found, fold, getSearchText, searchBible } from "./search";
import { keep, myBible, readKept } from "./settings";
import { type Entry, type Place, cutWords } from "./strongs";
import { type Article, type Link, type Note, type Study, type Titled, findHelp } from "./study";
import { getQuote, getVerses, getWords } from "./words";

/**
 * The words of the Bibles on this phone, and what helps with them, in IndexedDB. A key such as "kjv/JHN.3" holds a
 * chapter with the version of its Bible, and "tyndale-notes/article.TheWorld" an article. "books" holds the version
 * of each book that is here as a whole, under a name such as "kjv/JHN".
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

/** What the server gives of a work. */
interface Answer {
	version: number;
	chapters: Record<string, string>;
}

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

/** What the site has to help with the words of a Bible. */
const getHelps = (): Work[] => [boot.cross_references, ...(boot.studies ?? [])].filter((work) => work != null);

/** Everything that the site has. Topics and the words behind a Bible come one by one, when somebody opens them. */
const getWorks = (): Work[] => [...boot.bibles, ...getHelps(), boot.topics, boot.words, ...(boot.interlinear ?? [])].filter((work) => work != null);

/** Whether the site still has a work. A phone keeps no other one. */
const isHere = (code: string): boolean => getWorks().some((work) => work.name === code);

/** Whether everything that helps with a book is on this phone. */
export function hasHelps(book: string): boolean {
	return !BOOKS.includes(book) || getHelps().every((work) => hasBook(work, book));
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
	if (kept?.version !== bible.version) await loadAlone(bible, chapter);
}

/** The HTML of a chapter such as "JHN.3". Its book then comes behind it. */
export async function loadChapter(bible: Work, chapter: string): Promise<string> {
	const html = await loadPart(bible, chapter);
	if (!isOffline.value) loadBook(bible, chapter.split(".")[0]).catch(() => {});
	return html;
}

/** A chapter, or an article such as "article.TheWorld": from this phone, else from the server. */
async function loadPart(work: Work, name: string): Promise<string> {
	const key = `${work.name}/${name}`;
	const kept = await readChapter(key);
	if (kept?.version === work.version) return kept.html;

	try {
		await loadAlone(work, name);
	} catch (error) {
		// An older text is better than none.
		if (kept) return kept.html;
		throw error;
	}
	return chapters.get(key)!.html;
}

/** Get a chapter or an article without the rest of its book. A Bible that left the start data in the meantime, because
 * somebody signed out, leaves nothing here. */
async function loadAlone(work: Work, name: string): Promise<void> {
	const loaded = await loadPassage(work, name, 20);
	if (isHere(work.name)) await setMany(loaded, store).catch(() => {});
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
	const groups = Array.from({ length: Math.ceil(missing.length / MOST_PASSAGES) }, (_one, place) => missing.slice(place * MOST_PASSAGES, (place + 1) * MOST_PASSAGES));
	await Promise.all(
		groups.map(async (asked) => {
			const params = { work: bible.name, passages: asked.join(" ") };
			const answer = await get<Record<string, string>>("library.get_passages", params).catch(() => undefined);
			if (answer) for (const passage of asked) words[passage] = getQuote(answer[passage] ?? "");
		}),
	);
	return words;
}

/** The passages that shed light on the first verse of this one, the best first. */
export async function loadRelated(passage: string): Promise<string[]> {
	const lists: Record<string, string> = JSON.parse(await loadChapter(boot.cross_references!, getChapter(passage)));
	return lists[readPassage(passage)!.verse!]?.split(" ") ?? [];
}

/** The notes and the articles of a work that help with verses of one chapter. */
export async function loadHelp(work: Study, passage: string): Promise<{ notes: Note[]; links: Link[] }> {
	return findHelp(JSON.parse(await loadChapter(work, getChapter(passage))), passage);
}

/** The topics and the articles of dictionaries whose title begins with these words, the best ones first. They need a
 * signal, and without one there are none. */
export async function findArticles(question: string): Promise<Titled[]> {
	const hasTitles = boot.topics || boot.studies?.some((work) => work.kind === "Dictionary");
	if (!hasTitles || isOffline.value || fold(question).length < 2) return [];
	return get<Titled[]>("library.find_articles", { question }).catch(() => []);
}

/** An article or a topic, by its name. The code of a book is the name of its introduction, and a number that of an entry. */
export async function loadArticle<T = Article>(work: Work, article: string): Promise<T> {
	return JSON.parse(await loadPart(work, `article.${article}`));
}

/** Verses of one chapter of a Bible with the Hebrew or Greek words behind them, as far as the site has these: the words of
 * the Bible that open one, and the text itself. Before the first verse of a psalm comes its title, as verse 0. */
export async function loadStudied(bible: Bible, passage: string): Promise<StudiedVerse[]> {
	const chapter = getChapter(passage);
	const { verse, lastVerse } = readPassage(passage)!;
	const text = findInterlinear(passage);
	const [html, places, part] = await Promise.all([
		loadPart(bible, chapter),
		hasNumbers(bible) ? loadPart(boot.words!, chapter) : "{}",
		text ? loadPart(text, chapter) : '{"verses": {}, "kjv": {}}',
	]);
	const tagged: Record<string, Place[]> = JSON.parse(places);
	const originals: OriginalChapter = JSON.parse(part);

	const verses = Array.from(getVerses(html)).flatMap(([number, text]) => {
		const [first, last] = getSpan(number);
		if (last < verse! || first > lastVerse!) return [];
		const words = getQuote(text);
		return [{ number, words, pieces: cutWords(words, tagged[number] ?? []), originals: nameOriginals(originals, bible.name, chapter, first, last) }];
	});
	const title = verse === 1 ? nameOriginals(originals, bible.name, chapter, 0, 0) : [];
	return title.length ? [{ number: "0", words: "", pieces: [], originals: title }, ...verses] : verses;
}

/** A word of the Hebrew or Greek text by its name, such as "JHN.3.16#2". */
export async function loadOriginal(work: Interlinear, bible: Bible, article: string): Promise<OriginalWord> {
	const { chapter, verse, place } = readName(article);
	const [part, list] = await Promise.all([loadPart(work, chapter), loadPart(work, "article.forms")]);
	const [word, say, meaning, number, ...forms] = getOriginals(JSON.parse(part), bible.name, verse)[place];
	const entry = number && boot.words ? await loadArticle<Entry>(boot.words, number) : undefined;
	const names: OriginalWord["forms"] = JSON.parse(list);
	return { word, lang: work.language, say, meaning, number, entry, forms: forms.map((form) => names[form]) };
}

/** Get what helps with a book behind the chapter that somebody reads, so that it is there with no signal. It comes in
 * one answer, because everyone in a church can have one address, and the server gives an address only so many a minute. */
export async function keepHelps(chapter: string): Promise<void> {
	const book = chapter.split(".")[0];
	if (!BOOKS.includes(book)) return;
	const helps = getHelps().filter((work) => !hasBook(work, book));
	const missing = helps.filter((work) => !waiting.has(getPlace(work, book)));
	if (missing.length) {
		const works = missing.map((work) => work.name).join(" ");
		const coming = get<Record<string, Answer>>("library.get_helps", { works, book }, 120);
		for (const work of missing) waiting.set(getPlace(work, book), coming.then((answer) => take(work, answer[work.name])));
	}
	await Promise.all(helps.map((work) => loadBook(work, book)));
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

const getPlace = (work: Work, book: string) => `${work.name}/${book}/${work.version}`;

/** Get a whole book, unless it is here. This fails when the browser has no room for it. The next call then tries again
 * with what came, and asks the server for nothing. */
export async function loadBook(bible: Work, book: string): Promise<void> {
	if (hasBook(bible, book)) return;
	const key = `${bible.name}/${book}`;
	const place = getPlace(bible, book);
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

/** Get a chapter or a book from the server. */
async function loadPassage(bible: Work, passage: string, seconds: number): Promise<Loaded> {
	return take(bible, await get<Answer>("library.get_chapters", { work: bible.name, passage }, seconds));
}

/** Take what came of a work for this visit. */
function take(work: Work, answer: Answer): Loaded {
	const loaded: Loaded = Object.entries(answer.chapters).map(([chapter, html]) => [`${work.name}/${chapter}`, { html, version: answer.version }]);
	for (const [key, chapter] of loaded) chapters.set(key, chapter);
	return loaded;
}

/** True while wanted Bibles are on their way to this phone. */
export const isLoading = ref(false);
/** The person can want a second Bible while the first one loads. */
let isAskedAgain = false;
let nextTry = 0;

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
	} catch (error) {
		// With a signal nothing else would start it again. The server can refuse an address for a minute.
		clearTimeout(nextTry);
		if (error instanceof ApiError && !error.isNoAnswer) nextTry = window.setTimeout(() => loadWanted().catch(() => {}), 60_000);
		throw error;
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
	if (wanted.size) for (const book of BOOKS) await keepHelps(book);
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

/** Delete the Bibles that a guest cannot read, when somebody signs out. They leave the start data first, so that nothing
 * here gets them again. */
export async function deleteForGuest(): Promise<void> {
	const left = boot.bibles.filter(needsAccount);
	keepBibles(boot.bibles.filter((bible) => !left.includes(bible)));
	if (!findBible(myBible.work)) Object.assign(myBible, { work: "", short_title: "", isChosen: false });
	await Promise.all(left.map((bible) => deleteBible(bible.name)));
}

/** Delete every Bible from this phone. */
export async function eraseLibrary(): Promise<void> {
	wanted.clear();
	await clear(store);
}

const isOf = (code: string, key: string) => key.startsWith(`${code}/`);

/** Take the chapter that the server wrote into the page, and find what this phone has. */
export async function startLibrary(): Promise<void> {
	Object.assign(books, await read<Books>("books", store).catch(() => undefined));
	watch(getWorks, deleteGone, { immediate: true });

	// Its Bible can be newer than the kept start data, so it comes after the look at what is gone.
	const page = document.querySelector<HTMLElement>(".scripture[data-chapter]");
	if (page) {
		const { chapter, version } = page.dataset;
		chapters.set(chapter!, { html: undress(page.innerHTML), version: Number(version) });
		set(chapter!, chapters.get(chapter!), store).catch(() => {});
	}
}

/** What is no longer on the site goes from the phone too, also a chapter or an article that came without its book. */
async function deleteGone(): Promise<void> {
	const kept = [...Object.keys(books), ...(await keys<string>(store).catch(() => []))].filter((key) => key.includes("/"));
	const codes = new Set(kept.map((key) => key.split("/")[0]));
	for (const code of codes) if (!isHere(code)) deleteBible(code).catch(() => {});
}
