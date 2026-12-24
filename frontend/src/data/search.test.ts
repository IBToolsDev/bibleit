// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// `search.ts`, with the cases that `bibleit/tests/test_search.py` reads too.

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { fold } from "./search.ts";

const cases = JSON.parse(readFileSync(new URL("../../../bibleit/tests/cases/search.json", import.meta.url), "utf-8"));

test("fold", () => {
	for (const { text, folded } of cases.fold) assert.equal(fold(text), folded, text);
});
