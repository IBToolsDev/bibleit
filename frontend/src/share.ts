// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { toast } from "frappe-ui";

import type { Bible } from "@/data/bible";
import { getReference } from "@/data/bible";
import { readPassage } from "@/data/passages";
import { __ } from "@/data/translate";

/** The address of a passage always names the Bible, so everyone who gets it sees the same words. */
export function getAddress(bible: Bible, passage: string): string {
	return `${window.location.origin}/read/${bible.name}/${passage}`;
}

/** The words with all that belongs to them. A Bible that is not in the public domain needs its credit. */
export function getShareText(bible: Bible, passage: string, words: string): string {
	const lines = [words, `${getReference(bible, readPassage(passage)!)}, ${bible.title}`];
	if (needsCredit(bible)) lines.push(getCredit(bible));
	return [...lines, getAddress(bible, passage)].join("\n");
}

export function needsCredit(bible: Bible): boolean {
	return bible.license !== "Public Domain";
}

/** The Bible that a church brings itself has its license in the credit. */
export const getCredit = (bible: Bible): string => [bible.credit, bible.license].filter(Boolean).join(" ");

/** Open the share sheet of the phone. Where there is none, copy the text. */
export async function share(text: string): Promise<void> {
	if (!navigator.share) return copy(text);
	try {
		await navigator.share({ text });
	} catch (error) {
		// The person closed it.
		if (!(error instanceof DOMException && error.name === "AbortError")) await copy(text);
	}
}

export async function copy(text: string): Promise<void> {
	try {
		await navigator.clipboard.writeText(text);
		toast.success(__("Copied"));
	} catch {
		// A site without HTTPS has no clipboard.
		toast.error(__("This browser does not let us copy. Select the words and copy them yourself."));
	}
}
