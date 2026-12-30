<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<TopBar :title="__('Learn')" back="/today" />
	<div class="mx-auto w-full max-w-[40rem] px-6 pb-28 pt-6 lg:pb-14 lg:pt-10">
		<KeptHere v-if="verses.length" class="mb-6" />

		<section v-if="verse" :aria-label="__('Learn {0}', [getVerseName(verse)])">
			<h2 class="quote break-words text-[2rem] leading-tight text-ink-gray-9"><bdi>{{ getVerseName(verse) }}</bdi></h2>
			<template v-if="bible">
				<p><Credit :bible="bible" /></p>
				<TabButtons v-model="step" class="segments mt-2 w-full" size="md" fluid :options="steps" :aria-label="__('Steps')" />
				<div ref="box" tabindex="-1" class="mt-6 min-h-44 outline-none">
					<div v-if="isFailed" role="status">
						<p class="text-p-lg text-ink-gray-8">{{ __("This needs a signal.") }}</p>
						<Button size="lg" class="big mt-3" :label="__('Try again')" @click="load()" />
					</div>
					<button v-else-if="step === 'memory' && !isShown" type="button" class="flex min-h-44 w-full items-center justify-center rounded-6 bg-surface-gray-2 text-lg text-ink-gray-8 hover:bg-surface-gray-3" @click="look()">{{ __("Tap to look") }}</button>
					<p v-else class="quote break-words leading-[1.65] text-ink-gray-9" :class="step === 'letters' ? 'tracking-wide' : ''" style="font-size: max(22px, var(--size))" :lang="bible.language" :dir="bible.direction">{{ step === "letters" ? getFirstLetters(words) : words }}</p>
				</div>
				<div v-if="step === 'memory'" class="mt-6 grid grid-cols-2 gap-2.5">
					<Button size="lg" variant="outline" class="big" :label="__('Not yet')" @click="say(false)" />
					<Button size="lg" variant="solid" class="big" :label="__('I knew it')" @click="say(true)" />
				</div>
				<Button v-else size="lg" variant="solid" class="big mt-6 w-full" :label="__('Next')" @click="goOn()" />
			</template>
			<template v-else>
				<p class="mt-4 text-p-xl text-ink-gray-9">{{ __("Choose another Bible for this verse") }}</p>
				<div class="mt-3"><Row v-for="one in others" :key="one.name" :label="one.title" @click="router.replace(getLearnRoute(moveVerse(verse.key, one.name)))" /></div>
			</template>
		</section>
		<p v-else-if="next" class="text-balance text-xl-semibold leading-relaxed text-ink-gray-9" role="status">{{ __("Nothing to say today.") }} {{ __("The next one comes {0}.", [getDayText(next.comes)]) }}</p>

		<section :class="verses.length ? 'mt-12 border-t border-outline-gray-1 pt-6' : ''">
			<template v-if="verses.length">
				<h2 class="text-xl-semibold text-ink-gray-9">{{ __("Memory verses") }}</h2>
				<ul class="mt-2">
					<li v-for="one in verses" :key="one.key">
						<Row :label="getVerseName(one)" :aside="getBible(one)?.short_title ?? one.bible.toUpperCase()" :value="one.comes === today ? __('Today') : __('Comes {0}', [getDayText(one.comes)])" @click="openSheet('verse', { name: one.key })" />
					</li>
				</ul>
				<Button size="lg" variant="subtle" class="big mt-4 px-5" :label="__('Learn a verse')" @click="openSheet('learnverse')" />
			</template>
			<AddVerse v-else :label="__('Learn a verse')" @pick="(passage) => router.push(getLearnRoute(learn(getOwnBible()!.name, passage)))" />
		</section>
	</div>
</template>

<script setup lang="ts">
import { Button, TabButtons, toast } from "frappe-ui";
import { computed, onMounted, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

import { getChapter, hasPassage } from "@/data/bible";
import { boot, getOwnBible } from "@/data/boot";
import { getFirstLetters } from "@/data/letters";
import { getKeptWords, loadChapter } from "@/data/library";
import { dueVerses, getBible, getVerse, getVerseName, learn, moveVerse, sayVerse, today, verses } from "@/data/memory";
import { readPassage } from "@/data/passages";
import { __ } from "@/data/translate";
import { getDayText, getLearnRoute } from "@/learn";
import AddVerse from "@/parts/AddVerse.vue";
import Credit from "@/parts/Credit.vue";
import KeptHere from "@/parts/KeptHere.vue";
import Row from "@/parts/Row.vue";
import TopBar from "@/parts/TopBar.vue";
import { moveTo, openSheet } from "@/ui";

const route = useRoute();
const router = useRouter();

/** The verse that the person opened, else the next one of today. */
const verse = computed(() => getVerse(String(route.query.verse ?? "")) ?? dueVerses.value[0]);
const bible = computed(() => verse.value && getBible(verse.value));
const others = computed(() => boot.bibles.filter((one) => hasPassage(one, readPassage(verse.value!.passage)!)));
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
const box = ref<HTMLElement>();

/** A verse that comes back begins at the last step. */
watch(
	() => verse.value && bible.value && `${verse.value.key} ${bible.value.version}`,
	() => {
		step.value = verse.value?.step ? "memory" : "read";
		isShown.value = false;
		load();
	},
	{ immediate: true },
);
watch(step, () => (isShown.value = false));

async function load(): Promise<void> {
	words.value = "";
	isFailed.value = false;
	if (!verse.value || !bible.value) return;
	const { key, passage } = verse.value;
	const loaded = await loadChapter(bible.value, getChapter(passage))
		.then(() => getKeptWords(bible.value!, passage))
		.catch(() => undefined);
	if (key !== verse.value?.key) return;
	words.value = loaded ?? "";
	isFailed.value = !loaded;
}

/* The button that was tapped goes, so the words get the focus. */
function goOn(): void {
	step.value = step.value === "read" ? "letters" : "memory";
	box.value?.focus({ preventScroll: true });
}
function look(): void {
	isShown.value = true;
	box.value?.focus({ preventScroll: true });
}

function say(isKnown: boolean): void {
	const { key } = verse.value!;
	const name = getVerseName(verse.value!);
	sayVerse(key, isKnown);
	toast.success(__("{0} comes back {1}", [name, getDayText(getVerse(key)!.comes)]));
	router.replace("/learn");
	moveTo(0);
}

document.title = `${__("Learn")}, Bibleit`;
onMounted(() => moveTo(0));
</script>
