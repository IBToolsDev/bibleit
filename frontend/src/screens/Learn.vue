<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<TopBar :title="__('Learn')" back="/today" />
	<div class="mx-auto w-full max-w-[40rem] px-6 pb-28 pt-6 lg:pb-14 lg:pt-10">
		<KeptHere v-if="verses.length" class="mb-6" />

		<section v-if="verse" :aria-label="__('Learn {0}', [getVerseName(verse)])">
			<h2 class="quote break-words text-[2rem] leading-tight text-ink-gray-9"><bdi>{{ getVerseName(verse) }}</bdi></h2>
			<template v-if="bible && !isMissing">
				<p><Credit :bible="bible" /></p>
				<TabButtons v-model="step" class="segments mt-2 w-full" size="md" fluid :options="steps" :aria-label="__('Steps')" />
				<div ref="box" tabindex="-1" class="mt-6 min-h-44 outline-none">
					<div v-if="isFailed" role="status">
						<p class="text-p-lg text-ink-gray-8">{{ __("This needs a signal.") }}</p>
						<Button size="lg" class="big mt-3" :label="__('Try again')" @click="load()" />
					</div>
					<p v-else-if="!words" class="is-late flex items-center gap-2.5 text-p-lg text-ink-gray-7" role="status"><LoadingIndicator class="size-4" />{{ __("Waiting for the signal") }}</p>
					<button v-else-if="step === 'memory' && !isShown" type="button" class="flex min-h-44 w-full items-center justify-center rounded-6 bg-surface-gray-2 text-lg text-ink-gray-8 hover:bg-surface-gray-3" @click="look()">{{ __("Say it, then tap to look") }}</button>
					<p v-else class="quote break-words leading-[1.65] text-ink-gray-9" :class="step === 'letters' ? 'tracking-wide' : ''" style="font-size: max(22px, var(--size))" :lang="bible.language" :dir="bible.direction">{{ step === "letters" ? getFirstLetters(words) : words }}</p>
				</div>
				<div v-if="step === 'memory'" class="mt-6 grid grid-cols-2 gap-2.5">
					<Button size="lg" variant="outline" class="big" :label="__('Not yet')" @click="say(false)" />
					<Button size="lg" variant="solid" class="big" :label="__('I knew it')" @click="say(true)" />
				</div>
				<Button v-else size="lg" variant="solid" class="big mt-6 w-full" :label="__('Next')" @click="goOn()" />
			</template>
			<template v-else>
				<p v-if="bible"><Credit :bible="bible" /> {{ __("Not in this translation") }}</p>
				<p class="mt-4 text-p-xl text-ink-gray-9">{{ __("Choose another Bible for this verse") }}</p>
				<div class="mt-3"><Row v-for="one in others" :key="one.name" :label="one.title" @click="router.replace(getLearnRoute(moveVerse(verse.key, one.name)))" /></div>
			</template>
		</section>
		<p v-else-if="next" class="text-balance text-xl-semibold leading-relaxed text-ink-gray-9" role="status">{{ __("Nothing to say today.") }} {{ __("The next one comes {0}.", [getDayText(next.comes)]) }}</p>

		<!-- A closed sheet gives the focus back to its button, and the page would go there. A new list has no such button. -->
		<section :key="openings" :class="verses.length ? 'mt-12 border-t border-outline-gray-1 pt-6' : ''">
			<template v-if="verses.length">
				<h2 class="text-xl-semibold text-ink-gray-9">{{ __("Memory verses") }}</h2>
				<Button size="lg" variant="subtle" class="big mt-3 px-5" icon-left="lucide-plus" :label="__('Learn a verse')" @click="openSheet('learnverse')" />
				<ul class="mt-3">
					<li v-for="one in verses" :key="one.key">
						<Row :label="getVerseName(one)" :aside="getBible(one)?.short_title ?? one.bible.toUpperCase()" :value="one.comes === today ? __('Today') : __('Comes {0}', [getDayText(one.comes)])" @click="openSheet('verse', { name: one.key })" />
					</li>
				</ul>
			</template>
			<AddVerse v-else :label="__('Learn a verse')" @pick="(passage) => router.push(getLearnRoute(learn(getOwnBible()!.name, passage)))" />
		</section>
	</div>
