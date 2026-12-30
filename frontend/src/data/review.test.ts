// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import assert from "node:assert/strict";
import { test } from "node:test";

import { addDays, countDays } from "./days.ts";
import { type Changes, EMPTY, type Learned, type Row, answer, begin, change, getDays, getValues, join, settle, takeRow, undo } from "./review.ts";

const DAY = "2026-01-01";
const verse = (step: number, due_on: string, last_said_on = "") => ({ step, due_on, last_said_on, removed: false });

const getDue = (verses: Parameters<typeof getDays>[0], today: string) => getDays(verses, today).flatMap((day, place) => (day === today ? [place] : []));

/** The server: the same rules as `memory.save_verse`. */
class Server {
	row: Row | null = null;
	private time = 0;

	save({ step, due_on = "", last_said_on: said = "", removed, instead_of = "" }: Changes): Row {
		const old = this.row ?? { ...verse(0, ""), passage: "JHN.3.16", bible: "kjv" };
		const isUndone = instead_of !== "" && old.last_said_on === instead_of;
		const isLater = said > old.last_said_on || (said === old.last_said_on && due_on <= old.due_on);
		const isNews = step !== undefined && (isUndone || (said ? isLater : !this.row || old.removed));
		const values = isNews ? { step, due_on, last_said_on: said || (isUndone ? "" : old.last_said_on) } : {};
		this.row = { ...old, ...values, removed: removed ?? old.removed, modified: `2026-01-01T10:00:00.${String(++this.time).padStart(6, "0")}` };
		return this.row;
	}
}

test("a verse that is known each time comes back later and later", () => {
	let now = { ...verse(0, ""), ...begin(DAY) };
	const days = [];
	for (let time = 0; time < 9; time++) {
		const today = now.due_on;
		now = { ...now, ...answer(now, true, today) };
		days.push(countDays(today, now.due_on));
		if (time === 2) assert.equal(now.due_on, "2026-01-12");
	}
	assert.deepEqual(days, [1, 3, 7, 14, 30, 60, 120, 120, 120]);
	assert.equal(now.step, 7);
});

test("a verse that is not known comes tomorrow, one step down", () => {
	assert.deepEqual(answer(verse(4, DAY), false, DAY), { step: 3, due_on: "2026-01-02", last_said_on: DAY });
	assert.equal(answer(verse(1, DAY), false, DAY)!.step, 1);
	assert.equal(answer(verse(0, DAY), false, DAY)!.step, 0);
});

test("saying a verse once more before it is due is practice", () => {
	assert.equal(answer(verse(3, "2026-01-05", DAY), true, DAY), null);
	assert.equal(answer(verse(3, "2026-01-02", DAY), false, DAY), null);
	// But whoever has forgotten it says so.
	assert.deepEqual(answer(verse(3, "2026-01-05", "2025-12-29"), false, DAY), { step: 2, due_on: "2026-01-02", last_said_on: DAY });
	assert.deepEqual(answer(verse(3, "2026-01-05", DAY), false, DAY), { step: 2, due_on: "2026-01-02", last_said_on: DAY });
	assert.deepEqual(answer(verse(3, "2026-01-02", "2025-12-26"), false, DAY), { step: 2, due_on: "2026-01-02", last_said_on: DAY });
	// Whoever flies west has the same day twice, and the later day stays.
	assert.equal(answer(verse(3, DAY, "2026-01-02"), true, DAY)!.last_said_on, "2026-01-02");
});

test("five verses come in a day, the most overdue first", () => {
	const verses = [8, 3, 5, 1, 7, 2, 6, 4].map((day) => verse(2, `2025-12-0${day}`));
	const due = getDue(verses, DAY);
	assert.deepEqual(due, [1, 2, 3, 5, 7]);

	const said = verses.map((one, place) => (due.includes(place) ? { ...one, ...answer(one, true, DAY) } : one));
	assert.deepEqual(getDue(said, DAY), []);
	assert.deepEqual(getDue(said, "2026-01-02").sort(), [0, 4, 6]);
	assert.equal(getDue(said.slice(0, 7), DAY).length, 1);
	assert.deepEqual(getDue([verse(2, "2026-01-02"), verse(2, DAY)], DAY), [1]);
	// Whoever flew west said one tomorrow.
	assert.equal(getDue([...verses, verse(3, "2026-01-08", "2026-01-02")], DAY).length, 5);
});

test("each verse of a long list has its own day, and one that was forgotten comes back tomorrow", () => {
	const verses = Array.from({ length: 12 }, (_, place) => verse(3, "2025-11-01", place < 11 ? "2025-10-25" : ""));
	const forgotten = { ...verses[4], ...answer(verses[4], false, DAY) };
	const days = getDays(verses.with(4, forgotten), DAY);
	assert.deepEqual(days.map((day) => countDays(DAY, day)), [0, 0, 0, 0, 1, 1, 1, 1, 1, 2, 2, 2]);

	const far = [verse(6, "2026-03-01"), ...Array.from({ length: 6 }, () => verse(5, "2026-02-01"))];
	assert.deepEqual(getDays(far, DAY).sort(), [...Array(5).fill("2026-02-01"), "2026-02-02", "2026-03-01"]);
});

