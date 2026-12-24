// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// `search.ts`, with the cases that `bibleit/tests/test_search.py` reads too.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { fold, getPieces, search, searchBible } from "./search.ts";

const cases = JSON.parse(readFileSync(new URL("../../../bibleit/tests/cases/search.json", import.meta.url), "utf-8"));

test("fold", () => {
	for (const { text, folded } of cases.fold) assert.equal(fold(text), folded, text);
});

const chapters = Object.entries<string[]>(cases.search.chapters).map(([name, lines]): [string, string] => [
	name,
	lines.map((line) => line.split("\t")).map(([number, words]) => `${number}\t${fold(words)}`).join("\n"),
]);

test("search", () => {
	for (const { question, together, hits } of cases.search.cases) {
		assert.deepEqual(search(chapters, question, together).map((hit) => hit.join(".")), hits, question);
	}
	assert.deepEqual(search([["GEN.1", "1\ta word"]], `${"a ".repeat(8)}zebra`, false), [["GEN.1", "1"]]);
});

test("one answer holds the counts and the next 50 verses", () => {
	const numbers = Array.from({ length: 60 }, (_one, index) => index + 1);
	const html = numbers.map((number) => `<span data-v="${number}"><sup>${number}</sup>The word</span>`).join("");
	const texts = ["GEN.1", "JHN.1"].map((name): [string, string] => [name, numbers.map((number) => `${number}\tthe word`).join("\n")]);
	const ask = (question: string, options = {}) => searchBible(texts, () => html, question, options);

	const found = ask("the word");
	assert.deepEqual([found.together, found.counts, found.books], [true, { together: 120, all: 120 }, [["GEN", 60], ["JHN", 60]]]);
	assert.deepEqual([found.verses.length, found.verses[0]], [50, ["GEN.1.1", "The word"]]);
	assert.deepEqual(ask("the word", { book: "JHN", offset: 50 }).verses.map(([passage]) => passage).at(0), "JHN.1.51");
	// No verse has these words together, so the answer has those with all of them.
	assert.deepEqual([ask("word the").together, ask("word the").counts], [false, { together: 0, all: 120 }]);
});

test("the found words are marked", () => {
	const mark = (words: string, question: string, together: boolean) =>
		getPieces(words, question, together).map(({ text, isHit }) => (isHit ? `[${text}]` : text)).join("");
	assert.equal(mark("In the beginning, the LORD\u2019s Word.", "THE beginning", true), "In [the beginning], the LORD\u2019s Word.");
	assert.equal(mark("In the beginning, the LORD\u2019s Word.", "lord the", false), "In [the] beginning, [the] [LORD\u2019s] Word.");
	assert.equal(mark("Beth-el and Bethel", "beth el", true), "[Beth-el] and Bethel");
	assert.equal(mark("the the the", "the the", true), "[the the] the");
	assert.equal(mark("a word", "zebra", true), "a word");
});
