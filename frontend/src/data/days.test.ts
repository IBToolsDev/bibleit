// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import assert from "node:assert/strict";
import { test } from "node:test";

import { addDays, countDays, getDate, getDayName, getToday } from "./days.ts";

test("a day is a day, also where the clock changes and at the end of a year", () => {
	assert.equal(addDays("2026-03-28", 1), "2026-03-29");
	assert.equal(addDays("2026-12-31", 1), "2027-01-01");
	assert.equal(addDays("2028-02-28", 1), "2028-02-29");
	assert.equal(countDays("2026-03-01", "2026-04-01"), 31);
	assert.equal(getToday(new Date(2026, 0, 5, 23, 59)), "2026-01-05");
	assert.equal(getToday(new Date(2026, 0, 5, 0, 1)), "2026-01-05");
});

test("a day that is a week away has its date", () => {
	assert.equal(getDayName("2027-01-05", "2026-12-30", "en"), "Tuesday");
	assert.equal(getDayName("2027-01-06", "2026-12-30", "en"), "Wednesday, January 6");
});

test("a day with its month", () => {
	const today = "2026-12-30";
	assert.equal(getDate("2027-01-05", today, "en"), "Tuesday, January 5");
	assert.equal(getDate("2027-01-05", today, "en", true), "Jan 5");
	assert.equal(getDate("2028-01-05", today, "en"), "Wednesday, January 5, 2028");
});
