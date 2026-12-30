// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { get, send } from "./api";
import { type Bible, getChapter, hasStart } from "./bible";
import { findBible } from "./boot";
import { choose, takeAccount } from "./mybible";
import { readPassage } from "./passages";
import { getToken, hasSession, person } from "./person";
import { call } from "./server";
import { keep, myBible, place, readKept } from "./settings";

// The Bible of the person and where they stopped, for their other devices. The page never jumps by itself: it only offers
// the way.

interface Known {
	user: string;
	/** When the server got the place that this device knows. Another time means another device. */
	time: string;
}
const KNOWN = "bibleit-known-place";

/** Send the place each time the app is put away, and look for a newer one when it opens or comes back. */
export function startPlace(offer: (bible: Bible, passage: string) => void): void {
	let sent = `${place.work}/${place.passage}`;
	const look = () => findPlace(offer).catch(console.error);
	look();

	document.addEventListener("visibilitychange", () => {
		if (document.visibilityState === "visible") return void look();
		const here = `${place.work}/${place.passage}`;
		if (here === sent || !hasSession()) return;
		sendPlace().then(
			() => (sent = here),
			() => {},
		);
	});
}

async function sendPlace(): Promise<void> {
	const token = await getToken();
	if (token === undefined) return;
	const { message } = await send("POST", "method/bibleit.api.member.save_place", place, token, true);
	keep(KNOWN, { user: person.user, time: message });
}

async function findPlace(offer: (bible: Bible, passage: string) => void): Promise<void> {
	if (!hasSession()) return;
	const there = await get<{ bible?: string; work?: string; passage?: string; time?: string } | null>("member.get_place");
	Object.assign(myBible, takeAccount(myBible, findBible(there?.bible)));
	if (!there?.passage) return;

	const known = readKept<Known>(KNOWN);
	if (known?.user === person.user && known.time === there.time) return;
	keep(KNOWN, { user: person.user, time: there.time });

	const passage = readPassage(there.passage)!;
	const isHere = readPassage(place.passage) && getChapter(place.passage) === getChapter(there.passage);
	const bible = [myBible.work, there.work].map(findBible).find((one) => one && hasStart(one, passage));
	if (!isHere && bible) offer(bible, there.passage);
}

/** The person chose this Bible here. Their account gets it for a new device, and this one does not need the answer. */
export function chooseBible(bible: Bible): void {
	Object.assign(myBible, choose(bible));
	if (hasSession()) call("member.save_bible", { work: bible.name }).catch(() => {});
}
