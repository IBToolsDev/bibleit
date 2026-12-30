// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import assert from "node:assert/strict";
import { test } from "node:test";

import { addColor, dropColor, getRest, isColored } from "./colors.ts";
import { type Mark, MemoryStore, Phone, type Server } from "./phone.ts";

const mark = (passage: string, color: string) => ({ passage, color });

test("a mark names its colors in one order", () => {
	assert.equal(addColor(mark("JHN.3.5", ""), "Blue"), "Blue");
	assert.equal(addColor(mark("JHN.3.5", "Blue"), "Yellow"), "Yellow Blue");
	assert.equal(addColor(mark("JHN.3.5", "Yellow Blue"), "Blue"), "Yellow Blue");
	assert.equal(dropColor(mark("JHN.3.5", "Yellow Blue"), "Yellow"), "Blue");
	assert.equal(dropColor(mark("JHN.3.5", "Blue"), "Blue"), "");
});

test("what is left of a passage", () => {
	assert.deepEqual(getRest("JHN.3.5-9", "JHN.3.7"), ["JHN.3.5-6", "JHN.3.8-9"]);
	assert.deepEqual(getRest("JHN.3.5-9", "JHN.3.1-5"), ["JHN.3.6-9"]);
	assert.deepEqual(getRest("JHN.3.5-6", "JHN.3.6-8"), ["JHN.3.5"]);
	assert.deepEqual(getRest("JHN.3.5", "JHN.3.5"), []);
	assert.deepEqual(getRest("JHN.3.5", "JHN.4.5"), ["JHN.3.5"]);
});

test("a color counts when it lies on every verse", () => {
	const marks = [mark("JHN.3.5", "Yellow"), mark("JHN.3.5-6", "Blue"), mark("JHN.3.6", "Yellow Pink"), mark("JHN.4.5-6", "Green")];
	const getColors = (passage: string) => ["Yellow", "Green", "Blue", "Pink"].filter((color) => isColored(marks, passage, color));
	assert.deepEqual(getColors("JHN.3.5"), ["Yellow", "Blue"]);
	assert.deepEqual(getColors("JHN.3.6"), ["Yellow", "Blue", "Pink"]);
	assert.deepEqual(getColors("JHN.3.5-6"), ["Yellow", "Blue"]);
	assert.deepEqual(getColors("JHN.3.5-7"), []);
	assert.deepEqual(getColors("JHN.3.4"), []);
});

/** Tap colors as the app does, and see what lies there: "passage: colors" of each mark, in the order of the text. */
async function tap(...taps: [passage: string, color: string][]) {
	let names = 0;
	const phone = new Phone({ user: "ann", store: new MemoryStore(), server: {} as Server, hasSession: () => true, newName: () => `n${++names}`, lock: (task) => task() });
	const getMarks = async () => (await phone.getMarks()).sort((a, b) => (a.passage < b.passage ? -1 : 1));
	const find = (marks: Mark[], passage: string) => marks.find((one) => one.passage === passage)?.name ?? null;
	for (const [passage, color] of taps) await phone.tapColor(find(await getMarks(), passage), { passage, bible: "kjv" }, color);
	return { phone, getMarks, getTexts: async () => (await getMarks()).map((one) => `${one.passage}: ${one.color}`).sort() };
}

test("a verse takes several colors, and each goes with a second tap", async () => {
	const { getTexts } = await tap(["JHN.3.5", "Yellow"], ["JHN.3.5", "Blue"]);
	assert.deepEqual(await getTexts(), ["JHN.3.5: Yellow Blue"]);
	const one = await tap(["JHN.3.5", "Yellow"], ["JHN.3.5", "Blue"], ["JHN.3.5", "Yellow"]);
	assert.deepEqual(await one.getTexts(), ["JHN.3.5: Blue"]);
	const none = await tap(["JHN.3.5", "Yellow"], ["JHN.3.5", "Blue"], ["JHN.3.5", "Yellow"], ["JHN.3.5", "Blue"]);
	assert.deepEqual(await none.getTexts(), []);
});

test("a color goes only from the verses that were tapped", async () => {
	const middle = await tap(["JHN.3.5-7", "Yellow"], ["JHN.3.6", "Yellow"]);
	assert.deepEqual(await middle.getTexts(), ["JHN.3.5: Yellow", "JHN.3.7: Yellow"]);
	const other = await tap(["JHN.3.5-6", "Yellow"], ["JHN.3.5-6", "Blue"], ["JHN.3.5", "Yellow"]);
	assert.deepEqual(await other.getTexts(), ["JHN.3.5-6: Blue", "JHN.3.6: Yellow"]);
	const wide = await tap(["JHN.3.5", "Yellow"], ["JHN.3.6", "Yellow"], ["JHN.3.5-6", "Yellow"]);
	assert.deepEqual(await wide.getTexts(), []);
});

test("a color comes to all tapped verses when one of them lacks it", async () => {
	const { getTexts } = await tap(["JHN.3.5", "Yellow"], ["JHN.3.5-6", "Yellow"]);
	assert.deepEqual(await getTexts(), ["JHN.3.5-6: Yellow", "JHN.3.5: Yellow"]);
});

test("a note stays when its last color goes", async () => {
	const { phone, getMarks } = await tap(["JHN.3.5-6", "Yellow"]);
	const [{ name }] = await getMarks();
	await phone.openSheet(name, { passage: "JHN.3.5-6", bible: "kjv" });
	phone.type("Mine");
	await phone.closeSheet();
	await phone.tapColor(null, { passage: "JHN.3.5", bible: "kjv" }, "Yellow");
	assert.deepEqual((await getMarks()).map((one) => [one.passage, one.color, one.note]), [["JHN.3.5-6", "", "Mine"], ["JHN.3.6", "Yellow", ""]]);
});

test("two quick taps make one mark", async () => {
	const { phone, getTexts } = await tap();
	const verses = { passage: "JHN.3.5", bible: "kjv" };
	let last: Promise<unknown> = Promise.resolve();
	Object.assign(phone["options"], { lock: (task: () => Promise<unknown>) => (last = last.then(task)) });
	await Promise.all([phone.tapColor(null, verses, "Yellow"), phone.tapColor(null, verses, "Pink")]);
	assert.deepEqual(await getTexts(), ["JHN.3.5: Yellow Pink"]);
});
