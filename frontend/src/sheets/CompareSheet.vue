<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<FormSheet name="compare" :title="__('Compare')">
		<template v-if="sheet.bible && passage">
			<ul class="divide-y divide-outline-gray-1">
				<li v-for="bible in shown" :key="bible.name" class="py-4 first:pt-0" :dir="bible.direction">
					<p class="flex flex-wrap items-center justify-between gap-x-3">
						<bdi class="text-lg-medium text-ink-gray-9" :lang="bible.language">{{ getReference(getBook(bible, passage) ? bible : sheet.bible, readPassage(passage)!) }}</bdi>
						<Credit :bible="bible" class="justify-end" />
					</p>
					<p v-if="words[bible.name]" class="quote text-[18px] leading-relaxed text-ink-gray-9" :lang="bible.language">{{ words[bible.name] }}</p>
					<p v-else-if="words[bible.name] === ''" class="text-p-lg text-ink-gray-6">{{ __("Not in this translation") }}</p>
					<div v-else-if="failed.has(bible.name)" role="status">
						<p class="text-p-lg text-ink-gray-8">{{ __("These words did not load") }}</p>
						<Button size="lg" class="big mt-2" :label="__('Try again')" @click="load(bible)" />
					</div>
					<p v-else class="is-late flex items-center gap-2.5 text-p-lg text-ink-gray-7" role="status"><LoadingIndicator class="size-4" />{{ __("Waiting for the signal") }}</p>
				</li>
			</ul>
			<p v-if="isOffline" class="mt-1 border-t border-outline-gray-1 pt-4 text-p-base text-ink-gray-7" role="status">
				{{ isPhone ? __("Only the Bibles on this phone. The others need a signal.") : __("Only the Bibles on this device. The others need a signal.") }}
			</p>
		</template>
	</FormSheet>
</template>

<script setup lang="ts">
import { Button, LoadingIndicator } from "frappe-ui";
import { computed, ref, watch } from "vue";

import { isOffline } from "@/data/api";
import { type Bible, getBook, getReference, hasStart } from "@/data/bible";
import { listBibles } from "@/data/boot";
import { loadWords } from "@/data/library";
import { readPassage } from "@/data/passages";
import { __ } from "@/data/translate";
import Credit from "@/parts/Credit.vue";
import FormSheet from "@/parts/FormSheet.vue";
import { isPhone, sheet } from "@/ui";

const passage = ref("");
/** The words by the code of the Bible: "" where the Bible does not have them, and nothing before an answer came. */
const words = ref<Record<string, string>>({});
const failed = ref(new Set<string>());
/** With no signal only what is on the phone. */
const shown = computed(() => listBibles().filter((bible) => !isOffline.value || bible.name in words.value));

watch(
	() => sheet.open,
	() => {
		if (sheet.open !== "compare") return;
		passage.value = sheet.passage;
		words.value = {};
		loadAll();
	},
);
watch(isOffline, () => sheet.open === "compare" && !isOffline.value && loadAll());

function loadAll(): void {
	for (const bible of listBibles()) if (!(bible.name in words.value)) load(bible);
}

async function load(bible: Bible): Promise<void> {
	const asked = passage.value;
	failed.value.delete(bible.name);
	const found = hasStart(bible, readPassage(asked)!) ? await loadWords(bible, [asked]) : { [asked]: "" };
	if (asked !== passage.value) return;
	if (asked in found) words.value[bible.name] = found[asked];
	else failed.value.add(bible.name);
}
</script>
