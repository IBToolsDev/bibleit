// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// `passages.ts`, with the cases that `bibleit/tests/test_passages.py` reads too.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { BOOKS, EXTRA_BOOKS, OUR_WORDS, readPassage, writePassage } from "./passages.ts";

const file = new URL("../../../bibleit/tests/cases/passages.json", import.meta.url);
const cases = JSON.parse(readFileSync(file, "utf-8"));

test("lists", () => {
	assert.equal(BOOKS.join(" "), cases.books);
	assert.equal(EXTRA_BOOKS.join(" "), cases.extra_books);
	assert.equal(OUR_WORDS.join(" "), cases.our_words);
});

for (const { why, input, answer } of cases.read_passage) {
	test(`read and write: ${why}`, () => {
		const [text] = input;
		const passage = readPassage(text);
		if (passage) {
			const { book, chapter, verse, lastChapter, lastVerse } = passage;
			assert.deepEqual([book, chapter, verse, lastChapter, lastVerse], answer);
			assert.equal(writePassage(passage), text);
		} else {
			assert.equal(answer, null);
		}
	});
}
