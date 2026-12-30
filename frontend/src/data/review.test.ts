// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import assert from "node:assert/strict";
import { test } from "node:test";

import { countDays } from "./days.ts";
import { type Changes, EMPTY, type Learned, type Row, answer, begin, change, getDue, getValues, join, settle, takeRow } from "./review.ts";

const DAY = "2026-01-01";
const verse = (step: number, due_on: string, last_said_on = "") => ({ step, due_on, last_said_on, removed: false });

/** The server: the same rules as `memory.save_verse`. */
class Server {
	row: Row | null = null;
	private time = 0;

	save({ step, due_on, last_said_on = "", removed }: Changes): Row {
		const old = this.row ?? { ...verse(0, ""), passage: "JHN.3.16", bible: "kjv" };
		const isNews = step !== undefined && (!last_said_on || last_said_on >= old.last_said_on);
		const values = isNews ? { step, due_on: due_on!, last_said_on: last_said_on || old.last_said_on } : {};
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
});

test("five verses come in a day, the most overdue first", () => {
	const verses = [8, 3, 5, 1, 7, 2, 6, 4].map((day) => verse(2, `2025-12-0${day}`));
	const due = getDue(verses, DAY);
	assert.deepEqual(due, [3, 5, 1, 7, 2]);

	const said = verses.map((one, place) => (due.includes(place) ? { ...one, ...answer(one, true, DAY) } : one));
	assert.deepEqual(getDue(said, DAY), []);
	assert.deepEqual(getDue(said, "2026-01-02"), [6, 4, 0]);
	assert.equal(getDue(said.slice(0, 7), DAY).length, 1);
	assert.deepEqual(getDue([verse(2, "2026-01-02")], DAY), []);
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
	assert.equal(getValues(join(older, own)).step, 3);
	assert.equal(getValues(join(undefined, own)).step, 3);
	assert.equal(getValues(join(change(own, { removed: true }, 3), older)).removed, false);
});