test("an answer can be taken back, also when the server has it already", () => {
	const old = verse(4, DAY, "2025-12-18");
	const wrong = answer(old, false, DAY)!;
	const right = { step: 5, due_on: "2026-01-31", last_said_on: DAY };
	for (const isSent of [true, false]) {
		const server = new Server();
		let phone: Learned = { ...EMPTY, row: server.save(old) };
		phone = change(phone, wrong, 1);
		if (isSent) phone = settle(phone, phone.changes!, server.save(phone.changes!));

		phone = change(phone, undo(old, wrong), 2);
		assert.deepEqual({ ...old, ...getValues(phone) }, old);
		const said = change(phone, answer(getValues(phone), true, DAY)!, 3);
		assert.deepEqual(getValues(settle(said, said.changes!, server.save(said.changes!))), { ...right, removed: false });
	}
});

test("what the person changes during a request still waits", () => {
	const server = new Server();
	let phone = change(EMPTY, begin(DAY), 1);
	const sent = phone.changes!;
	phone = change(phone, answer(getValues(phone), true, DAY)!, 2);
	phone = settle(phone, sent, server.save(sent));
	assert.deepEqual(getValues(phone), verse(1, "2026-01-02", DAY));

	const next = phone.changes!;
	phone = settle(phone, next, server.save(next));
	assert.equal(phone.changes, null);
	assert.deepEqual(getValues(phone), verse(1, "2026-01-02", DAY));
});

test("a refused change goes again with the next one", () => {
	const refused = { ...change(EMPTY, begin(DAY), 1), reason: "No." };
	assert.equal(change(refused, answer(getValues(refused), true, DAY)!, 2).reason, "");
});

test("whoever begins once more with a verse that they know stays where they are", () => {
	const server = new Server();
	const known = server.save(verse(6, "2026-02-20", "2025-12-22"));
	assert.equal(server.save(begin(DAY)).step, 6);

	// A phone that did not know it yet: only begun, and said once.
	const begun = change(EMPTY, begin(DAY), 1);
	const said = change(begun, answer(getValues(begun), true, DAY)!, 2);
	for (const phone of [begun, said]) assert.deepEqual(takeRow(phone, known), { ...EMPTY, row: known });
	// But what they took away here goes from there too.
	const removed = change(said, { removed: true }, 3);
	assert.equal(getValues(takeRow(removed, known)).removed, true);
	// And one that was taken away there begins again.
	const again = takeRow(begun, { ...known, removed: true });
	assert.deepEqual(getValues(again), verse(0, DAY));
});

test("an older answer from another phone does not count, and a verse that was taken away stays away", () => {
	const server = new Server();
	server.save({ ...verse(3, "2026-01-20", "2026-01-13") });
	assert.equal(server.save({ step: 1, due_on: "2026-01-02", last_said_on: DAY }).step, 3);
	server.save({ removed: true });
	assert.equal(server.save({ step: 4, due_on: "2026-02-03", last_said_on: "2026-01-20" }).removed, true);
	const again = server.save(begin("2026-01-21"));
	assert.deepEqual([again.removed, again.step, again.due_on], [false, 0, "2026-01-21"]);
});

test("a restored backup gets back what the phone knows", () => {
	const server = new Server();
	const old = server.save(begin(DAY));
	const row = server.save({ step: 1, due_on: "2026-01-02", last_said_on: DAY });
	const phone: Learned = { ...EMPTY, row };
	assert.equal(takeRow(phone, row).changes, null);
	for (const restored of [old, null]) {
		const next = takeRow(phone, restored);
		assert.deepEqual(next.changes, verse(1, "2026-01-02", DAY));
		assert.deepEqual(getValues(next), getValues(phone));
	}
});

test("what a guest learned joins what the person has, and the later answer counts", () => {
	const own = change(EMPTY, verse(3, "2026-01-20", "2026-01-13"), 1);
	const older = change(EMPTY, verse(1, "2026-01-02", DAY), 2);
	assert.equal(join(own, older), own);
	const later = change(EMPTY, verse(1, "2026-02-02", "2026-02-01"), 2);
	assert.equal(join(own, later), own);
	assert.equal(getValues(join(own, change(EMPTY, verse(4, "2026-02-15", "2026-02-01"), 2))).step, 4);
	assert.equal(getValues(join(older, own)).step, 3);
	assert.equal(getValues(join(undefined, own)).step, 3);
	assert.equal(getValues(join(change(own, { removed: true }, 3), older)).removed, false);
});
