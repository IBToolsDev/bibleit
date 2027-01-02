// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import assert from "node:assert/strict";
import { test } from "node:test";

import { type Place, cutWords, getLanguage } from "./strongs.ts";

const WORDS = "God so loved the world, that he bore the burdensome load.";
const cut = (words: string, ...places: Place[]) => cutWords(words, places).map(({ text, place }) => (place ? [text, place[2]] : text));

test("a verse is cut at its words, and no sign of it is lost", () => {
	const places: Place[] = [
		[0, "God", "G2316"],
		[7, "loved", "G25"],
		[13, "the world", "G2889"],
		[41, "burden", "G922"],
		[47, "some", "G1722"],
	];
	const pieces = cutWords(WORDS, places);
	assert.equal(pieces.map((piece) => piece.text).join(""), WORDS);
	assert.deepEqual(cut(WORDS, ...places), [
		["God", "G2316"], " so ", ["loved", "G25"], " ", ["the world", "G2889"], ", that he bore the ", ["burden", "G922"], ["some", "G1722"], " load.",
	]);
	assert.deepEqual(cut("Amen", [0, "Amen", "G281"]), [["Amen", "G281"]]);
	assert.deepEqual(cut(WORDS), [WORDS]);
});

test("no number stands on a word of a newer text", () => {
	const places: Place[] = [[0, "God", "G2316"], [7, "loved", "G25"]];
	assert.deepEqual(cut("God loved the world", ...places), ["God loved the world"]);
});

test("the language of a verse", () => {
	const expected = {
		"MAT.1.1": "Greek",
		"REV.22.21": "Greek",
		"GEN.1.1": "Hebrew",
		"MAL.4.6": "Hebrew",
		"EZR.4.7": "Hebrew",
		"EZR.4.7-9": "Hebrew or Aramaic",
		"EZR.6.18": "Hebrew or Aramaic",
		"EZR.6.19": "Hebrew",
		"EZR.7.11": "Hebrew",
		"EZR.7.26-28": "Hebrew or Aramaic",
		"JER.10.11": "Hebrew or Aramaic",
		"JER.10.12": "Hebrew",
		"DAN.2.3": "Hebrew",
		"DAN.2.4": "Hebrew or Aramaic",
		"DAN.4.34": "Hebrew or Aramaic",
		"DAN.8.1": "Hebrew",
		"NEH.4.8": "Hebrew",
	};
	for (const [passage, language] of Object.entries(expected)) assert.equal(getLanguage(passage), language, passage);
});
