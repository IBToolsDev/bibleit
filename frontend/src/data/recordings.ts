// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import type { Bible, Recording } from "./bible.ts";
import { BOOKS } from "./passages.ts";
import { __ } from "./translate.ts";

/** Who reads this chapter aloud, such as "JHN.3". The first one is for whoever has not chosen. */
export function getRecordings(bible: Bible, chapter: string): Recording[] {
	return bible.recordings?.filter(({ left_out }) => !left_out?.includes(chapter)) ?? [];
}

/** The recording by this reader. Where they are left out, or nobody was chosen, the first one. */
export function chooseRecording(bible: Bible, chapter: string, reader?: string): Recording | undefined {
	const recordings = getRecordings(bible, chapter);
	return recordings.find((one) => one.reader === reader) ?? recordings[0];
}

/** Such as "Bob Souer", or "David, perhaps a computer voice". */
export function getReaderName({ reader, credit }: Recording): string {
	return credit.startsWith("Perhaps a computer voice") ? __("{0}, perhaps a computer voice", [reader]) : reader;
}

/** The address of the sound of a chapter. openbible.com writes "Jhn" for JHN and "1Sa" for 1SA, but "Tts" for TIT. */
export function getSoundAddress({ address }: Recording, chapter: string): string {
	const [code, number] = chapter.split(".");
	const book = code === "TIT" ? "Tts" : code.toLowerCase().replace(/[a-z]/, (letter) => letter.toUpperCase());
	return address
		.replace("{number}", String(BOOKS.indexOf(code) + 1).padStart(2, "0"))
		.replace("{book}", book)
		.replace("{chapter}", number.padStart(3, "0"));
}
