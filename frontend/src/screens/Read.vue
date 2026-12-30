<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<WhichBible v-if="question" :is-gone="question === 'gone'" />
	<div v-else-if="!address" class="mx-auto max-w-[40rem] px-6 py-16 text-center">
		<Drawing name="bible" />
		<h1 class="mt-6 text-xl-semibold text-ink-gray-9">{{ __("This site has no Bible yet") }}</h1>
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
					<button type="button" class="flex min-h-11 items-center gap-1 rounded-5 px-2 text-xl-semibold text-ink-gray-9 hover:bg-surface-gray-2" :aria-label="__('{0}. Go to', [title])" @click="openSheet('goto', { bible: address.bible })">
						<bdi class="line-clamp-2 break-words text-start">{{ title }}</bdi>
						<span class="lucide-chevron-down size-4 shrink-0 text-ink-gray-6" aria-hidden="true" />
					</button>
					<button v-if="boot.bibles.length > 1" type="button" class="flex min-h-11 min-w-11 items-center gap-1 rounded-5 px-2 text-lg text-ink-gray-7 hover:bg-surface-gray-2" :aria-label="__('{0}. Bibles', [address.bible.title])" @click="openSheet('bibles', { bible: address.bible, passage: asked })">
						<bdi>{{ address.bible.short_title }}</bdi>
						<span class="lucide-chevron-down size-4 shrink-0 text-ink-gray-6" aria-hidden="true" />
					</button>
					<button v-else type="button" class="flex min-h-11 min-w-11 items-center rounded-5 px-2 text-lg text-ink-gray-7 hover:bg-surface-gray-2" :aria-label="__('{0}: credit and license', [address.bible.title])" @click="openSheet('credit', { bible: address.bible })">
						<bdi>{{ address.bible.short_title }}</bdi>
					</button>
				</div>
				<button type="button" class="flex size-11 shrink-0 items-center justify-center rounded-full text-ink-gray-7 hover:bg-surface-gray-2" :aria-label="__('Text settings')" @click="openSheet('text')">
					<span class="lucide-a-large-small size-6" aria-hidden="true" />
				</button>
				<YouButton v-if="isMobile" />
			</div>
			<p v-if="address.message" class="flex min-h-11 flex-wrap items-center justify-center gap-x-2.5 border-t border-outline-gray-1 px-4 text-base text-ink-gray-8" role="status">
				<span class="py-1">{{ address.message }}</span>
				<RouterLink v-if="address.link" class="link text-base-medium" :to="address.link.to">{{ address.link.label }}</RouterLink>
			</p>
			<p v-else-if="mine || isLeftOut" class="flex min-h-11 flex-wrap items-center justify-center gap-x-2.5 border-t border-outline-gray-1 px-4 text-base text-ink-gray-8" role="status">
				<span class="py-1">{{ isLeftOut ? __("The {0} has no such passage.", [address.bible.short_title]) : __("This link shows the {0}.", [address.bible.short_title]) }}</span>
				<button v-if="mine" type="button" class="link text-base-medium" @click="router.push(getWay(mine, asked))">{{ __("Open it in your {0}.", [mine.short_title]) }}</button>
			</p>
			<button v-else-if="nextReading" type="button" class="flex min-h-11 w-full items-center justify-center gap-1.5 border-t border-outline-gray-1 px-4 text-base text-ink-gray-7 hover:text-ink-gray-9" @click="openReading()">
				<bdi>{{ __("Next: {0}", [getName(address.bible, nextReading.open[0])]) }}</bdi><span class="lucide-arrow-right size-4 rtl:-scale-x-100" aria-hidden="true" />
			</button>
		</header>

		<div class="mx-auto w-full max-w-[40rem] px-6 pb-28 pt-6 lg:pb-14 lg:pt-10" :style="{ paddingBottom: room ? `${room}px` : '' }">
			<h1 class="quote mb-5 text-balance text-[2rem] leading-tight text-ink-gray-9" v-bind="language"><bdi>{{ title }}</bdi></h1>

			<!-- eslint-disable-next-line vue/no-v-html -->
			<article v-if="page" ref="words" class="scripture" :class="{ lines: text.lines, red: text.red }" v-bind="language" :aria-label="title" @click="onTap" v-html="page.words" />
			<div v-else-if="failure" role="status">
				<Drawing name="cloud" class="mb-4 [&_svg]:!ms-0" />
				<p class="text-xl-semibold text-ink-gray-9">{{ failure === "signal" ? __("This chapter needs a signal") : __("This chapter did not load") }}</p>
				<Button size="lg" variant="outline" class="big mt-4 px-5" :label="__('Try again')" @click="load()" />
				<template v-if="booksHere.length || othersHere.length">
					<h2 class="mt-8 text-base-medium text-ink-gray-6">{{ isPhone ? __("On this phone") : __("On this device") }}</h2>
					<Row v-for="bible in othersHere" :key="bible.name" icon="lucide-book-open" :label="getChapterTitle(bible, chapter!)" :aside="bible.title" @click="router.push(`/${bible.name}/${asked}`)" />
					<Row v-for="book in booksHere" :key="book.code" icon="lucide-book-open" :label="book.name" @click="router.push(`/${address.bible.name}/${book.code}`)" />
				</template>
			</div>
			<p v-else class="is-late flex items-center gap-2.5 text-p-lg text-ink-gray-7" role="status"><LoadingIndicator class="size-4" />{{ __("Waiting for the signal") }}</p>

			<div class="mt-8">
				<div ref="end" />
				<Teleport v-if="page" :to="endPlace"><ReadingEnd :bible="address.bible" :chapter="chapter!" /></Teleport>
				<nav class="flex flex-wrap items-stretch gap-2.5 print:hidden" :aria-label="__('Chapters')">
					<RouterLink v-if="before" :to="`/${address.bible.name}/${before}`" class="flex min-h-14 min-w-14 items-center justify-center rounded-6 bg-surface-gray-2 text-ink-gray-7 hover:bg-surface-gray-3" :aria-label="getChapterTitle(address.bible, before)">
						<span class="lucide-arrow-left size-5 rtl:-scale-x-100" aria-hidden="true" />
					</RouterLink>
					<RouterLink v-if="after" :to="`/${address.bible.name}/${after}`" class="flex min-h-14 flex-1 items-center justify-between gap-3 rounded-6 bg-surface-gray-2 px-5 text-xl-medium text-ink-gray-9 hover:bg-surface-gray-3">
						<bdi>{{ getChapterTitle(address.bible, after) }}</bdi><span class="lucide-arrow-right size-5 text-ink-gray-6 rtl:-scale-x-100" aria-hidden="true" />
					</RouterLink>
				</nav>
				<p class="mt-5"><Credit :bible="address.bible" long /></p>
			</div>
		</div>

		<VerseFoot ref="verseFoot" :bible="address.bible" :passage="picked" @close="drop()" @share="sharePicked()" />
		<Foot ref="noteFoot" :open="note > 0" :title="__('Footnote {0}', [noteLetter])" @close="note = 0">
			<!-- eslint-disable-next-line vue/no-v-html -->
			<p class="quote pb-3 pt-1 text-[18px] leading-relaxed text-ink-gray-9" v-bind="language" v-html="shownNote" />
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
import { boot, findBible, getOwnBible } from "@/data/boot";
import { COLORS, hasColor } from "@/data/colors";
import { dress, getSpan } from "@/data/dress";
import { hasBook, hasChapter, keepRelated, loadChapter } from "@/data/library";
import { getQuestion, takeFirst } from "@/data/mybible";
import { marks } from "@/data/notes";
import { type Passage, readPassage, writePassage } from "@/data/passages";
import { choose, findReading, finished, open } from "@/data/plans";
import { findChapter, getName } from "@/data/readings";
import { getStop, keepStop, myBible, place, text } from "@/data/settings";
import { __ } from "@/data/translate";
import { getQuote, getVerses } from "@/data/words";
import Credit from "@/parts/Credit.vue";
import Drawing from "@/parts/Drawing.vue";
import Foot from "@/parts/Foot.vue";
import ReadingEnd from "@/parts/ReadingEnd.vue";
import Row from "@/parts/Row.vue";
import VerseFoot from "@/parts/VerseFoot.vue";
import WhichBible from "@/parts/WhichBible.vue";
import YouButton from "@/parts/YouButton.vue";
import { getVerseNodes, getWay } from "@/read";
import { getStripes, isBarHidden, isMobile, isPhone, moveTo, openSheet } from "@/ui";

