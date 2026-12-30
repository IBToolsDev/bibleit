// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import assert from "node:assert/strict";
import { test } from "node:test";

import { type Changes, EMPTY, type Progress, type Row, change, compare, getDone, getLastDay, isStopped, join, settle, takeRow } from "./progress.ts";

/** The server: the same rules as `plans.save_progress`. */
class Server {
	row: Row | null = null;
	private time = 0;

	save({ ticks, on = "", removed }: Changes): Row {
		const done = new Set(this.row?.done.split(" ").filter(Boolean));
		for (const [tick, isDone] of Object.entries(ticks)) {
			if (isDone) done.add(tick);
			else done.delete(tick);
		}
		const last = this.row?.last_read_on ?? "";
		const row = { plan: "mark", done: [...done].sort().join(" "), last_read_on: on > last ? on : last, removed: removed ?? this.row?.removed ?? false };
		const isSame = this.row && JSON.stringify({ ...this.row, modified: "" }) === JSON.stringify({ ...row, modified: "" });
		if (!isSame) this.row = { ...row, modified: `2026-12-30T10:00:00.${String(++this.time).padStart(6, "0")}` };
		return this.row!;
	}
}

const tick = (...ticks: string[]): Changes => ({ ticks: Object.fromEntries(ticks.map((one) => [one, true])) });

test("a change that comes during a request still waits", () => {
	const server = new Server();
	let phone = change(EMPTY, tick("1.1", "2.1"), 1);
	const sent = phone.changes!;
	phone = change(phone, { ticks: { "2.1": false, "3.1": true } }, 2);
	phone = settle(phone, sent, server.save(sent));
	assert.deepEqual(phone.changes, { ticks: { "2.1": false, "3.1": true } });
	assert.deepEqual(getDone(phone).sort(), ["1.1", "3.1"]);
});

test("a plan that is stopped during a request stays stopped", () => {
	const server = new Server();
	let phone = change(EMPTY, { ...tick("1.1"), on: "2026-12-29", removed: false }, 1);
	const sent = phone.changes!;
	phone = change(phone, { ticks: {}, on: "2026-12-30", removed: true }, 2);
	phone = settle(phone, sent, server.save(sent));
	assert.deepEqual(phone.changes, { ticks: {}, on: "2026-12-30", removed: true });
});

test("a refused change goes again with the next one", () => {
	const refused = { ...change(EMPTY, tick("1.1"), 1), reason: "No." };
	assert.equal(change(refused, tick("2.1"), 2).reason, "");
});

test("a restored backup gets back what the phone knows", () => {
	const server = new Server();
	server.save(tick("1.1"));
	const backup = server.row;
	server.save({ ticks: { "1.1": false, "2.1": true }, on: "2026-12-30", removed: true });
	const phone = takeRow(EMPTY, server.row);

	for (const row of [backup, null]) {
		server.row = row;
		const after = takeRow(phone, row);
		assert.deepEqual([getDone(after), getLastDay(after), isStopped(after)], [["2.1"], "2026-12-30", true]);
		server.save(after.changes!);
		assert.deepEqual(getDone({ ...EMPTY, row: server.row }), ["2.1"]);
	}
});

test("a guest's reading joins that of the person", () => {
	const own = change(EMPTY, { ...tick("1.1"), on: "2026-12-29", removed: true }, 1);
	const guest = change(EMPTY, { ...tick("2.1"), on: "2026-12-28" }, 2);
	const both = join(own, guest);
	assert.deepEqual([getDone(both), getLastDay(both), isStopped(both)], [["1.1", "2.1"], "2026-12-29", false]);

	const stopped = change(guest, { ticks: {}, removed: true }, 3);
	assert.deepEqual([own, EMPTY].map((one) => isStopped(join(one, stopped))), [true, false]);
});

test("the plan that was started or read last comes first", () => {
	const row = { plan: "a", done: "1.1", last_read_on: "2026-12-29", removed: false, modified: "2026-12-29T08:00:00.000000" };
	const old = takeRow(EMPTY, row);
	const later = takeRow(EMPTY, { ...row, modified: "2026-12-29T09:00:00.000000" });
	const read = change(old, { ...tick("2.1"), on: "2026-12-30" }, 1);
	const started = change(EMPTY, { ticks: {}, removed: false }, 2);
	assert.deepEqual([old, read, later, started].sort(compare), [started, read, later, old]);
});

/** Two phones tick, answers get lost, and the phones store at any moment. In the end all three hold the same. */
test("random stories", () => {
	let seed = 7;
	const roll = (count: number) => (seed = (seed * 48271) % 2147483647) % count;
	for (let story = 0; story < 2000; story++) {
		const server = new Server();
		const phones: Progress[] = [EMPTY, EMPTY];
		const send = (one: number, isLost: boolean) => {
			const sent = phones[one].changes;
			if (!sent) return;
			const row = server.save(sent);
			if (!isLost) phones[one] = settle(phones[one], sent, row);
		};
		for (let step = 0; step < 12; step++) {
			const one = roll(2);
			const action = roll(5);
			if (action < 2) phones[one] = change(phones[one], { ticks: { [`${roll(4) + 1}.1`]: roll(3) > 0 }, on: `2026-12-${10 + step}` }, step);
			else if (action === 2) send(one, roll(2) === 0);
			else if (action === 3) phones[one] = change(phones[one], { ticks: {}, removed: roll(2) > 0 }, step);
			else phones[one] = takeRow(phones[one], server.row);
		}
		for (const one of [0, 1, 0]) {
			send(one, false);
			phones[one] = takeRow(phones[one], server.row);
		}
		const [first, second] = phones.map((phone) => [getDone(phone).sort(), getLastDay(phone), isStopped(phone)]);
		assert.deepEqual(first, second, `story ${story}`);
		assert.deepEqual(phones.map((phone) => phone.changes), [null, null]);
	}
});
