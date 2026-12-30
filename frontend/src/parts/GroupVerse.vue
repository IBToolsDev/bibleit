<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<!-- The memory verse of a group, with its words. -->
	<div v-if="bible">
		<p class="flex flex-wrap items-center gap-x-3 text-xl-semibold text-ink-gray-9"><bdi>{{ getVerseName(verse) }}</bdi><Credit :bible="bible" /></p>
		<p class="text-p-lg text-ink-gray-6">{{ __("For {0}", [getLongDay(verse.learn_by)]) }}</p>
		<p v-if="words" class="quote mt-1.5 break-words text-[19px] leading-relaxed text-ink-gray-9" :lang="bible.language" :dir="bible.direction">{{ words }}</p>
		<p v-else-if="words === ''" class="mt-1.5 text-p-lg text-ink-gray-6">{{ __("Not in this translation") }}</p>
	</div>
</template>

<script setup lang="ts">
import { computed, ref, watch } from "vue";

import type { GroupVerse } from "@/data/group";
import { loadWords } from "@/data/library";
import { __ } from "@/data/translate";
import { getLongDay, getVerseBible, getVerseName } from "@/group";
import Credit from "@/parts/Credit.vue";

const props = defineProps<{ verse: GroupVerse }>();
const bible = computed(() => getVerseBible(props.verse));
/** Nothing until an answer came. */
const words = ref<string>();
watch(
	() => bible.value && `${bible.value.name}/${props.verse.passage}`,
	async (asked) => {
		words.value = undefined;
		if (!asked) return;
		const { passage } = props.verse;
		const loaded = await loadWords(bible.value!, [passage]);
		if (asked === `${bible.value!.name}/${props.verse.passage}`) words.value = loaded[passage];
	},
	{ immediate: true },
);
</script>
