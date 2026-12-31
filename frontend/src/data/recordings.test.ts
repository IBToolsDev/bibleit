// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { type Bible, type Recording } from "./bible.ts";
import { BOOKS } from "./passages.ts";
import { chooseRecording, getReaderName, getRecordings, getSoundAddress } from "./recordings.ts";

const catalog = JSON.parse(readFileSync(new URL("../../../bibleit/library/catalog.json", import.meta.url), "utf-8"));
const getBible = (code: string): Bible => catalog.find((work: { code: string }) => work.code === code);
const getReaders = (code: string, chapter: string) => getRecordings(getBible(code), chapter).map(({ reader }) => reader);

// As openbible.com wrote them in the names of its files in December 2026.
const PUBLISHED =
	"Gen Exo Lev Num Deu Jos Jdg Rut 1Sa 2Sa 1Ki 2Ki 1Ch 2Ch Ezr Neh Est Job Psa Pro Ecc Sng " +
	"Isa Jer Lam Ezk Dan Hos Jol Amo Oba Jon Mic Nam Hab Zep Hag Zec Mal " +
	"Mat Mrk Luk Jhn Act Rom 1Co 2Co Gal Eph Php Col 1Th 2Th 1Ti 2Ti Tts Phm " +
	"Heb Jas 1Pe 2Pe 1Jn 2Jn 3Jn Jud Rev";

test("the address of a chapter", () => {
	const [souer, gilbert] = getBible("bsb").recordings!;
	const [david, sophia] = getBible("kjv").recordings!;
	assert.equal(getSoundAddress(souer, "JHN.3"), "https://openbible.com/audio/souer/BSB_43_Jhn_003.mp3");
	assert.equal(getSoundAddress(gilbert, "TIT.1"), "https://openbible.com/audio/gilbert/BSB_56_Tts_001_G.mp3");
	assert.equal(getSoundAddress(david, "PSA.119"), "https://openbible.com/audio/kjv/KJV_19_Psa_119.mp3");
	assert.equal(getSoundAddress(sophia, "1SA.10"), "https://openbible.com/audio/kjv_sophia/KJV_09_1Sa_010_S.mp3");
});

test("each book has the name that the publisher gave it", () => {
	const recording = { address: "{number} {book}" } as Recording;
	assert.deepEqual(
		BOOKS.map((code) => getSoundAddress(recording, `${code}.1`)),
		PUBLISHED.split(" ").map((name, place) => `${String(place + 1).padStart(2, "0")} ${name}`),
	);
});

test("a person comes before what is perhaps a computer voice", () => {
	assert.deepEqual(getReaders("bsb", "JHN.3"), ["Bob Souer", "Jordan Scott Gilbert"]);
	assert.deepEqual(getReaders("kjv", "JHN.3"), ["David", "Sophia"]);
	for (const { recordings } of catalog) {
		const voices = (recordings ?? []).map(({ credit }: Recording) => credit.startsWith("Perhaps a computer voice"));
		assert.deepEqual(voices, [...voices].sort());
	}
});

test("a reader is left out where the file holds another chapter", () => {
	for (const chapter of ["JDG.17", "LUK.14"]) assert.deepEqual(getReaders("bsb", chapter), ["Bob Souer"]);
	assert.equal(getReaders("bsb", "JDG.16").length, 2);
});

test("the reader that a person chose reads wherever they can", () => {
	const choose = (chapter: string, reader?: string) => chooseRecording(getBible("bsb"), chapter, reader)?.reader;
	assert.equal(choose("JHN.3", "Jordan Scott Gilbert"), "Jordan Scott Gilbert");
	assert.equal(choose("LUK.14", "Jordan Scott Gilbert"), "Bob Souer");
	assert.equal(choose("JHN.3"), "Bob Souer");
	assert.equal(choose("JHN.3", "Someone who has left"), "Bob Souer");
	assert.equal(chooseRecording({} as Bible, "JHN.3"), undefined);
});

test("a voice that the publisher does not explain is perhaps a computer voice, never one for sure", () => {
	assert.equal(getReaderName(getBible("kjv").recordings![0]), "David, perhaps a computer voice");
	assert.equal(getReaderName(getBible("kjv").recordings![1]), "Sophia, perhaps a computer voice");
	assert.equal(getReaderName(getBible("bsb").recordings![0]), "Bob Souer");
});

test("a Bible that nobody reads, and start data from before the recordings", () => {
	assert.deepEqual(getRecordings({ recordings: [] } as unknown as Bible, "JHN.3"), []);
	assert.deepEqual(getRecordings({} as Bible, "JHN.3"), []);
});