</template>

<script setup lang="ts">
import { Button, LoadingIndicator, TabButtons, toast } from "frappe-ui";
import { computed, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

import { getChapter, hasPassage } from "@/data/bible";
import { boot, getOwnBible } from "@/data/boot";
import { getFirstLetters } from "@/data/letters";
import { getKeptWords, loadChapter } from "@/data/library";
import { dueVerses, getBible, getVerse, getVerseName, learn, moveVerse, sayVerse, today, verses } from "@/data/memory";
import { readPassage } from "@/data/passages";
import { __ } from "@/data/translate";
import { getDayText, getLearnRoute, openings } from "@/learn";
import AddVerse from "@/parts/AddVerse.vue";
import Credit from "@/parts/Credit.vue";
import KeptHere from "@/parts/KeptHere.vue";
import Row from "@/parts/Row.vue";
import TopBar from "@/parts/TopBar.vue";
import { moveTo, openSheet } from "@/ui";

const route = useRoute();
const router = useRouter();

/** The verse that the person opened, else the next one of today. It stays, also when another phone sends other verses. */
const key = ref("");
const asked = computed(() => String(route.query.verse ?? ""));
const verse = computed(() => getVerse(key.value));
watch(
	[asked, () => !verse.value && dueVerses.value[0]?.key],
	() => {
		key.value = (getVerse(asked.value) ?? dueVerses.value[0])?.key ?? "";
		moveTo(0);
	},
	{ immediate: true },
);
const bible = computed(() => verse.value && getBible(verse.value));
const others = computed(() => boot.bibles.filter((one) => one.name !== bible.value?.name && hasPassage(one, readPassage(verse.value!.passage)!)));
const next = computed(() => verses.value[0]);

const steps = computed(() => [
	{ label: __("Read it"), value: "read" },
	{ label: __("First letters"), value: "letters" },
	{ label: __("From memory"), value: "memory" },
]);
const step = ref("read");
const isShown = ref(false);
const words = ref("");
const isFailed = ref(false);
/** The Bible does not have this verse. */
const isMissing = ref(false);
const box = ref<HTMLElement>();

/** Whoever taps twice does not answer for the next verse, or for the next step. */
let shownAt = 0;
const isTooSoon = () => performance.now() - shownAt < 500;

/** A verse that comes back begins at the last step. */
watch(
	() => verse.value && bible.value && `${verse.value.key} ${bible.value.version}`,
	() => {
		step.value = verse.value?.step ? "memory" : "read";
		isShown.value = false;
		shownAt = performance.now();
		load();
	},
	{ immediate: true },
);
watch(step, () => {
	isShown.value = false;
	shownAt = performance.now();
	moveTo(0);
});

async function load(): Promise<void> {
	words.value = "";
	isFailed.value = isMissing.value = false;
	if (!verse.value || !bible.value) return;
	const { passage } = verse.value;
	const loading = key.value;
	const loaded = await loadChapter(bible.value, getChapter(passage))
		.then(() => getKeptWords(bible.value!, passage))
		.catch(() => undefined);
	if (loading !== key.value) return;
	words.value = loaded ?? "";
	isFailed.value = loaded === undefined;
	isMissing.value = loaded === "";
}

/* The button that was tapped goes, so the words get the focus. */
function goOn(): void {
	if (isTooSoon()) return;
	step.value = step.value === "read" ? "letters" : "memory";
	box.value?.focus({ preventScroll: true });
}
function look(): void {
	isShown.value = true;
	moveTo(0);
	box.value?.focus({ preventScroll: true });
}

function say(isKnown: boolean): void {
	if (isTooSoon()) return;
	const said = key.value;
	const takeBack = sayVerse(said, isKnown);
	const { comes } = getVerse(said)!;
	const undo = () => {
		takeBack!();
		key.value = said;
	};
	toast.success(__("{0} comes back {1}", [getVerseName(verse.value!), getDayText(comes)]), takeBack && { action: { label: __("Undo"), onClick: undo } });

	if (!asked.value) key.value = "";
	// Back does not lead through every verse that was said.
	else if (window.history.state?.back === "/learn") router.back();
	else router.replace("/learn");
}

document.title = `${__("Learn")}, Bibleit`;
</script>
