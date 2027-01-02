// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// The words of a chapter: read out of its HTML, and with the buttons of the app.

import assert from "node:assert/strict";
import { execFile } from "node:child_process";
import { test } from "node:test";
import { fileURLToPath } from "node:url";
import { promisify } from "node:util";

import { dress, getSpan, undress } from "./dress.ts";
import { readPassage } from "./passages.ts";
import { getQuote, getVerses, getWords } from "./words.ts";
import cases from "../../../bibleit/tests/cases/words.json" with { type: "json" };

const CHAPTER =
	'<h3 class="s1">A title</h3><p class="p"><span data-v="1"><sup>1</sup>In the <i>LORD\u2019s</i> &lt;day&gt;<a class="n" href="#n1"><sup>a</sup></a></span></p>' +
	'<p class="q1"><span data-v="1">he spoke.</span> <span data-v="2-3"><sup>2-3</sup><span class="wj">Come unto me</span></span></p><aside><p id="n1">Or, <i>time</i></p></aside>';

test("the words of each verse, without its number and its notes", () => {
	assert.deepEqual([...getVerses(CHAPTER)], [
		["1", "In the LORD\u2019s <day> he spoke."],
		["2-3", "Come unto me"],
	]);
});

test("verse numbers and footnotes are buttons that stay with their word", () => {
	const { words, notes } = dress(CHAPTER);
	assert.deepEqual(notes, ["Or, <i>time</i>"]);
	assert.match(words, /<span class="together"><button type="button" class="number" aria-label="Verse 1">1<\/button>In<\/span>/);
	assert.match(words, /aria-label="Footnote a">a<\/button>/);
	assert.doesNotMatch(words, /<sup>|<a |<aside>/);
	// The words of Jesus are red with their button and without.
	assert.match(words, /<span class="wj"><span class="together"><button[^>]*>2-3<\/button>Come<\/span> unto me<\/span>/);
});

test("a footnote behind a space, or behind the first word of a verse, stays with its word too", () => {
	const note = '<a class="n" href="#n1"><sup>a</sup></a>';
	const getTogether = (html: string) => Array.from(dress(html).words.matchAll(/<span class="together">((?:<span class="together">.*?<\/span>|.)*?)<\/span>/g), ([, line]) => line.replace(/<[^>]*>/g, ""));
	assert.deepEqual(getTogether(`born again ${note} of water,${note} and`), [" a", "water,a"]);
	assert.deepEqual(getTogether(`<sup>16</sup>Korah,${note} Gatam`), ["16Korah,a"]);
	assert.equal(dress(`again ${note}.’ And`).words.replace(/<[^>]*>/g, ""), "again a.’ And");
});

test("the page of the server without its marks is the stored chapter", () => {
	const page = CHAPTER.replace("<span data-v", '<span class="is-passage" id="passage" data-v').replace('q1"><span', 'q1"><span class="is-passage"');
	assert.equal(undress(page), CHAPTER);
});

// The converter and the reader of the server. They need nothing but Python.
const READ = `
import json, sys, zipfile
from usfm import convert
from words import get_quote, get_verses

with zipfile.ZipFile("texts/eng-kjv2006_usfm.zip") as file:
	books = [convert(file.read(name)) for name in file.namelist() if name.endswith(".usfm")]
chapters = [html for book in books for html in book.chapters.values()]
json.dump([[html, {verse: [words, get_quote(words)] for verse, words in get_verses(html).items()}] for html in chapters], sys.stdout)
`;

test("the words of every verse of the KJV are the same, sign for sign, as on the server", async () => {
	const app = new URL("../../../", import.meta.url);
	const env = { ...process.env, PYTHONPATH: fileURLToPath(app) };
	const options = { cwd: new URL("bibleit/library", app), env, maxBuffer: 2 ** 26 };
	const { stdout } = await promisify(execFile)("python3", ["-B", "-c", READ], options);
	const chapters: [string, Record<string, [string, string]>][] = JSON.parse(stdout);
	assert.equal(chapters.length, 1189);
	for (const [html, verses] of chapters) {
		const found = Array.from(getVerses(html), ([verse, words]) => [verse, [words, getQuote(words)]]);
		assert.deepEqual(Object.fromEntries(found), verses);
	}
});

test("a joined verse", () => {
	assert.deepEqual([getSpan("3"), getSpan("29-30")], [[3, 3], [29, 30]]);
});

test("the words of a passage", () => {
	const chapters = new Map(Object.entries(cases.chapters).map(([number, html]) => [Number(number), html]));
	for (const [passage, words] of Object.entries(cases.words)) assert.equal(getWords(chapters, readPassage(passage)!), words, passage);
});
