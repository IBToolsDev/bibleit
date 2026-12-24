// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// The twin of `bibleit/library/search.py`, which has the reasons for each step. `bibleit/tests/cases/search.json`
// tests both. No expression looks behind itself, because older iPhones refuse the whole file for one.

const ACCENTS = /[\u0300-\u036f]/g;
const APOSTROPHES = /[\u2018\u2019\u02bc]/g;
const NOT_IN_WORDS = /[^\p{L}\p{N}']+/gu;

/** Small letters without accents and punctuation, with one space between words. */
export function fold(text: string): string {
	return text
		.toLowerCase()
		.normalize("NFD")
		.replace(ACCENTS, "")
		.normalize("NFC")
		.replace(APOSTROPHES, "'")
		.replace(NOT_IN_WORDS, " ")
		.trim();
}
