// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// `names.ts` and `bible.ts`, with the cases that `bibleit/tests/test_names.py` reads too.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { type Bible, NAMES, getChapterTitle, getNeighbor, getReference } from "./bible.ts";
import { findPassage, findPassages, setNamesLanguage } from "./names.ts";
import { readPassage } from "./passages.ts";

const cases = JSON.parse(readFileSync(new URL("../../../bibleit/tests/cases/names.json", import.meta.url), "utf-8"));
const kjv = {
	language: "en",
	books: cases.books.map(([code, name, short_name]: string[]) => ({
		code,
		name,
		short_name,
		chapter_label: "",
		last_verses: { "1": 40, "2": 30, "3": 36 },
	})),
} as Bible;

test("what people type", () => {
	for (const [typed, passage] of cases.found) assert.equal(findPassage(typed, kjv), passage, typed);
});

test("what has no clear meaning", () => {
	for (const typed of [...cases.unclear, "a".repeat(5000), "1 ".repeat(5000)]) {
		assert.equal(findPassage(typed, kjv), undefined, typed.slice(0, 20));
	}
});

test("every book is found by each of its names", () => {
	for (const [language, { names }] of Object.entries(NAMES) as [string, { names: Record<string, string[]> }][]) {
		setNamesLanguage(language);
		for (const { code, name, short_name } of kjv.books) {
			for (const one of [code, name, short_name, ...(names[code] ?? [])]) assert.equal(findPassage(one, kjv), code, `${language} ${one}`);
		}
	}
	setNamesLanguage("en");
});

test("a person can type the names of their language", () => {
	setNamesLanguage("es-MX");
	for (const [typed, passage] of cases.found_in_spanish) assert.equal(findPassage(typed, kjv), passage, typed);
	setNamesLanguage("en");
	assert.equal(findPassage("Juan 3:16", kjv), undefined);
});

test("each book that fits is on the list", () => {
	assert.deepEqual(findPassages("ma 4", kjv), ["MAL.4", "MAT.4", "MRK.4"]);
});

test("titles and references", () => {
	assert.equal(getChapterTitle(kjv, "PSA.23"), "Psalm 23");
	for (const [passage, reference] of Object.entries({
		"JHN.3": "John 3",
		"JHN.3.16": "John 3:16",
		"JHN.3.16-18": "John 3:16-18",
		"JHN.2.19-3.2": "John 2:19-3:2",
		"MRK.4-6": "Mark 4-6",
	})) {
		assert.equal(getReference(kjv, readPassage(passage)!), reference);
	}
});

test("the chapters before and after, also in the next book", () => {
	assert.equal(getNeighbor(kjv, "GEN.1", -1), undefined);
	assert.equal(getNeighbor(kjv, "GEN.3", 1), "EXO.1");
	assert.equal(getNeighbor(kjv, "MAT.1", -1), "MAL.3");
	assert.equal(getNeighbor(kjv, "REV.3", 1), undefined);
});
