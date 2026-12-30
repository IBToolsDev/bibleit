// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import assert from "node:assert/strict";
import { test } from "node:test";

import type { Bible } from "./bible.ts";
import { type MyBible, choose, getLanguageName, getQuestion, sortBibles, takeAccount, takeFirst } from "./mybible.ts";

const makeBible = (name: string, title: string, language = "en") => ({ name, title, short_title: name.toUpperCase(), language }) as Bible;
const kjv = makeBible("kjv", "King James Version");
const bsb = makeBible("bsb", "Berean Standard Bible");
const rvr = makeBible("rvr", "Reina-Valera", "es");
const NOTHING: MyBible = { work: "", short_title: "", isChosen: false };

test("the first Bible that somebody reads becomes theirs, and no later one", () => {
	const first = takeFirst(NOTHING, bsb);
	assert.deepEqual(first, { work: "bsb", short_title: "BSB", isChosen: false });
	assert.equal(takeFirst(first, kjv), first);
	assert.equal(takeFirst(choose(bsb), kjv).work, "bsb");
});

test("the Bible of the account wins until the person chooses one here", () => {
	assert.deepEqual(takeAccount(NOTHING, kjv), { work: "kjv", short_title: "KJV", isChosen: false });
	const first = takeFirst(NOTHING, bsb);
	assert.equal(takeAccount(first, kjv).work, "kjv");
	// The account can change once more on another device.
	assert.equal(takeAccount(takeAccount(first, kjv), bsb).work, "bsb");
	assert.equal(takeAccount(first, undefined), first);
	const chosen = choose(bsb);
	assert.equal(takeAccount(chosen, kjv), chosen);
});

test("whoever never chose reads on in the Bible where they stopped, on a device that knows none", () => {
	const getMine = (mine: MyBible, chosen?: Bible, stopped?: Bible) => takeFirst(takeAccount(mine, chosen), stopped);
	assert.deepEqual(getMine(NOTHING, undefined, kjv), { work: "kjv", short_title: "KJV", isChosen: false });
	assert.equal(getMine(NOTHING, bsb, kjv).work, "bsb");
	// They read a link in the KJV elsewhere, and this device has its Bible already.
	assert.equal(getMine(takeFirst(NOTHING, bsb), undefined, kjv).work, "bsb");
	assert.equal(getMine(NOTHING), NOTHING);
});

test("the question comes only when nothing answers it", () => {
	const both = [bsb, kjv];
	assert.equal(getQuestion(NOTHING, both, null), "new");
	assert.equal(getQuestion(NOTHING, both, ""), "new");
	assert.equal(getQuestion(NOTHING, both, "kjv"), "");
	// A Bible for new readers that has left the site is no answer.
	assert.equal(getQuestion(NOTHING, both, "rvr"), "new");
	assert.equal(getQuestion(NOTHING, [kjv], null), "");
	assert.equal(getQuestion(NOTHING, [], null), "");
	assert.equal(getQuestion(takeFirst(NOTHING, kjv), both, null), "");
});

test("a Bible that has left the site is asked about, also when there is one for new readers or only one", () => {
	const mine = takeFirst(NOTHING, kjv);
	assert.equal(getQuestion(mine, [bsb, rvr], null), "gone");
	assert.equal(getQuestion(mine, [bsb, rvr], "bsb"), "gone");
	assert.equal(getQuestion(mine, [bsb], null), "gone");
	assert.equal(getQuestion(mine, [], null), "");
});

test("the order: one's own language first, then by title", () => {
	const names = (language?: string) => sortBibles([rvr, kjv, bsb], language).map((bible) => bible.name);
	assert.deepEqual(names(), ["bsb", "kjv", "rvr"]);
	assert.deepEqual(names("es"), ["rvr", "bsb", "kjv"]);
	assert.deepEqual(names("de"), ["bsb", "kjv", "rvr"]);
});

test("a language has its own name", () => {
	assert.deepEqual([bsb, rvr].map(getLanguageName), ["English", "Español"]);
	assert.equal(getLanguageName(makeBible("web", "World English Bible", "en_US")), "en_US");
});
