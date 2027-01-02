<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<WhichBible v-if="question" :is-gone="question === 'gone'" />
	<div v-else-if="!address" class="mx-auto max-w-[40rem] px-6 py-16 text-center">
		<Drawing name="bible" />
		<h1 class="mt-6 text-xl-semibold text-ink-gray-9">{{ isOut ? __("This site has no Bible for guests yet") : __("This site has no Bible yet") }}</h1>
		<Button v-if="isOut" size="lg" variant="solid" class="big mt-4 px-5" :label="__('Sign in')" @click="openSheet('signin')" />
		<a v-if="boot.can_add_bibles" class="link mt-3" href="/desk/bit-work">{{ __("Add a Bible") }}</a>
	</div>
	<template v-else>
		<header
			ref="bar"
			class="sticky top-0 z-10 border-b border-outline-gray-1 bg-surface-base pt-[env(safe-area-inset-top)] transition-transform duration-200 print:hidden"
			:class="isBarHidden ? '-translate-y-full' : ''"
			@focusin="isBarHidden = false"
		>
			<div class="flex min-h-[52px] items-center gap-0.5 px-1.5">
				<div class="flex min-w-0 flex-1 flex-wrap items-center ps-1.5">
					<button type="button" class="flex min-h-11 items-center gap-1 rounded-5 px-2 text-xl-semibold text-ink-gray-9 hover:bg-surface-gray-2 max-[359px]:px-1 max-[359px]:text-lg-semibold" :aria-label="__('{0}. Go to', [title])" @click="openSheet('goto', { bible: address.bible })">
						<bdi class="line-clamp-3 break-words text-start">{{ title }}</bdi>
						<span class="lucide-chevron-down size-[16px] shrink-0 text-ink-gray-6" aria-hidden="true" />
					</button>
					<button v-if="boot.bibles.length > 1" type="button" class="flex min-h-11 min-w-11 items-center gap-1 rounded-5 px-2 text-lg text-ink-gray-7 hover:bg-surface-gray-2" :aria-label="__('{0}. Bibles', [address.bible.title])" @click="openSheet('bibles', { bible: address.bible, passage: asked })">
						<bdi>{{ address.bible.short_title }}</bdi>
						<span class="lucide-chevron-down size-4 shrink-0 text-ink-gray-6" aria-hidden="true" />
					</button>
					<button v-else type="button" class="flex min-h-11 min-w-11 items-center rounded-5 px-2 text-lg text-ink-gray-7 hover:bg-surface-gray-2" :aria-label="__('{0}: credit and license', [address.bible.title])" @click="openSheet('credit', { bible: address.bible })">
						<bdi>{{ address.bible.short_title }}</bdi>
					</button>
				</div>
				<!-- With large text in the browser these buttons do not grow, so that the name of the chapter has room. -->
				<button v-if="getRecordings(address.bible, chapter!).length" type="button" class="flex size-[44px] shrink-0 items-center justify-center rounded-full text-ink-gray-7 hover:bg-surface-gray-2" :aria-label="isHeard ? __('Pause') : __('Listen')" @click="tapListen()">
					<span :class="isHeard ? 'lucide-pause' : 'lucide-headphones'" class="size-[22px]" aria-hidden="true" />
				</button>
				<button type="button" class="flex size-[44px] shrink-0 items-center justify-center rounded-full text-ink-gray-7 hover:bg-surface-gray-2" :aria-label="__('Text settings')" @click="openSheet('text')">
					<span class="lucide-a-large-small size-[24px]" aria-hidden="true" />
				</button>
				<YouButton v-if="isMobile" />
			</div>
			<p v-if="address.message" class="flex min-h-11 flex-wrap items-center justify-center gap-x-2.5 border-t border-outline-gray-1 px-4 text-base text-ink-gray-8" role="status">
				<span class="py-1">{{ address.message }}</span>
				<RouterLink v-if="address.link" class="link text-base-medium" :to="address.link.to">{{ address.link.label }}</RouterLink>
			</p>
			<p v-else-if="mine || isLeftOut" class="flex min-h-11 flex-wrap items-center justify-center gap-x-2.5 border-t border-outline-gray-1 px-4 text-base text-ink-gray-8" role="status">
				<span class="py-1">{{ isLeftOut ? __("The {0} has no such passage.", [address.bible.short_title]) : __("This link shows the {0}.", [address.bible.short_title]) }}</span>
				<button v-if="mine" type="button" class="link text-base-medium" @click="router.push(getWay(mine, asked, address.bible, route.query))">{{ __("Open it in your {0}.", [mine.short_title]) }}</button>
			</p>
			<button v-else-if="nextReading" type="button" class="flex min-h-11 w-full items-center justify-center gap-1.5 border-t border-outline-gray-1 px-4 text-base text-ink-gray-7 hover:text-ink-gray-9" @click="openReading()">
				<bdi>{{ __("Next: {0}", [getName(address.bible, nextReading.open[0])]) }}</bdi><span class="lucide-arrow-right size-4 rtl:-scale-x-100" aria-hidden="true" />
			</button>
		</header>

		<div class="mx-auto w-full px-6 pb-28 pt-6 lg:pb-14 lg:pt-10" :class="second ? 'max-w-[72rem] lg:px-10' : 'max-w-[40rem]'" :style="{ paddingBottom: room ? `${room}px` : '' }">
			<h1 :class="page && second ? 'sr-only' : 'quote mb-5 text-balance break-words text-[2rem] leading-tight text-ink-gray-9'" v-bind="language"><bdi>{{ title }}</bdi></h1>

			<TwoBibles v-if="page && second" ref="twoBibles" :chapter="chapter!" :first="address.bible" :words="page.words" :second="second" :second-words="secondPage?.words ?? ''" :failure="secondFailure" :bar="barHeight" :aria-label="title" @click="onTap" @close="router.replace({ path: route.path })" @again="loadSecond()" />
			<!-- eslint-disable-next-line vue/no-v-html -->
			<article v-else-if="page" class="scripture" tabindex="-1" :class="{ lines: text.lines, red: text.red }" v-bind="language" :data-work="address.bible.name" :aria-label="title" @click="onTap" v-html="page.words" />
			<div v-else-if="failure" role="status">
				<Drawing name="cloud" class="mb-4 [&_svg]:!ms-0" />
				<p class="text-xl-semibold text-ink-gray-9">{{ failure === "signal" ? __("This chapter needs a signal") : __("This chapter did not load") }}</p>
				<Button size="lg" variant="outline" class="big mt-4 px-5" :label="__('Try again')" @click="load()" />
				<template v-if="booksHere.length || othersHere.length">
					<h2 class="mt-8 text-base-medium text-ink-gray-6">{{ isPhone ? __("On this phone") : __("On this device") }}</h2>
					<Row v-for="bible in othersHere" :key="bible.name" icon="lucide-book-open" :label="getChapterTitle(bible, chapter!)" :aside="bible.title" @click="router.push(`/${bible.name}/${asked}`)" />
					<Row v-for="book in booksHere" :key="book.code" icon="lucide-book-open" :label="book.name" @click="router.push({ path: `/${address.bible.name}/${book.code}`, query: route.query })" />
				</template>
			</div>
			<p v-else class="is-late flex items-center gap-2.5 text-p-lg text-ink-gray-7" role="status"><LoadingIndicator class="size-4" />{{ __("Waiting for the signal") }}</p>

			<div class="mt-8">
				<div ref="end" />
				<Teleport v-if="page" :to="endPlace"><ReadingEnd :bible="address.bible" :chapter="chapter!" /></Teleport>
				<nav class="flex flex-wrap items-stretch gap-2.5 print:hidden" :aria-label="__('Chapters')">
					<RouterLink v-if="before" :to="{ path: `/${address.bible.name}/${before}`, query: route.query }" class="flex min-h-14 min-w-14 items-center justify-center rounded-6 bg-surface-gray-2 text-ink-gray-7 hover:bg-surface-gray-3" :aria-label="getChapterTitle(address.bible, before)">
						<span class="lucide-arrow-left size-5 rtl:-scale-x-100" aria-hidden="true" />
					</RouterLink>
					<RouterLink v-if="after" :to="{ path: `/${address.bible.name}/${after}`, query: route.query }" class="flex min-h-14 flex-1 items-center justify-between gap-3 rounded-6 bg-surface-gray-2 px-5 text-xl-medium text-ink-gray-9 hover:bg-surface-gray-3">
						<bdi>{{ getChapterTitle(address.bible, after) }}</bdi><span class="lucide-arrow-right size-5 text-ink-gray-6 rtl:-scale-x-100" aria-hidden="true" />
					</RouterLink>
				</nav>
				<p class="mt-5"><Credit :bible="address.bible" long /></p>
			</div>
		</div>

		<StudyBeside v-if="hasStudy && studied" ref="studyBeside" :key="studyVisit" :bible="address.bible" :passage="studied" @close="router.replace({ path: route.path })" />
		<VerseFoot ref="verseFoot" :bible="tapped.bible" :passage="picked" @close="drop()" @share="sharePicked()" @study="study()" @compare="compare()" />
		<Foot ref="noteFoot" :open="note > 0" :title="__('Footnote {0}', [shownNote.letter])" :aside="second ? shownNote.bible?.short_title : ''" @close="note = 0">
			<!-- eslint-disable-next-line vue/no-v-html -->
			<p class="quote pb-3 pt-1 text-[18px] leading-relaxed text-ink-gray-9" :lang="shownNote.bible?.language" :dir="shownNote.bible?.direction" v-html="shownNote.words" />
		</Foot>
	</template>
