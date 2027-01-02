// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import assert from "node:assert/strict";
import { test } from "node:test";

import { type Original, type OriginalChapter, getOriginals, nameOriginals, readName } from "./interlinear.ts";

const word = (text: string): Original => [text, "", "", ""];
const PART: OriginalChapter = {
	verses: { 1: [word("a"), word("b")], 2: [word("c")], 3: [word("d")] },
	kjv: { 2: [word("C"), word("D")], 3: [], 4: [word("E")] },
};
const read = (bible: string, verse: number) => getOriginals(PART, bible, verse).map(([text]) => text);

test("the KJV has the words of its own text, and every other Bible the usual ones", () => {
	assert.deepEqual([1, 2, 3, 4, 5].map((verse) => read("kjv", verse)), [["a", "b"], ["C", "D"], [], ["E"], []]);
	assert.deepEqual([1, 2, 3, 4, 5].map((verse) => read("bsb", verse)), [["a", "b"], ["c"], ["d"], [], []]);
});

test("each word has a name that finds it again", () => {
	const named = nameOriginals(PART, "kjv", "1JN.5", 1, 2);
	assert.deepEqual(named.map(({ article }) => article), ["1JN.5.1#0", "1JN.5.1#1", "1JN.5.2#0", "1JN.5.2#1"]);
	for (const { article, word: found } of named) {
		const { chapter, verse, place } = readName(article);
		assert.equal(chapter, "1JN.5");
		assert.equal(getOriginals(PART, "kjv", verse)[place], found);
	}
});
