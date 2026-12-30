// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// `group.ts`, with the cases that `bibleit/tests/test_groups.py` reads too.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { type Group, applyTogether, dateReadings, getGroupReading, getNextDay, getPlace, getVersePlace, isGroupKey, isInOrder, moveDay } from "./group.ts";

const CASES = JSON.parse(readFileSync(new URL("../../../bibleit/tests/cases/groups.json", import.meta.url), "utf-8"));
const KEY = "0123456789abcdef";
const WEEKS = ["2026-12-29 MRK.1", "2027-01-05 MRK.2 PSA.2", "2027-01-12 MRK.3"];
const make = (values: Partial<Group> = {}): Group => ({ name: "", title: "", version: 1, progress_key: KEY, readings: WEEKS, read_together: 0, read_before: 0, verses: [], leaders: [], is_leader: true, shows_reading: false, ...values });

test("the place of a group", () => {
	for (const { why, readings, read_together, today, place } of CASES) assert.equal(getPlace({ readings, read_together }, today), place, why);
});

test("where a person is", () => {
	const today = "2027-01-01";
	assert.deepEqual(getGroupReading(make(), [], today), { step: 2, open: ["MRK.2", "PSA.2"] }, "without a tick, where the group is");
	assert.deepEqual(getGroupReading(make(), ["2.1"], today), { step: 2, open: ["PSA.2"] });
	assert.deepEqual(getGroupReading(make(), ["1.1"], "2027-01-12"), { step: 2, open: ["MRK.2", "PSA.2"] }, "behind the group");
	assert.deepEqual(getGroupReading(make({ read_together: 2 }), ["1.1"], today), { step: 3, open: ["MRK.3"] }, "the group read it aloud");
	assert.deepEqual(getGroupReading(make({ read_together: 1 }), [], "2027-02-01"), { step: 2, open: ["MRK.2", "PSA.2"] });
	assert.deepEqual(getGroupReading(make(), ["9.1"], today), { step: 2, open: ["MRK.2", "PSA.2"] }, "a tick that means nothing");
	assert.deepEqual(getGroupReading(make({ read_before: 2 }), ["1.1"], today), { step: 3, open: ["MRK.3"] }, "read aloud before it went by its days again");
	assert.deepEqual(getGroupReading(make({ read_before: 2 }), [], "2026-12-29"), { step: 3, open: ["MRK.3"] });
	assert.equal(getGroupReading(make(), [], "2027-02-01"), null);
	assert.equal(getGroupReading(make({ readings: [] }), [], today), null);
});

test("what waits for a signal counts here at once", () => {
	const one = { progress_key: KEY, step: 2, on: "2027-01-05" };
	const undo = { progress_key: KEY, step: 0, instead_of: 2 };
	const get = (group: Group, ...waiting: Parameters<typeof applyTogether>[1]) => applyTogether(group, waiting).read_together;
	assert.equal(get(make(), one), 2);
	assert.equal(get(make(), one, undo), 0, "back to the days");
	assert.equal(get(make({ read_together: 3 }), one, undo), 3, "another leader went on");
	assert.equal(get(make(), { ...one, progress_key: "another" }), 0);
	assert.deepEqual(applyTogether(make({ finished: [{ step: 2, names: ["Ann"], others: 1 }] }), [one]).finished, []);
});

test("the verse of the week", () => {
	const verses = ["2026-12-27", "2027-01-03"].map((learn_by) => ({ passage: "JHN.3.16", bible: "kjv", learn_by }));
	for (const [today, place] of [["2026-12-20", 0], ["2026-12-27", 0], ["2026-12-28", 1], ["2027-02-01", 1]] as const) assert.equal(getVersePlace(verses, today), place, today);
	assert.equal(getVersePlace([], "2027-01-01"), -1);
});

test("the days of the readings", () => {
	assert.deepEqual(dateReadings(["MRK.1", "MRK.2 PSA.2"], "Week", "2026-12-29"), WEEKS.slice(0, 2));
	assert.deepEqual(dateReadings(["MRK.1", "MRK.2"], "Day", "2026-12-31"), ["2026-12-31 MRK.1", "2027-01-01 MRK.2"]);

	const days = WEEKS.map((line) => line.slice(0, 10));
	const today = "2027-01-06";
	assert.equal(getNextDay(days, today), "2027-01-19");
	assert.equal(getNextDay(["2027-01-05", "2027-01-06"], today), "2027-01-07", "each day");
	assert.equal(getNextDay(["2027-01-05"], today), "2027-01-12");
	assert.equal(getNextDay(["2027-01-05", "2027-01-05"], today), "2027-01-12");
	assert.equal(getNextDay([], today), "2027-01-13");
	assert.equal(getNextDay(["2026-01-01"], today), "2027-01-13", "never in the past");

	assert.deepEqual(moveDay(days, 1, "2027-01-07", true), ["2026-12-29", "2027-01-07", "2027-01-14"]);
	assert.deepEqual(moveDay(days, 1, "2027-01-20", false), ["2026-12-29", "2027-01-20", "2027-01-12"]);
	assert.equal(isInOrder(days), true);
	assert.equal(isInOrder(moveDay(days, 1, "2027-01-20", false)), false);
});

test("the key of a group is no name of a plan", () => {
	assert.equal(isGroupKey(KEY), true);
	for (const name of ["bible-365", "new-testament-90", "3f1f9f4e-5c59-4b0e-9d0e-0b1f8f6c2f11"]) assert.equal(isGroupKey(name), false, name);
});