</template>

<script setup lang="ts">
import { Button, LoadingIndicator, toast } from "frappe-ui";
import { computed, nextTick, onUnmounted, ref, shallowRef, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

import { type Address, readAddress } from "@/data/address";
import { ApiError } from "@/data/api";
import { type Bible, getChapter, getChapterTitle, getNeighbor, getReference, hasStart } from "@/data/bible";
import { boot, findBible, getOwnBible, hasOriginalWords, listBibles } from "@/data/boot";
import { COLORS, hasColor } from "@/data/colors";
import { dress, getSpan } from "@/data/dress";
import { hasBook, hasChapter, keepHelps, loadChapter } from "@/data/library";
import { getQuestion, takeFirst } from "@/data/mybible";
import { isGuest, marks } from "@/data/notes";
import { type Passage, readPassage, writePassage } from "@/data/passages";
import { choose, findReading, finished, open } from "@/data/plans";
import { isPlaying, listen, pause, player } from "@/data/player";
import { findChapter, getName } from "@/data/readings";
import { getRecordings } from "@/data/recordings";
import { getStop, keepStop, myBible, place, text } from "@/data/settings";
import { canSend, isEnded } from "@/data/server";
import { __ } from "@/data/translate";
import { getQuote, getVerses } from "@/data/words";
import Credit from "@/parts/Credit.vue";
import Drawing from "@/parts/Drawing.vue";
import Foot from "@/parts/Foot.vue";
import ReadingEnd from "@/parts/ReadingEnd.vue";
import Row from "@/parts/Row.vue";
import StudyBeside from "@/parts/StudyBeside.vue";
import TwoBibles from "@/parts/TwoBibles.vue";
import VerseFoot from "@/parts/VerseFoot.vue";
import WhichBible from "@/parts/WhichBible.vue";
import YouButton from "@/parts/YouButton.vue";
import { getVerseNodes, getWay, getWordsBox } from "@/read";
import { getStripes, isBarHidden, isMobile, isPhone, isWide, moveTo, openSheet } from "@/ui";

const route = useRoute();
const router = useRouter();
const bar = ref<HTMLElement>();
const twoBibles = ref<InstanceType<typeof TwoBibles>>();

/* Whoever is not signed in now does not see a Bible that needs an account. */
const isOut = computed(() => isGuest.value || isEnded.value);

/* What the address shows. The place of the person counts only at the moment when the address opens. */
const address = shallowRef<Address>();
/* Why /read asks which Bible the person reads. */
const question = ref<ReturnType<typeof getQuestion>>("");
function readRoute(): void {
	const own = getOwnBible();
	const path = [route.params.address ?? []].flat().join("/");
	question.value = path ? "" : getQuestion(myBible, boot.bibles, boot.starting_bible);
	// The verse where the person stopped is the same one in every Bible.
	const stop = readPassage((getStop() ?? place).passage);
	const stopped = own && stop && hasStart(own, stop) ? writePassage(stop) : undefined;
	address.value = own && !question.value ? readAddress(path, boot.bibles, own, stopped, isOut.value) : undefined;
	if (address.value?.redirect) router.replace({ path: address.value.redirect, query: route.query });
	if (address.value?.showsBooks) openSheet("goto", { bible: address.value.bible });
}
readRoute();
watch([() => boot.bibles, isOut], readRoute);
/* The Bible of the account can come after the page. Only an address that names a Bible stays in that one. */
watch(
	() => myBible.work,
	(work) => {
		if (findBible([route.params.address].flat()[0])) return;
		const stop = getStop();
		if (stop) keepStop(work, stop.passage);
		readRoute();
		note.value = 0;
	},
);
watch(
	() => route.params.address,
	() => {
		const old = key.value;
		readRoute();
		drop();
		note.value = 0;
		if (html.value && key.value === old) arrive();
	},
);

const chapter = computed(() => address.value && getChapter(address.value.passage));
const title = computed(() => (address.value ? getChapterTitle(address.value.bible, chapter.value!) : ""));
const language = computed(() => ({ lang: address.value?.bible.language, dir: address.value?.bible.direction }));
const before = computed(() => address.value && getNeighbor(address.value.bible, chapter.value!, -1));
const after = computed(() => address.value && getNeighbor(address.value.bible, chapter.value!, 1));
/** The passage of the address, else the chapter. */
const asked = computed(() => (address.value?.isAsked ? address.value.passage : chapter.value!));
/** The Bible beside it, which ?with= names. A narrow screen keeps the address, for a tablet that is turned. */
const second = computed(() => {
	const bible = address.value && isWide.value ? findBible([route.query.with].flat()[0]) : undefined;
	return bible?.name === address.value?.bible.name ? undefined : bible;
});
/** Whether what helps with a verse stands beside the text, which ?with=study asks for. No Bible has this code. */
const hasStudy = computed(() => isWide.value && route.query.with === "study" && Boolean(address.value && (boot.studies?.length || hasOriginalWords(address.value.bible, address.value.passage))));
/** The Bible of the person, while the page shows another one. */
const mine = computed(() => {
	const own = findBible(myBible.work);
	return [address.value?.bible.name, second.value?.name].includes(own?.name) ? undefined : own;
});
const booksHere = computed(() => address.value?.bible.books.filter((book) => hasBook(address.value!.bible, book.code)) ?? []);

/* The quiet line to the next reading of a plan, while the chapter belongs to none. */
const nextReading = computed(() => {
	const isIn = findReading(chapter.value!) || (finished.value && findChapter([finished.value.passage], chapter.value!));
	const [first] = open.value;
	return !isIn && first ? { plan: first.name, ...first.next! } : undefined;
});
function openReading(): void {
	const { plan, step, open } = nextReading.value!;
	choose(plan, step);
	router.push({ path: `/${address.value!.bible.name}/${open[0]}`, query: route.query });
}

/* Listening */
const isHeard = computed(() => isPlaying(address.value!.bible, chapter.value!));
function tapListen(): void {
	if (isHeard.value) return pause();
	const { bible } = address.value!;
	if (player.isTold) listen(bible, chapter.value!);
	else openSheet("listen", { bible, passage: chapter.value });
}
/* The page goes on with the voice while it shows the chapter that has ended, unless the person works with a verse. */
watch(
	() => [player.work, player.chapter],
	([work, next], [workBefore, last]) => {
		if (!next || work !== workBefore || work !== address.value?.bible.name || last !== chapter.value || picked.value || note.value) return;
		router.push({ path: `/${work}/${next}`, query: route.query });
	},
);

/* The words */
const html = ref("");
const page = computed(() => (html.value ? dress(html.value) : null));
const failure = ref<"" | "signal" | "other">("");
/* Some Bibles leave out a verse that older copies lack, such as John 5:4. */
const isLeftOut = computed(() => {
	const passage = readPassage(address.value?.passage);
	if (!html.value || !address.value?.isAsked || !passage?.verse) return false;
	return !Array.from(getVerses(html.value).keys()).some((label) => isIn(label, passage));
});
/* The other Bibles that have this chapter on the phone. */
const othersHere = shallowRef<Bible[]>([]);
/* The chapter on the screen, with its Bible and version: a newer text opens too. */
const key = computed(() => address.value && `${address.value.bible.name}/${chapter.value}/${address.value.bible.version}`);

async function load(): Promise<void> {
	const opening = key.value;
	const hadFocus = Boolean(document.querySelector("main :focus"));
	failure.value = html.value = "";
	if (!address.value || address.value.redirect) return;
	const { bible, message } = address.value;
	try {
		const loaded = await loadChapter(bible, chapter.value!);
		if (opening === key.value) html.value = loaded;
	} catch (error) {
		const others = await findChapterElsewhere(bible, chapter.value!);
		if (opening !== key.value) return;
		othersHere.value = others;
		goAlong(`${chapter.value}.1`);
		failure.value = error instanceof ApiError && error.isNoAnswer ? "signal" : "other";
		// The session can have ended.
		canSend();
		return;
	}
	if (opening !== key.value) return;
	await arrive();
	// The button that was tapped can go with the page before it, so the words get the focus.
	if (hadFocus && document.activeElement === document.body) getWordsBox()?.focus({ preventScroll: true });
	// Nobody asked for the page that a wrong address shows.
	if (!message) Object.assign(myBible, takeFirst(myBible, bible));
	keepHelps(chapter.value!).catch(() => {});
}
watch(key, load, { immediate: true });

/* The words of the second Bible. The first one never waits for them. */
const secondHtml = ref("");
const secondPage = computed(() => (secondHtml.value ? dress(secondHtml.value) : null));
const secondFailure = ref<"" | "signal" | "other" | "missing">("");
const secondKey = computed(() => second.value && `${second.value.name}/${chapter.value}/${second.value.version}`);

async function loadSecond(): Promise<void> {
	const opening = secondKey.value;
	secondFailure.value = secondHtml.value = "";
	if (!opening) return;
	if (!hasStart(second.value!, readPassage(chapter.value)!)) return void (secondFailure.value = "missing");
	try {
		const loaded = await loadChapter(second.value!, chapter.value!);
		if (opening === secondKey.value) await putBeside(loaded);
	} catch (error) {
		if (opening === secondKey.value) secondFailure.value = error instanceof ApiError && error.isNoAnswer ? "signal" : "other";
	}
}
watch(secondKey, loadSecond, { immediate: true });

/** The rows grow with the second Bible, and the verse at the top stays where it is. */
async function putBeside(loaded: string): Promise<void> {
	const top = getTopVerse();
	const before = top?.getBoundingClientRect().top;
	secondHtml.value = loaded;
	await nextTick();
	paint();
	if (top && window.scrollY) moveTo(window.scrollY + top.getBoundingClientRect().top - before!);
}

/* A second Bible comes, goes or changes, or the notes come or go beside the text. */
watch(
	() => second.value?.name ?? hasStudy.value,
	async () => {
		if (!address.value) return;
		if (tapped.value.bible.name !== tappedWork.value) note.value = 0;
		if (!html.value) return;
		// Whoever works with the keys goes on at the same verse.
		const from = document.activeElement?.closest<HTMLElement>("[data-v]")?.dataset.v;
		await arrive();
		if (from) getVerseNodes().find((node) => node.dataset.v === from)?.querySelector<HTMLElement>(".number")?.focus({ preventScroll: true });
		if (picked.value) await keepInSight();
	},
);

async function findChapterElsewhere(bible: Bible, chapter: string): Promise<Bible[]> {
	const others = listBibles().filter((one) => one.name !== bible.name);
	const isHere = await Promise.all(others.map((one) => hasChapter(one, chapter)));
	return others.filter((_one, place) => isHere[place]);
}

watch(
	[title, address],
	() => {
		if (!address.value) return;
		const { bible, passage } = address.value;
		document.title = `${getReference(bible, readPassage(passage)!)}, ${bible.short_title}`;
	},
	{ immediate: true },
);

const getBarHeight = () => (bar.value?.offsetHeight ?? 0) + (twoBibles.value?.names?.offsetHeight ?? 0);
/* The names of two Bibles stand under the bar, which grows with a line in it and with larger text. */
const barHeight = ref(0);
const observer = new ResizeObserver(() => (barHeight.value = bar.value?.offsetHeight ?? 0));
watch(bar, () => {
	observer.disconnect();
	if (bar.value) observer.observe(bar.value);
});
onUnmounted(() => observer.disconnect());

/** Mark the passage of the address and move to it, or to the verse where the person stopped. */
async function arrive(): Promise<void> {
	const { bible, passage } = address.value!;
	const stop = getStop();
	const isBack = stop?.work === bible.name && readPassage(stop.passage) && getChapter(stop.passage) === chapter.value;
	const verse = readPassage(isBack ? stop.passage : passage)!.verse ?? 1;
	const asked = readPassage(passage)!;
	goAlong(asked.verse && asked.lastChapter === asked.chapter ? passage : `${chapter.value}.${verse}`);

	await nextTick();
	paint();
	const node = getVerseNodes().find((one) => getSpan(one.dataset.v!)[1] >= verse);
	if (verse === 1 || !node) return moveTo(0);
	// A passage stands a little lower, so that a person sees what comes before it.
	const room = address.value!.isAsked && !isBack ? window.innerHeight * 0.25 : 8;
	moveTo(node.getBoundingClientRect().top + window.scrollY - getBarHeight() - room);
}

/* Done stands where the passage of the plan ends: often long before its chapter does. */
const end = ref<HTMLElement>();
const endPlace = document.createElement("div");
endPlace.className = "indent-0";
const lastVerse = computed(() => {
	const passage = readPassage([finished.value?.passage, findReading(chapter.value!)?.passage].find((one) => one && findChapter([one], chapter.value!)));
	return passage?.lastVerse && `${passage.book}.${passage.lastChapter}` === chapter.value ? passage.lastVerse : 0;
});
watch(
	[page, lastVerse, second],
	async () => {
		await nextTick();
		const nodes = getVerseNodes();
		const at = nodes.filter((one) => getSpan(one.dataset.v!)[0] <= lastVerse.value).length - 1;
		const block = Array.from(getWordsBox()?.children ?? []).find((one) => at >= 0 && one.contains(nodes[at]));
		// The paragraph can go on for a long time after the passage.
		if (block) (block.contains(nodes[at + 1]) ? nodes[at] : block).after(endPlace);
		else end.value?.append(endPlace);
	},
	{ immediate: true },
);

/* Your place: the verse at the top of the screen, once the page stands still. */
let timer = 0;
const getTopVerse = () => getVerseNodes().find((node) => node.getBoundingClientRect().bottom > getBarHeight() + 8);
function keepPlace(): void {
	if (!html.value || !address.value) return;
	const top = getTopVerse();
	const verse = top ? getSpan(top.dataset.v!)[0] : 1;
	keepStop(address.value.bible.name, `${chapter.value}.${verse}`);
	if (!isInSight(studied.value)) goAlong(`${chapter.value}.${verse}`);
}
const onScroll = () => {
	clearTimeout(timer);
	timer = window.setTimeout(keepPlace, 300);
};
window.addEventListener("scroll", onScroll, { passive: true });
window.addEventListener("pagehide", keepPlace);
onUnmounted(() => {
	window.removeEventListener("scroll", onScroll);
	window.removeEventListener("pagehide", keepPlace);
});
watch(html, () => html.value && onScroll());

/* The verses beside which their notes stand: those of the address or those that somebody tapped, and once they are out of
 * sight the one at the top. An article that somebody reads there stays. */
const studied = ref("");
const studyBeside = ref<InstanceType<typeof StudyBeside>>();
/** Grows when somebody asks for the notes, so that no old article covers them. */
const studyVisit = ref(0);
function goAlong(passage: string): void {
	if (!studyBeside.value?.hasArticle()) studied.value = passage;
}
function isInSight(passage: string): boolean {
	if (!passage || getChapter(passage) !== chapter.value) return false;
	return getVerseNodes().some((node) => {
		const { top, bottom } = node.getBoundingClientRect();
		return isIn(node.dataset.v!, readPassage(passage)) && bottom > getBarHeight() + 8 && top < window.innerHeight;
	});
}

/* Tap a verse, and another one to extend: one unbroken range in one chapter. */
const picked = ref("");
let anchor: [number, number] | null = null;
function drop(): void {
	picked.value = "";
	anchor = null;
}
const note = ref(0);
/* Of two Bibles, the one that was tapped last. The foot speaks of its words. */
const tappedWork = ref("");
const tapped = computed(() =>
	second.value?.name === tappedWork.value ? { bible: second.value, html: secondHtml.value, page: secondPage.value } : { bible: address.value!.bible, html: html.value, page: page.value },
);
const verseFoot = ref<InstanceType<typeof VerseFoot>>();
const noteFoot = ref<InstanceType<typeof Foot>>();

function onTap(event: MouseEvent): void {
	// The offer of another place would cover the buttons at the foot.
	toast.dismiss("place");
	const target = event.target as HTMLElement;
	const mark = target.closest<HTMLElement>(".foot-mark");
	if (mark) {
		drop();
		tappedWork.value = mark.closest<HTMLElement>("[data-work]")!.dataset.work!;
		note.value = Number(mark.dataset.note);
		return;
	}
	// Whoever selects words with a finger or a mouse does not tap a verse.
	const tappedVerse = target.closest<HTMLElement>("[data-v]");
	if (!tappedVerse || !window.getSelection()?.isCollapsed) return;
	note.value = 0;
	tappedWork.value = tappedVerse.closest<HTMLElement>("[data-work]")!.dataset.work!;
	const span = getSpan(tappedVerse.dataset.v!);
	if (anchor?.[0] === span[0]) return drop();
	anchor ??= span;
	const { book, chapter: number } = readPassage(chapter.value)!;
	const [verse, lastVerse] = [Math.min(span[0], anchor[0]), Math.max(span[1], anchor[1])];
	picked.value = writePassage({ book, chapter: number, verse, lastChapter: number, lastVerse });
	goAlong(picked.value);
}

function isIn(label: string, passage: Passage | null): boolean {
	if (!passage?.verse) return false;
	const [first, last] = getSpan(label);
	const end = passage.lastChapter === passage.chapter ? passage.lastVerse! : Infinity;
	return last >= passage.verse && first <= end;
}

function paint(): void {
	const asked = readPassage(address.value?.passage);
	const chosen = readPassage(picked.value);
	const own = marks.value.flatMap((mark) => (getChapter(mark.passage) === chapter.value ? [{ ...mark, at: readPassage(mark.passage) }] : []));
	for (const node of getVerseNodes()) {
		const label = node.dataset.v!;
		const here = own.filter((mark) => isIn(label, mark.at));
		const found = COLORS.filter((color) => here.some((mark) => hasColor(mark, color)));
		for (const color of COLORS) node.classList.toggle(`is-${color}`, found.includes(color));
		node.style.backgroundImage = found.length > 1 ? getStripes(found) : "";
		node.classList.toggle("has-note", here.some((mark) => mark.note));
		node.classList.toggle("is-passage", !found.length && Boolean(address.value?.isAsked) && isIn(label, asked));
		node.classList.toggle("is-picked", isIn(label, chosen));
	}
}

/* What was tapped stands above the sheet: the page gets room for it, and moves only as far as it must. */
const room = ref(0);
watch([picked, note, tappedWork, marks], keepInSight);
async function keepInSight(): Promise<void> {
	await nextTick();
	paint();
	const foot = picked.value ? verseFoot.value?.getBox() : noteFoot.value?.box;
	// On a wide page the foot floats above the edge.
	const height = foot ? foot.offsetHeight + parseFloat(getComputedStyle(foot).bottom) : 0;
	room.value = foot ? height + 32 : 0;
	if (!foot) return;
	await nextTick();
	const selector = picked.value ? ".is-picked" : getNoteSelector();
	const boxes = Array.from(getWordsBox()?.querySelectorAll(selector) ?? [], (node) => node.getBoundingClientRect());
	const [top, bottom] = [Math.min(...boxes.map((box) => box.top)), Math.max(...boxes.map((box) => box.bottom))];
	const [first, last] = [getBarHeight() + 12, window.innerHeight - height - 16];
	if (top < first || bottom - top > last - first) moveTo(window.scrollY + top - first);
	else if (bottom > last) moveTo(window.scrollY + bottom - last);
}

/* The words stay while a sheet slides away. */
const shownNote = shallowRef<{ bible?: Bible; letter: string; words: string }>({ letter: "", words: "" });
const getNoteSelector = () => `[data-work="${tappedWork.value}"] [data-note="${note.value}"]`;
watch([note, tappedWork], () => {
	const { bible, page } = tapped.value;
	if (note.value && page) shownNote.value = { bible, letter: document.querySelector(getNoteSelector())!.textContent!, words: page.notes[note.value - 1] };
});

function sharePicked(): void {
	const { bible, html } = tapped.value;
	const passage = readPassage(picked.value);
	const chosen = Array.from(getVerses(html)).filter(([label]) => isIn(label, passage));
	const words = getQuote(chosen.map(([, words]) => words).join(" "));
	openSheet("share", { bible, passage: picked.value, words });
}

/** What helps with the tapped verses: in a sheet, or beside the text where there is room and no second Bible. */
async function study(): Promise<void> {
	const { bible } = tapped.value;
	if (!isWide.value || second.value) return openSheet("study", { bible, passage: picked.value });
	const isByKeys = document.activeElement?.matches(":focus-visible");
	studied.value = picked.value;
	studyVisit.value++;
	await router.push({ path: `/${bible.name}/${picked.value}`, query: { with: "study" } });
	drop();
	if (isByKeys) setTimeout(() => studyBeside.value?.focus());
}

/** The tapped verses in the other Bibles: in a sheet, or beside this one where there is room. */
function compare(): void {
	if (!isWide.value) return openSheet("compare", { bible: address.value!.bible, passage: picked.value });
	const { bible } = address.value!;
	const other = second.value ?? listBibles().find((one) => one.name !== bible.name)!;
	router.push({ path: `/${bible.name}/${picked.value}`, query: { with: other.name } });
	drop();
}
</script>
