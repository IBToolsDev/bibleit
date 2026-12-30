// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// Two Bibles side by side, with every chapter of the Bibles that come with the app.

import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { test } from "node:test";
import { promisify } from "node:util";

import { dress } from "./dress.ts";
import { type Row, getRows } from "./rows.ts";
import { getVerses } from "./words.ts";

// The converter of the server makes the HTML of the chapters. It needs nothing but Python.
const CONVERT = `
import json, sys, zipfile
from usfm import convert

with zipfile.ZipFile(sys.argv[1]) as file:
	books = [convert(file.read(name)) for name in file.namelist() if name.endswith(".usfm")]
json.dump({f"{book.code}.{number}": html for book in books for number, html in book.chapters.items()}, sys.stdout)
`;
async function readBible(name: string): Promise<Record<string, string>> {
	const options = { cwd: new URL("../../../bibleit/library", import.meta.url), maxBuffer: 2 ** 26 };
	const { stdout } = await promisify(execFile)("python3", ["-B", "-c", CONVERT, `texts/${name}_usfm.zip`], options);
	return JSON.parse(stdout);
}
const [KJV, BSB] = await Promise.all(["eng-kjv2006", "engbsb"].map(readBible));

const beside = (chapter: string) => getRows(dress(KJV[chapter]).words, dress(BSB[chapter]).words);
const find = (rows: Row[], verse: number) => rows.find((row) => row.verse === verse)!.cells;
const readColumn = (rows: Row[], side: number) => rows.map(({ cells }) => cells[side].headings + cells[side].words).join("");
/** The chapter without its paragraphs, lines and headings. All that stands in them stays, also the tags. */
const flatten = (html: string) => html.replace(/<\/?(?:p|h\d)(?: [^>]*)?>|(?=<span data-v)/g, " ").replace(/\s+/g, " ").trim();
const getPlain = (html: string) => flatten(html.replace(/<[^>]*>/g, (tag) => (/^<\/?(?:p|h\d)\b/.test(tag) ? " " : "")));

function isWellFormed(html: string): boolean {
	const open: string[] = [];
	for (const [, end, name] of html.matchAll(/<(\/?)([a-z]\d?[a-z]*)[^>]*>/g)) {
		if (!end) open.push(name);
		else if (open.pop() !== name) return false;
	}
	return !open.length;
}

test("no word and no footnote of the two Bibles is lost, doubled or moved", () => {
	assert.equal(Object.keys(KJV).length, 1189);
	assert.deepEqual(Object.keys(BSB), Object.keys(KJV));
	for (const chapter of Object.keys(KJV)) {
		const pages = [KJV[chapter], BSB[chapter]].map(dress);
		const rows = getRows(pages[0].words, pages[1].words);
		for (const [side, page] of pages.entries()) {
			const column = readColumn(rows, side);
			assert.equal(flatten(column), flatten(page.words), chapter);
			const notes = Array.from(column.matchAll(/data-note="(\d+)"/g), ([, number]) => Number(number));
			assert.deepEqual(notes, page.notes.map((_note, place) => place + 1), chapter);
		}
	}
});

test("each verse stands beside the same verse, and only what a Bible leaves out has an empty place", () => {
	const missing: string[] = [];
	for (const chapter of Object.keys(KJV)) {
		const verses = [KJV[chapter], BSB[chapter]].map(getVerses);
		for (const { verse, cells } of beside(chapter)) {
			for (const [side, { headings, words }] of cells.entries()) {
				assert.ok(isWellFormed(headings) && isWellFormed(words), `${chapter}.${verse}`);
				assert.doesNotMatch(headings, /data-v/, `${chapter}.${verse}`);
				assert.deepEqual(new Set(Array.from(words.matchAll(/data-v="(\d+)"/g), ([, label]) => Number(label))), new Set(words ? [verse] : []), `${chapter}.${verse}`);
				if (verse < Infinity && !words) missing.push(`${chapter}.${verse}`);
				assert.equal(Boolean(words), verses[side].has(String(verse)), `${chapter}.${verse}`);
			}
		}
	}
	assert.equal(missing.length, 16);
	assert.ok(["MRK.9.44", "ACT.8.37", "JHN.5.4"].every((verse) => missing.includes(verse)));
});

test("a verse keeps its lines", () => {
	const [kjv, bsb] = find(beside("PSA.119"), 1);
	assert.deepEqual([kjv.words.match(/<p /g)?.length, bsb.words.match(/<p class="q1">|<p class="q2">/g)?.length], [1, 2]);
	assert.match(getPlain(bsb.words), /blameless, who walk/);
});

test("a heading stands before its verse, or in it", () => {
	const psalm = beside("PSA.119");
	assert.deepEqual(find(psalm, 9).map(({ headings }) => getPlain(headings)), ["ב BETH.", "BETH"]);
	assert.deepEqual(find(psalm, 10).map(({ headings }) => headings), ["", ""]);
	// The title of a psalm has a footnote.
	assert.match(find(beside("PSA.16"), 1)[1].headings, /class="foot-mark" data-note="1"/);
	// In Song of Songs the speaker changes in the middle of a verse.
	const [, song] = find(beside("SNG.5"), 1);
	assert.match(song.words, /<\/p><h\d class="\w+">[^<]+<\/h\d><p/);
});

test("what stands after the last verse has a row of its own", () => {
	const last = beside("ROM.16").at(-1)!;
	assert.equal(last.verse, Infinity);
	assert.match(last.cells[0].headings, /Written to the Romans/);
	assert.deepEqual(last.cells[1], { headings: "", words: "" });
});

test("a joined verse stands beside each of its verses", () => {
	const verse = (label: string) => `<p class="p"><span data-v="${label}">${label}</span></p>`;
	const rows = getRows(verse("1") + verse("2-3") + verse("4"), verse("1") + verse("2") + '<h3 class="s1">Title</h3>' + verse("3") + verse("4-5"));
	assert.deepEqual(rows.map((row) => row.verse), [1, 2, 4]);
	assert.equal(rows[1].cells[0].words, verse("2-3"));
	assert.equal(rows[1].cells[1].words, `${verse("2")}<h3 class="s1">Title</h3>${verse("3")}`);
});
