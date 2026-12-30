// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import assert from "node:assert/strict";
import { test } from "node:test";

import { getText } from "./note.ts";

const TASK = '<label><input type="checkbox"><span></span></label>';

// Each note is as the editor wrote it (parts/NoteEditor.vue).
const NOTES = {
	"": "",
	"<p></p>": "",
	"<p>One</p><p></p><p>Two</p><p></p>": "One\n\nTwo",
	'<h2>Born again</h2><p style="text-align: center;">by <strong>ni</strong>ght<br>and "day"</p>': 'Born again\nby night\nand "day"',
	"<p>&lt;b&gt; &amp;amp; 1 &lt; 2&nbsp;3</p>": "<b> &amp; 1 < 2 3",
	'<p>See <a target="_blank" href="https://example.org/?a=1&amp;b=2"><mark>this</mark></a></p>': "See this",
	'<p>See <a target="_blank" href="https://example.org/?a>b">this</a> and <a href="https://example.org/?a<b" target="_blank">that</a></p>': "See this and that",
	"<ul><li><p>a</p><ul><li><p>b</p></li></ul></li><li><p>c</p></li></ul><p>d</p>": "• a\n  • b\n• c\nd",
	'<ol start="3"><li><p>a</p><ol><li><p>b</p></li></ol></li><li><p>c</p></li></ol><ol><li><p>d</p></li></ol>': "3. a\n  1. b\n4. c\n1. d",
	[`<ul data-type="taskList"><li data-checked="true" data-type="taskItem">${TASK}<div><p>Pray</p></div></li><li data-checked="false" data-type="taskItem">${TASK}<div><p></p></div></li></ul>`]:
		"☑ Pray\n☐",
	"<blockquote><p>He is risen</p></blockquote><hr><p>x</p>": "He is risen\n* * *\nx",
	'<table style="min-width: 75px;"><colgroup><col></colgroup><tbody><tr><th colspan="1"><p>Day</p></th><th><p>Who</p></th></tr><tr><td><p>1</p><p>May</p></td><td><p></p></td></tr></tbody></table><p></p>':
		"Day\tWho\n1 May",
	"<p>Jesús 📖</p>": "Jesús 📖",
};

test("the words of a note", () => {
	for (const [note, text] of Object.entries(NOTES)) assert.equal(getText(note), text, note);
});

test("a long note takes no time", () => {
	const start = performance.now();
	for (const piece of ["<p>a</p>", "<", '<a href="', '<a href="x" ', '<a href=" ', "<ul><li>", "&", " "]) getText(piece.repeat(100_000 / piece.length));
	assert.ok(performance.now() - start < 1000);
});
