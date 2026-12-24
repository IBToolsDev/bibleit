// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// The twin of `bibleit/passages.py`, which holds the rules. `bibleit/tests/cases/passages.json` tests both.

// The codes of USFM in the order of the Bible.
export const BOOKS = (
	"GEN EXO LEV NUM DEU JOS JDG RUT 1SA 2SA 1KI 2KI 1CH 2CH EZR NEH EST JOB PSA PRO ECC SNG " +
	"ISA JER LAM EZK DAN HOS JOL AMO OBA JON MIC NAM HAB ZEP HAG ZEC MAL " +
	"MAT MRK LUK JHN ACT ROM 1CO 2CO GAL EPH PHP COL 1TH 2TH 1TI 2TI TIT PHM " +
	"HEB JAS 1PE 2PE 1JN 2JN 3JN JUD REV"
).split(" ");
// Books that only some Bibles have, such as Tobit.
export const EXTRA_BOOKS = (
	"TOB JDT ESG WIS SIR BAR LJE S3Y SUS BEL 1MA 2MA 3MA 4MA 1ES 2ES MAN PS2 ODA PSS " +
	"EZA 5EZ 6EZ DAG PS3 2BA LBA JUB ENO 1MQ 2MQ 3MQ REP 4BA LAO"
).split(" ");

// These stand behind /read/ in the place of the code of a Bible, so no Bible can have one of them as its code.
// The last six are kept for later.
export const OUR_WORDS = "plan join group today notes learn search translate check topic study words ask".split(" ");

const NUMBER = "([1-9][0-9]{0,2})";
const FORM = new RegExp(`^([A-Z0-9]{3})\\.${NUMBER}(?:\\.${NUMBER})?(?:-(?:${NUMBER}\\.)?${NUMBER})?$`);

/** From a first to a last verse, which can be the same one. Whole chapters have null for both verses. */
export interface Passage {
	book: string;
	chapter: number;
	verse: number | null;
	lastChapter: number;
	lastVerse: number | null;
}

export function readPassage(text: unknown): Passage | null {
	const match = typeof text === "string" ? FORM.exec(text) : null;
	if (!match || !(BOOKS.includes(match[1]) || EXTRA_BOOKS.includes(match[1]))) return null;

	const book = match[1];
	const [chapter, verse, lastChapter, last] = match.slice(2).map((number) => Number(number ?? 0));
	const passage: Passage = verse
		? { book, chapter, verse, lastChapter: lastChapter || chapter, lastVerse: last || verse }
		: { book, chapter, verse: null, lastChapter: last || chapter, lastVerse: null };

	const isInOrder =
		chapter < passage.lastChapter ||
		(chapter === passage.lastChapter && verse <= (passage.lastVerse ?? 0));
	return isInOrder && writePassage(passage) === text ? passage : null;
}

export function writePassage(passage: Passage): string {
	const { book, chapter, verse, lastChapter, lastVerse } = passage;
	if (verse === null) {
		return chapter === lastChapter ? `${book}.${chapter}` : `${book}.${chapter}-${lastChapter}`;
	}

	const start = `${book}.${chapter}.${verse}`;
	if (chapter !== lastChapter) return `${start}-${lastChapter}.${lastVerse}`;
	return verse === lastVerse ? start : `${start}-${lastVerse}`;
}
