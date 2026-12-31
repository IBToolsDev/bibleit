// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { computed, reactive, watch } from "vue";

import { isOffline } from "./api";
import { type Bible, getChapterTitle, getNeighbor } from "./bible";
import { findBible } from "./boot";
import { type Step, chosen, findReading, getStepChapters } from "./plans";
import { chooseRecording, getReaderName, getRecordings, getSoundAddress } from "./recordings";
import { keep, readKept } from "./settings";

// The one owner of what is read aloud. The sound comes from the publisher's server. The app keeps
// none of it, but the browser can, in a cache of its own that no page can clear.

const KEPT = "bibleit-listen";
export const SPEEDS = [0.75, 1, 1.25, 1.5, 2];
/** Minutes, or the end of the chapter that plays. 0 is off. */
export const TIMERS = [0, "chapter", 15, 30, 60] as const;
export type Timer = (typeof TIMERS)[number];

/** What stays on this device. */
interface Kept {
	/** The open chapter, such as "JHN.3", and the code of its Bible. "" when the person has closed the player. */
	work: string;
	chapter: string;
	/** Where it stopped, and how long it is: 0 until the sound has told it. */
	second: number;
	length: number;
	speed: number;
	/** Who reads each Bible, as the person chose. */
	readers: Record<string, string>;
	/** The person has read where the sound comes from. */
	isTold: boolean;
	/** When the sound began last, in milliseconds: the newest window reads. */
	started: number;
	/** The reading of a plan or a group that is heard. It stays when the person ticks it while it plays. */
	reading: Step | null;
}
const EMPTY: Kept = { work: "", chapter: "", second: 0, length: 0, speed: 1, readers: {}, isTold: false, started: 0, reading: null };
export const player = reactive({
	...EMPTY,
	...readKept<Kept>(KEPT),
	/** "waiting" while the sound is on its way. */
	state: "paused" as "paused" | "waiting" | "playing",
	problem: "" as "" | "signal" | "other",
	timer: 0 as Timer,
	/** When the timer stops the sound, in milliseconds. */
	until: 0,
});

let savedSecond = player.second;
function save(): void {
	const { state: _state, problem: _problem, timer: _timer, until: _until, ...kept } = player;
	savedSecond = player.second;
	keep(KEPT, kept);
}

/** What is open in the player. Nothing when the site has no recording of it any more. */
export const track = computed(() => {
	const bible = findBible(player.work);
	const recording = bible && player.chapter ? chooseRecording(bible, player.chapter, player.readers[bible.name]) : undefined;
	return bible && recording ? { bible, chapter: player.chapter, recording } : undefined;
});
export const isPlaying = (bible: Bible, chapter: string): boolean => player.state !== "paused" && player.work === bible.name && player.chapter === chapter;

const audio = new Audio();
audio.preload = "none";
applySpeed();

/* The chapters */

/** Only for a chapter that the person opens. What comes after a chapter does not change by a pause or a restart. */
function findStep(): void {
	const found = findReading(player.chapter);
	player.reading = found ? { plan: found.plan, step: found.step } : null;
}
/** The chapters of the reading to hear, or none when this one does not belong to it. */
const getReadingChapters = () => (player.reading ? getStepChapters(player.reading, player.chapter) : []);

// Whoever opens a reading hears the rest of it, also when its chapter is in the player already.
watch(chosen, (step) => {
	if (!step || !getStepChapters(step, player.chapter).length) return;
	player.reading = step;
	save();
});

/** The chapter that comes by itself: the next one of the reading, and none at its end, else the next one of the Bible. */
function getNext(step: -1 | 1): string | undefined {
	const chapters = getReadingChapters();
	const next = chapters.length ? chapters[chapters.indexOf(player.chapter) + step] : getNeighbor(track.value!.bible, player.chapter, step);
	return hasSound(next) ? next : undefined;
}
const hasSound = (chapter?: string) => Boolean(chapter && getRecordings(track.value!.bible, chapter).length);

