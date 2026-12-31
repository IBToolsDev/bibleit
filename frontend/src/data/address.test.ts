// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// What an address opens in the app. `bibleit/tests/test_read.py` has the same addresses for the page of the server.

import assert from "node:assert/strict";
import { test } from "node:test";

import { readAddress } from "./address.ts";
import type { Bible } from "./bible.ts";

const makeBook = (code: string, name: string, last_verses: Record<string, number>) => ({ code, name, short_name: code, chapter_label: "", last_verses });
const one = {
	name: "one",
	short_title: "ONE",
	language: "en",
	books: [makeBook("PSA", "Psalms", { "1": 3 }), makeBook("JHN", "John", { "1": 20, "2": 20, "3": 20 }), makeBook("1JN", "1 John", { "1": 1 })],
} as Bible;
const two = { ...one, name: "two", short_title: "TWO", books: [makeBook("1JN", "1 John", { "1": 1 })] } as Bible;
const read = (path: string) => readAddress(path, [one, two], one, "PSA.1.2");

test("a passage", () => {
	for (const [path, passage] of Object.entries({
		"JHN": "JHN.1",
		"JHN.3": "JHN.3",
		"one/JHN.3.16-18": "JHN.3.16-18",
		"one/PSA": "PSA.1",
	})) {
		assert.deepEqual(read(path), { bible: one, passage, isAsked: true }, path);
	}
	assert.equal(read("two/1JN.1").bible, two);
});

test("no passage: where the person stopped", () => {
	assert.deepEqual(read(""), { bible: one, passage: "PSA.1.2" });
	assert.deepEqual(read("one"), { bible: one, passage: "PSA.1.2", showsBooks: true });
	assert.equal(read("two").passage, "1JN.1");
	assert.equal(readAddress("", [one], one).passage, "JHN.1");
});

test("a typed passage leads to its own address", () => {
	for (const [path, target] of Object.entries({
		"john 3:16": "/JHN.3.16",
		"one/John 3:16-18": "/one/JHN.3.16-18",
		"jhn.3": "/JHN.3",
		"JOHN": "/JHN",
	})) {
		assert.equal(read(path).redirect, target, path);
	}
});

test("a fault in an address is said and never hidden", () => {
	const [unreadable, noPassage] = ["We could not read this address.", "The ONE has no such passage."];
	for (const [path, message] of Object.entries({
		"one/xyz": unreadable,
		"JHN.3.18-16": unreadable,
		"john 3:0": unreadable,
		"one/JHN.3/JHN.4": unreadable,
		"plan/JHN.3": unreadable,
		"plan": unreadable,
		"JHN.4": noPassage,
		"JHN.3.21": noPassage,
		"GEN.1": noPassage,
		"six/JHN.3": "This link is for the SIX, which is not on this site.",
	})) {
		const address = read(path);
		assert.deepEqual([address.message, address.passage, address.isAsked], [message, "JHN.1", undefined], path);
	}
	assert.deepEqual(read("six/JHN.3").link, { to: "/one/JHN.3", label: "Open it in the ONE" });
	const forGuest = readAddress("six/JHN.3", [one, two], one, undefined, true);
	assert.equal(forGuest.message, "This link is for the SIX. This site does not have it, or you need to sign in to read it.");
});
