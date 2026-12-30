<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<FormSheet name="related" :title="__('Related passages')">
		<template v-if="sheet.bible && verse">
			<p class="text-lg text-ink-gray-7"><bdi>{{ getReference(sheet.bible, readPassage(verse)!) }}, {{ sheet.bible.short_title }}</bdi></p>
			<div ref="box" tabindex="-1" class="!outline-none">
				<div v-if="isFailed" class="py-4" role="status">
					<p class="text-p-lg text-ink-gray-8">{{ __("This needs a signal.") }}</p>
					<Button size="lg" class="big mt-3" :label="__('Try again')" @click="again()" />
				</div>
				<p v-else-if="passages && !passages.length" class="py-4 text-p-lg text-ink-gray-8" role="status">{{ __("No related passages for this verse") }}</p>
				<ul v-else class="mt-1 divide-y divide-outline-gray-1" :lang="sheet.bible.language" :dir="sheet.bible.direction" @keydown.enter="$event.repeat && $event.preventDefault()">
					<li v-for="passage in passages?.slice(0, limit)" :key="passage">
						<button type="button" class="-mx-2 block min-h-14 w-[calc(100%+1rem)] rounded-5 px-2 py-3.5 text-start hover:bg-surface-gray-2" @click="go(passage)">
							<bdi class="text-lg-semibold text-ink-gray-9">{{ getReference(sheet.bible, readPassage(passage)!) }}</bdi>
							<span v-if="words[passage]" class="quote mt-1 line-clamp-4 text-[17px] leading-relaxed text-ink-gray-8">{{ words[passage] }}</span>
							<span v-else-if="passage in words" class="mt-1 block text-p-base text-ink-gray-6" :lang="boot.lang">{{ __("Not in this translation") }}</span>
						</button>
					</li>
				</ul>
			</div>
			<Button v-if="passages && passages.length > limit" size="lg" class="big mt-2 w-full" :label="__('More')" @click="more()" />
			<p v-if="passages?.length" class="mt-4 text-p-base text-ink-gray-7">{{ __(boot.cross_references?.credit ?? "") }}</p>
		</template>
	</FormSheet>
</template>

<script setup lang="ts">
import { Button } from "frappe-ui";
import { nextTick, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

import { getReference, hasStart } from "@/data/bible";
import { boot, findBible, getOwnBible } from "@/data/boot";
import { loadRelated, loadWords } from "@/data/library";
import { readPassage, writePassage } from "@/data/passages";
import { __ } from "@/data/translate";
import FormSheet from "@/parts/FormSheet.vue";
import { closeSheet, sheet } from "@/ui";

const route = useRoute();
const router = useRouter();
const PAGE = 10;
/** The first of the verses that somebody tapped. */
const verse = ref("");
const passages = ref<string[]>();
const words = ref<Record<string, string>>({});
const limit = ref(PAGE);
const isFailed = ref(false);
const box = ref<HTMLElement>();

watch(
	() => sheet.open,
	() => sheet.open === "related" && load(),
);

async function load(): Promise<void> {
	const { passage, bible } = sheet;
	const at = readPassage(passage)!;
	const asked = writePassage({ ...at, lastChapter: at.chapter, lastVerse: at.verse });
	verse.value = asked;
	passages.value = undefined;
	words.value = {};
	limit.value = PAGE;
	isFailed.value = false;
	try {
		const found = await loadRelated(asked);
		if (asked !== verse.value) return;
		passages.value = found.filter((one) => hasStart(bible!, readPassage(one)!));
		await addWords();
	} catch {
		isFailed.value = asked === verse.value;
	}
}

/* The button that was tapped goes, so the words or the first new row get the focus. An Enter that is still held down from
 * "More" does not open that row. */
function again(): void {
	load();
	box.value?.focus({ preventScroll: true });
}
async function more(): Promise<void> {
	const first = limit.value;
	limit.value += PAGE;
	addWords();
	await nextTick();
	box.value?.querySelectorAll<HTMLElement>("li button")[first]?.focus({ preventScroll: true });
}

async function addWords(): Promise<void> {
	const [asked, bible] = [verse.value, sheet.bible!];
	const missing = passages.value!.slice(0, limit.value).filter((passage) => !(passage in words.value));
	const loaded = await loadWords(bible, missing);
	if (asked === verse.value) words.value = { ...words.value, ...loaded };
}

function go(passage: string): void {
	const shown = sheet.bible!.name;
	// Two Bibles side by side keep their places, also when these words are of the second one.
	const first = route.query.with === shown ? (findBible([route.params.address].flat()[0]) ?? getOwnBible())!.name : shown;
	closeSheet();
	router.push({ path: `/${first}/${passage}`, query: route.query });
}
</script>