/** Where the two buttons lead. They also lead out of a reading. */
const getBeside = (step: -1 | 1) => {
	if (!track.value) return undefined;
	const neighbor = getNeighbor(track.value.bible, player.chapter, step);
	return getNext(step) ?? (hasSound(neighbor) ? neighbor : undefined);
};
export const before = computed(() => getBeside(-1));
export const after = computed(() => getBeside(1));

function open(work: string, chapter: string): void {
	Object.assign(player, { work, chapter, second: 0, length: 0, problem: "" });
}

/* What the person does */

/** Play the chapter that a page shows, or go on in it. */
export function listen(bible: Bible, chapter: string): void {
	player.isTold = true;
	if (player.work !== bible.name || player.chapter !== chapter) {
		open(bible.name, chapter);
		findStep();
	}
	save();
	play();
}

export function play(): void {
	if (player.until && Date.now() >= player.until) setTimer(0);
	start();
}

export const pause = (): void => audio.pause();

/** Go to the chapter before or after. A player that stands still stays so. */
export function turn(chapter: string | undefined): void {
	if (!chapter) return;
	open(player.work, chapter);
	if (!getReadingChapters().length) findStep();
	save();
	if (player.state !== "paused") start();
}

export function seek(second: number): void {
	// Nobody knows where a chapter ends that has not begun to load.
	if (!player.length) return;
	player.second = Math.min(Math.max(second, 0), player.length);
	if (isLoaded()) audio.currentTime = player.second;
	save();
}
export const skip = (seconds: number): void => seek(player.second + seconds);

export function setSpeed(speed: number): void {
	take({ speed });
	save();
}

export function chooseReader(bible: Bible, reader: string): void {
	take({ readers: { ...player.readers, [bible.name]: reader } });
	save();
}

/** Go on with what the person chose, here or in another window. */
function take(choice: Partial<Kept>): void {
	const before = track.value?.recording;
	Object.assign(player, choice);
	applySpeed();
	if (track.value?.recording !== before && player.state !== "paused") start();
}

let alarm = 0;
export function setTimer(timer: Timer): void {
	clearTimeout(alarm);
	const wait = typeof timer === "number" ? timer * 60_000 : 0;
	Object.assign(player, { timer, until: wait && Date.now() + wait });
	if (wait) alarm = window.setTimeout(sleep, wait);
}
function sleep(): void {
	setTimer(0);
	pause();
}

export function close(): void {
	empty();
	save();
}
function empty(): void {
	unload();
	setTimer(0);
	open("", "");
	player.reading = null;
}

/** The person signs out, and the names of their plans and groups go with them. */
export function forgetReading(): void {
	player.reading = null;
	save();
}

/* The sound */

const getAddress = () => getSoundAddress(track.value!.recording, player.chapter);
const isLoaded = () => audio.readyState > 0 && audio.src === getAddress();

/** Nothing may be awaited before play(): a locked phone lets the next chapter start only at the very end of this one. */
function start(): void {
	player.problem = "";
	if (audio.src !== getAddress()) audio.src = getAddress();
	audio.play().catch((error: DOMException) => {
		// The browser wants a tap first. What else goes wrong comes as an event.
		if (error.name === "NotAllowedError") player.state = "paused";
	});
}

/** The next start asks for the sound again. The events of the old one do not come any more. */
function unload(): void {
	audio.pause();
	audio.removeAttribute("src");
	audio.load();
	player.state = "paused";
}

function fail(problem: "signal" | "other"): void {
	unload();
	player.problem = problem;
	save();
}

function applySpeed(): void {
	// A new address begins with the default one.
	audio.defaultPlaybackRate = audio.playbackRate = player.speed;
}

