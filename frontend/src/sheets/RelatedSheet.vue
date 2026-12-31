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
				<PassageList v-else :bible="sheet.bible" :passages="passages" :page="10" :empty="__('No related passages for this verse')">
					<p class="mt-4 text-p-base text-ink-gray-7">{{ __(boot.cross_references?.credit ?? "") }}</p>
				</PassageList>
			</div>
		</template>
	</FormSheet>
</template>

<script setup lang="ts">
import { Button } from "frappe-ui";
import { ref, watch } from "vue";

import { getReference } from "@/data/bible";
import { boot } from "@/data/boot";
import { loadRelated } from "@/data/library";
import { readPassage, writePassage } from "@/data/passages";
import { __ } from "@/data/translate";
import FormSheet from "@/parts/FormSheet.vue";
import PassageList from "@/parts/PassageList.vue";
import { sheet } from "@/ui";

/** The first of the verses that somebody tapped. */
const verse = ref("");
const passages = ref<string[]>();
const isFailed = ref(false);
const box = ref<HTMLElement>();

watch(
	() => sheet.open,
	() => sheet.open === "related" && load(),
);

async function load(): Promise<void> {
	const at = readPassage(sheet.passage)!;
	const asked = writePassage({ ...at, lastChapter: at.chapter, lastVerse: at.verse });
	verse.value = asked;
	passages.value = undefined;
	isFailed.value = false;
	try {
		const found = await loadRelated(asked);
		if (asked === verse.value) passages.value = found;
	} catch {
		isFailed.value = asked === verse.value;
	}
}

/** The button that was tapped goes, so the words get the focus. */
function again(): void {
	load();
	box.value?.focus({ preventScroll: true });
}
</script>