const route = useRoute();
const router = useRouter();
const bar = ref<HTMLElement>();
const words = ref<HTMLElement>();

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
	address.value = own && !question.value ? readAddress(path, boot.bibles, own, stopped) : undefined;
	if (address.value?.redirect) router.replace(address.value.redirect);
	if (address.value?.showsBooks) openSheet("goto", { bible: address.value.bible });
}
readRoute();
watch(() => boot.bibles, readRoute);
watch(
	() => myBible.work,
	() => question.value && readRoute(),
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
/** The Bible of the person, while the page shows another one. */
const mine = computed(() => {
	const own = findBible(myBible.work);
	return own?.name === address.value?.bible.name ? undefined : own;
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
	router.push(`/${address.value!.bible.name}/${open[0]}`);
}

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
		failure.value = error instanceof ApiError && error.isNoAnswer ? "signal" : "other";
		return;
	}
	if (opening === key.value) await arrive();
	// Nobody asked for the page that a wrong address shows.
	if (!message) Object.assign(myBible, takeFirst(myBible, bible));
	keepRelated(chapter.value!).catch(() => {});
}
watch(key, load, { immediate: true });

async function findChapterElsewhere(bible: Bible, chapter: string): Promise<Bible[]> {
	const others = boot.bibles.filter((one) => one.name !== bible.name);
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

const getBarHeight = () => bar.value?.offsetHeight ?? 0;

/** Mark the passage of the address and move to it, or to the verse where the person stopped. */
async function arrive(): Promise<void> {
	await nextTick();
	paint();
	const { bible, passage } = address.value!;
	const stop = getStop();
	const isBack = stop?.work === bible.name && readPassage(stop.passage) && getChapter(stop.passage) === chapter.value;
	const verse = readPassage(isBack ? stop.passage : passage)!.verse ?? 1;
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
	[page, lastVerse],
	async () => {
		await nextTick();
		const nodes = getVerseNodes();
		const at = nodes.filter((one) => getSpan(one.dataset.v!)[0] <= lastVerse.value).length - 1;
		const block = Array.from(words.value?.children ?? []).find((one) => at >= 0 && one.contains(nodes[at]));
		// The paragraph can go on for a long time after the passage.
		if (block) (block.contains(nodes[at + 1]) ? nodes[at] : block).after(endPlace);
		else end.value?.append(endPlace);
	},
	{ immediate: true },
);

/* Your place: the verse at the top of the screen, once the page stands still. */
let timer = 0;
function keepPlace(): void {
	if (!html.value || !address.value) return;
	const top = getVerseNodes().find((node) => node.getBoundingClientRect().bottom > getBarHeight() + 8);
	const verse = top ? getSpan(top.dataset.v!)[0] : 1;
	keepStop(address.value.bible.name, `${chapter.value}.${verse}`);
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

/* Tap a verse, and another one to extend: one unbroken range in one chapter. */
const picked = ref("");
let anchor: [number, number] | null = null;
function drop(): void {
	picked.value = "";
	anchor = null;
}
const note = ref(0);
const verseFoot = ref<InstanceType<typeof VerseFoot>>();
const noteFoot = ref<InstanceType<typeof Foot>>();

function onTap(event: MouseEvent): void {
	// The offer of another place would cover the buttons at the foot.
	toast.dismiss("place");
	const target = event.target as HTMLElement;
	const mark = target.closest<HTMLElement>(".foot-mark");
	if (mark) {
		drop();
		note.value = Number(mark.dataset.note);
		return;
	}
	// Whoever selects words with a finger or a mouse does not tap a verse.
	const label = target.closest<HTMLElement>("[data-v]")?.dataset.v;
	if (!label || !window.getSelection()?.isCollapsed) return;
	note.value = 0;
	const span = getSpan(label);
	if (anchor?.[0] === span[0]) return drop();
	anchor ??= span;
	const { book, chapter: number } = readPassage(chapter.value)!;
	const [verse, lastVerse] = [Math.min(span[0], anchor[0]), Math.max(span[1], anchor[1])];
	picked.value = writePassage({ book, chapter: number, verse, lastChapter: number, lastVerse });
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
watch([picked, note, marks], async () => {
	await nextTick();
	paint();
	const foot = picked.value ? verseFoot.value?.getBox() : noteFoot.value?.box;
	room.value = foot ? foot.offsetHeight + 32 : 0;
	if (!foot) return;
	await nextTick();
	const selector = picked.value ? ".is-picked" : `[data-note="${note.value}"]`;
	const boxes = Array.from(words.value!.querySelectorAll(selector), (node) => node.getBoundingClientRect());
	const [top, bottom] = [Math.min(...boxes.map((box) => box.top)), Math.max(...boxes.map((box) => box.bottom))];
	const [first, last] = [getBarHeight() + 12, window.innerHeight - foot.offsetHeight - 16];
	if (top < first || bottom - top > last - first) moveTo(window.scrollY + top - first);
	else if (bottom > last) moveTo(window.scrollY + bottom - last);
});

/* The words stay while a sheet slides away. */
const shownNote = ref("");
const noteLetter = ref("");
watch(note, () => {
	if (!note.value || !page.value) return;
	shownNote.value = page.value.notes[note.value - 1];
	noteLetter.value = words.value!.querySelector(`[data-note="${note.value}"]`)!.textContent!;
});

function sharePicked(): void {
	const passage = readPassage(picked.value);
	const chosen = Array.from(getVerses(html.value)).filter(([label]) => isIn(label, passage));
	const words = getQuote(chosen.map(([, words]) => words).join(" "));
	openSheet("share", { bible: address.value!.bible, passage: picked.value, words });
}
</script>