audio.addEventListener("durationchange", () => {
	if (!Number.isFinite(audio.duration)) return;
	// Another reader needs another time for the same words, so the same part of the chapter counts, not the second.
	if (player.length) player.second *= audio.duration / player.length;
	player.length = audio.duration;
});
audio.addEventListener("loadedmetadata", () => {
	if (player.second) audio.currentTime = player.second;
});
audio.addEventListener("timeupdate", () => {
	// A new address first says that it is at 0.
	if (!isLoaded()) return;
	player.second = audio.currentTime;
	// A timer of a page that sleeps comes late.
	if (player.until && Date.now() >= player.until) sleep();
	else if (Math.abs(player.second - savedSecond) >= 5) save();
});
audio.addEventListener("playing", () => {
	Object.assign(player, { state: "playing", started: Date.now() });
	save();
});
audio.addEventListener("pause", () => {
	// The end of a chapter is a pause too, but the next one begins at once.
	if (audio.ended) return;
	player.state = "paused";
	save();
});
audio.addEventListener("ended", () => {
	const next = getNext(1);
	const isAsleep = player.timer === "chapter";
	if (isAsleep) setTimer(0);
	if (next) open(player.work, next);
	else player.second = 0;
	save();
	if (next && !isAsleep) start();
	else player.state = "paused";
});

/* What goes wrong */

/** Without any sound for so long, there is no signal, whatever the phone says. */
const PATIENCE = 20_000;
let patience = 0;
function wait(): void {
	if (audio.paused) return;
	player.state = "waiting";
	clearTimeout(patience);
	if (isOffline.value) fail("signal");
	else patience = window.setTimeout(() => player.state === "waiting" && fail("signal"), PATIENCE);
}
const waitOn = () => player.state === "waiting" && wait();
audio.addEventListener("waiting", wait);
audio.addEventListener("progress", waitOn);
watch(isOffline, waitOn);

audio.addEventListener("error", async () => {
	// The browser does not say whether the file or the signal is missing. Any answer of the server means a signal.
	const { src } = audio;
	const hasSignal = await fetch(src, { method: "HEAD", mode: "no-cors" }).then(
		() => true,
		() => false,
	);
	if (src === audio.src) fail(hasSignal ? "other" : "signal");
});

/* A page that goes away. A pause is stored already. */
const saveLast = () => player.state !== "paused" && save();
window.addEventListener("pagehide", saveLast);
document.addEventListener("visibilitychange", () => document.visibilityState === "hidden" && saveLast());

/* Another window of the browser. It must not write over a choice, two voices must not read at once, and what "Erase all"
 * has deleted must not come back. The chapter and the second belong to each window. */
window.addEventListener("storage", ({ key }) => {
	if (key !== KEPT) return;
	const kept = readKept<Kept>(KEPT);
	if (!kept) empty();
	const { speed, readers, isTold, started } = { ...EMPTY, ...kept };
	take({ speed, readers, isTold });
	if (started > player.started) pause();
});

/* The controls of the phone: on the locked screen, on headphones and on the keys of a computer. */
const session = navigator.mediaSession as MediaSession | undefined;
const ACTIONS: Partial<Record<MediaSessionAction, MediaSessionActionHandler>> = {
	play,
	pause,
	seekto: ({ seekTime }) => seek(seekTime!),
	seekbackward: ({ seekOffset }) => skip(-(seekOffset ?? 15)),
	seekforward: ({ seekOffset }) => skip(seekOffset ?? 15),
	previoustrack: () => turn(before.value),
	nexttrack: () => turn(after.value),
};
if (session) {
	watch(
		() => track.value && getAddress(),
		() => {
			const { bible, chapter, recording } = track.value ?? {};
			const artwork = [{ src: "/assets/bibleit/images/icon-512.png", sizes: "512x512", type: "image/png" }];
			session.metadata = recording ? new MediaMetadata({ title: getChapterTitle(bible!, chapter!), artist: getReaderName(recording), album: bible!.title, artwork }) : null;
			for (const [action, run] of Object.entries(ACTIONS)) session.setActionHandler(action as MediaSessionAction, recording ? run : null);
		},
		{ immediate: true },
	);
	watch(
		() => (track.value ? player.state : "none"),
		(state) => (session.playbackState = state === "waiting" ? "playing" : state),
	);
	for (const type of ["durationchange", "seeked", "ratechange", "playing"]) {
		audio.addEventListener(type, () => {
			if (audio.duration) session.setPositionState({ duration: audio.duration, playbackRate: audio.playbackRate, position: Math.min(audio.currentTime, audio.duration) });
		});
	}
}
