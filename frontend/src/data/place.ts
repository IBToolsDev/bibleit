// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { ref } from "vue";

import { get, getSessionUser, send } from "./api";
import { type Bible, getChapter, hasStart } from "./bible";
import { findBible, refreshBoot } from "./boot";
import { choose, takeAccount, takeFirst } from "./mybible";
import { readPassage } from "./passages";
import { getToken, hasSession, person } from "./person";
import { GUEST } from "./phone";
import { call, makeSync } from "./server";
import { keep, myBible, place, readKept } from "./settings";

// The Bible of the person and where they stopped, for their other devices. The page never jumps by itself: it only offers
// the way.

interface Known {
	user: string;
	/** When the server got the place that this device knows. Another time means another device. */
	time: string;
}
const KNOWN = "bibleit-known-place";

/** The account can still say which Bible the person reads, so nobody asks them yet. Where the server asks in its page
 * (templates/read/body.html), it has looked there. */
export const isAccountAwaited = ref(![GUEST, ""].includes(getSessionUser()) && !document.querySelector("#which-bible"));

/** Send the place each time the app is put away, and look for a newer one when it opens or comes back. */
export function startPlace(offer: (bible: Bible, passage: string) => void): void {
	let sent = `${place.work}/${place.passage}`;
	const look = () =>
		findPlace(offer)
			.catch(console.error)
			.finally(() => (isAccountAwaited.value = false));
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
	// The Bible can be newer than the start data that this device has kept.
	if (there?.bible && !findBible(there.bible)) await refreshBoot();
	Object.assign(myBible, takeAccount(myBible, findBible(there?.bible)));
	if (!there?.passage) return;
	// Whoever never chose reads on in the Bible where they stopped, on a device that knows none.
	Object.assign(myBible, takeFirst(myBible, findBible(there.work)));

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
	if (hasSession()) sendBible();
}

/** One request at a time, so that the last choice is the one that stays. */
const sendBible = makeSync("bibleit-my-bible", () => call<void>("member.save_bible", { work: myBible.work }).catch(() => {}));
