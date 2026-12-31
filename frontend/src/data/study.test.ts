// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import assert from "node:assert/strict";
import { test } from "node:test";

import type { Bible } from "./bible.ts";
import { dressStudy, findWhole, findHelp } from "./study.ts";

const BIBLE = { books: [{ code: "JHN", last_verses: { 3: 36, 4: 54 } }] } as unknown as Bible;

const ENTRIES = [
	{ passage: "JHN.3.16", html: "<p>One verse</p>" },
	{ passage: "JHN.3.18", title: "Only Begotten", article: "7499" },
	{ passage: "JHN.3.16-17", title: "Love", article: "6786" },
	{ passage: "JHN.3.16-18", title: "Only Begotten", article: "7499" },
	{ passage: "JHN.3.17-21", html: "<p>What follows</p>" },
	{ passage: "JHN.2.1-10.42", html: "<p>Many chapters</p>" },
	{ passage: "JHN.2.23-3.2", html: "<p>From the chapter before</p>" },
];
const find = (verses: string) => {
	const { notes, links } = findHelp(ENTRIES, verses);
	return [notes.map((note) => note.passage), links.map((link) => link.article)];
};

test("a verse gets each entry that touches it, in the same order", () => {
	assert.deepEqual(find("JHN.3.16"), [["JHN.3.16", "JHN.2.1-10.42"], ["6786", "7499"]]);
	assert.deepEqual(find("JHN.3.2"), [["JHN.2.1-10.42", "JHN.2.23-3.2"], []]);
	assert.deepEqual(find("JHN.3.3"), [["JHN.2.1-10.42"], []]);
	assert.deepEqual(find("JHN.1.50"), [[], []]);
});

test("several verses get what touches any of them, and an article stands once", () => {
	assert.deepEqual(find("JHN.3.16-18"), [["JHN.3.16", "JHN.3.17-21", "JHN.2.1-10.42"], ["7499", "6786"]]);
});

test("the HTML gets headings below the title, links for the keyboard and tables that move", () => {
	const html = '<h2>Setting</h2><h3>Place</h3><p><a data-article="TheWorld">The World</a> <a href="/read/JHN.3">3</a> &lt;h2&gt;</p>';
	assert.equal(
		dressStudy(html, BIBLE),
		'<h4>Setting</h4><h5>Place</h5><p><a role="link" tabindex="0" data-article="TheWorld">The World</a> <a href="/read/JHN.3">3</a> &lt;h2&gt;</p>',
	);
	assert.equal(dressStudy("<table><tr></tr></table>", BIBLE), '<div class="wide" tabindex="0"><table><tr></tr></table></div>');
});

test("a passage that the Bible does not have is no link", () => {
	const html = '<a href="/read/JHN.4.54">4:54</a>, <a href="/read/JHN.4.55-5.2"><em>4:55</em></a>, <a href="/read/3JN.1.15">3 Jn 1:15</a>, <a href="/read/JHN.3">3</a>';
	assert.equal(dressStudy(html, BIBLE), '<a href="/read/JHN.4.54">4:54</a>, <em>4:55</em>, 3 Jn 1:15, <a href="/read/JHN.3">3</a>');
});

test("a topic begins with whole words", () => {
	const topics = ["Sin", "Single", "Sin and Death", "Gods Love"].map((title) => ({ work: "one", article: title, title }));
	const find = (words: string) => findWhole(topics, words).map((one) => one.title);
	assert.deepEqual(find("SIN"), ["Sin", "Sin and Death"]);
	assert.deepEqual(find("sin a"), []);
	assert.deepEqual(find("God\u2019s love"), ["Gods Love"]);
});
