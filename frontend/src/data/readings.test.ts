// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// `readings.ts`, with the cases that `bibleit/tests/test_plans.py` reads too.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import type { Bible } from "./bible.ts";
import { findChapter, getChapters, getHeard, getName, getNextReading, getOpen, getTick, makeReadings, readBooks, readLines, writeLines } from "./readings.ts";

const read = (name: string) => JSON.parse(readFileSync(new URL(`../../../bibleit/tests/cases/${name}.json`, import.meta.url), "utf-8"));

const LAST_CHAPTERS: Record<string, number> = { ROM: 16, "1CO": 16, "2CO": 13, GAL: 6, EPH: 6, PHP: 4, COL: 4, "1TH": 5, "2TH": 3, "1TI": 6, "2TI": 4, TIT: 3, PHM: 1, RUT: 4 };
const kjv = {
	language: "en",
	books: read("names").books.map(([code, name, short_name]: string[]) => ({
		code,
		name,
		short_name,
		chapter_label: "",
		last_verses: Object.fromEntries(Array.from({ length: LAST_CHAPTERS[code] ?? 20 }, (_, place) => [place + 1, 30])),
	})),
} as Bible;

test("the next reading", () => {
	for (const { why, readings, done, next } of read("plans")) {
		assert.deepEqual(getNextReading(readings, done.split(" ").filter(Boolean)), next, why);
	}
});

test("what is open in a step", () => {
	assert.deepEqual(getOpen(["GEN.1 MAT.1", "GEN.2"], 1, ["1.1"]), ["MAT.1"]);
	assert.deepEqual(getOpen(["GEN.1"], 2, []), []);
	assert.deepEqual(getChapters("ROM.1-3"), ["ROM.1", "ROM.2", "ROM.3"]);
	assert.deepEqual(getChapters("PSA.103.8-14"), ["PSA.103"]);
	assert.equal(findChapter(["MAT.1", "ROM.1-2"], "ROM.2"), "ROM.1-2");
});

test("a passage that comes twice in a day has two ticks", () => {
	const readings = ["PSA.23 JUD.1 PSA.23"];
	assert.equal(getTick(readings, 1, "PSA.23", []), "1.1");
	assert.equal(getTick(readings, 1, "PSA.23", ["1.1", "1.2"]), "1.3");
});

test("what to hear of a step", () => {
	const readings = ["GEN.1", "ROM.1-3 PSA.23 JUD.1 PSA.23"];
	assert.deepEqual(getHeard(readings, 2, [], "PSA.23"), ["ROM.1", "ROM.2", "ROM.3", "PSA.23", "JUD.1"]);
	assert.deepEqual(getHeard(readings, 2, ["2.2", "2.4"], "ROM.2"), ["ROM.1", "ROM.2", "ROM.3", "JUD.1"]);
	assert.deepEqual(getHeard(readings, 2, ["2.1"], "ROM.2"), ["ROM.1", "ROM.2", "ROM.3", "PSA.23", "JUD.1"], "the passage that plays stays");
	assert.deepEqual(getHeard(readings, 2, [], "GEN.1"), []);
	assert.deepEqual(getHeard([], 1, [], "GEN.1"), [], "a plan that is gone");
});

test("Paul's letters, two chapters a day", () => {
	const { books, unread } = readBooks("Romans to Philemon", kjv, "to");
	assert.deepEqual(unread, []);
	const readings = makeReadings(kjv, books, 2);
	assert.deepEqual([readings.length, readings[0], readings[22], readings.at(-1)], [44, "ROM.1-2", "2CO.13 GAL.1", "PHM.1"]);
});

test("books that a person types", () => {
	const type = (typed: string) => readBooks(typed, kjv, "to");
	assert.deepEqual(type("ruth, Gal - Php; RUT"), { books: ["RUT", "GAL", "EPH", "PHP"], unread: [] });
	assert.deepEqual(type("Rut, Hezekiah, Philemon to Romans, J"), { books: ["RUT"], unread: ["Hezekiah", "Philemon to Romans", "J"] });
	assert.deepEqual(type(" , "), { books: [], unread: [] });
});

test("readings that a person writes", () => {
	const typed = "Romans 1-2\n2 Cor 13; gal 1\nRuth\nJohn 3:16-18\n\n";
	const readings = ["ROM.1-2", "2CO.13 GAL.1", "RUT.1-4", "JHN.3.16-18"];
	assert.deepEqual(readLines(typed, kjv), { readings, unread: [] });
	assert.deepEqual(readLines(writeLines(readings, kjv), kjv), { readings, unread: [] });
	assert.deepEqual(readLines("Romans 1\n\nRomans 99\nRomans 15-17\nHezekiah 1", kjv).unread, [2, 3, 4, 5]);
});

test("a book that the Bible does not have keeps its code", () => {
	assert.equal(getName({ ...kjv, books: [] }, "TOB.1"), "TOB.1");
	assert.equal(getName(kjv, "ROM.1-2"), "Romans 1-2");
});
