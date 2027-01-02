<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<!-- What the dictionaries say about a Hebrew or Greek word, and each verse that has it in the KJV, in the words of this Bible.
	Its links open other entries, also when it stands below a word of the Hebrew or Greek text. -->
	<div :data-work="boot.words?.name">
		<p class="text-p-lg text-ink-gray-7">
			{{ __("{0}, say {1}", [entry.transliteration, entry.pronunciation]) }}<br />{{ __("Strong's {0}", [number]) }}
		</p>
		<section v-for="{ label, html } in parts" :key="label" class="mt-5">
			<h4 class="text-base-medium text-ink-gray-6">{{ label }}</h4>
			<!-- eslint-disable-next-line vue/no-v-html -->
			<div class="study mt-1" lang="en" dir="ltr" v-html="dressStudy(html, bible)" />
		</section>
		<h4 class="mt-6 text-lg-semibold text-ink-gray-9">{{ count }}</h4>
		<PassageList v-if="entry.verses.length" :bible="bible" :passages="passages" :page="50" :empty="__('Not in this translation')">
			<template #words="{ passage, words }">
				<template v-for="({ text, place }, index) in cutWords(words, hasNumbers(bible) ? places.get(passage)! : [])" :key="index"><mark v-if="place">{{ text }}</mark><template v-else>{{ text }}</template></template>
			</template>
			<slot />
		</PassageList>
		<slot v-else />
	</div>
</template>

<script setup lang="ts">
import { computed } from "vue";

import type { Bible } from "@/data/bible";
import { boot, hasNumbers } from "@/data/boot";
import { type Entry, type Place, cutWords } from "@/data/strongs";
import { dressStudy } from "@/data/study";
import { __ } from "@/data/translate";
import PassageList from "@/parts/PassageList.vue";

const props = defineProps<{ bible: Bible; number: string; entry: Entry }>();

const parts = computed(() =>
	[
		{ label: __("What it means"), html: props.entry.meanings.map((meaning) => `<p>${meaning}</p>`).join("") },
		{ label: __("How the KJV translates it"), html: props.entry.usage },
		{ label: __("Where it comes from"), html: props.entry.origin },
	].filter((part) => part.html),
);

const places = computed(() => new Map(props.entry.verses.map(([passage, ...found]) => [passage, found as Place[]])));
const passages = computed(() => [...places.value.keys()]);
const count = computed(() => {
	const { size } = places.value;
	if (!size) return __("No verse of the {0} has this number", ["KJV"]);
	return size === 1 ? __("In 1 verse of the {0}", ["KJV"]) : __("In {0} verses of the {1}", [size.toLocaleString(boot.lang), "KJV"]);
});
</script>
