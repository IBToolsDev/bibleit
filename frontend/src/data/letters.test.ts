// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import assert from "node:assert/strict";
import { test } from "node:test";

import { getFirstLetters } from "./letters.ts";

const cases: [script: string, words: string, letters: string][] = [
	["the KJV", "For God so loved the world, that he gave his only begotten Son", "F G s l t w, t h g h o b S"],
	["words with an apostrophe", "Thy father\u2019s commandment, my son: don't forsake", "T f c, m s: d f"],
	["accents, also as signs of their own", "\u00c9ternel e\u0301t\u00e9", "\u00c9 e\u0301"],
	["Hebrew with vowels and a maqaf", "\u05de\u05b4\u05d6\u05b0\u05de\u05d5\u05b9\u05e8 \u05dc\u05b0\u05d3\u05b8\u05d5\u05b4\u05d3 \u05db\u05bc\u05b8\u05dc\u05be\u05d4\u05b8\u05d0\u05b8\u05e8\u05b6\u05e5", "\u05de\u05b4 \u05dc\u05b0 \u05db\u05bc\u05b8\u05be\u05d4\u05b8"],
	["Chinese", "\u795e\u7231\u4e16\u4eba\uff0c\u751a\u81f3\u5c06\u4ed6\u7684\u72ec\u751f\u5b50\u8d50\u7ed9\u4ed6\u4eec\uff0c", "\u795e\uff0c\u751a\uff0c"],
	["Thai", "\u0e40\u0e1e\u0e23\u0e32\u0e30\u0e27\u0e48\u0e32\u0e1e\u0e23\u0e30\u0e40\u0e08\u0e49\u0e32 \u0e17\u0e23\u0e07\u0e23\u0e31\u0e01\u0e42\u0e25\u0e01", "\u0e40 \u0e17"],
	["numbers", "threescore and 10 years", "t a 1 y"],
];
for (const [script, words, letters] of cases) test(`first letters: ${script}`, () => assert.equal(getFirstLetters(words), letters));
