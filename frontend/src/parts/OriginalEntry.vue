<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<!-- A word of the Hebrew or Greek text: what it means in its verse and its form there, and then what the dictionary says. -->
	<div>
		<p class="text-p-lg text-ink-gray-7"><bdi>{{ word.say }}</bdi></p>
		<section class="mt-5">
			<h4 class="text-base-medium text-ink-gray-6">{{ __("In this verse") }}</h4>
			<div class="study mt-1" lang="en" dir="ltr">
				<p v-if="word.meaning">{{ word.meaning }}</p>
				<p v-for="[name, explanation] in word.forms" :key="name">{{ name }}<span class="block text-p-base text-ink-gray-7">{{ explanation }}</span></p>
			</div>
		</section>
		<template v-if="word.entry">
			<h4 class="mt-6 text-base-medium text-ink-gray-6">{{ __("In the dictionary") }}</h4>
			<p class="quote mt-1 text-[1.75rem] leading-9 text-ink-gray-9"><bdi :lang="word.entry.lang">{{ word.entry.word }}</bdi></p>
			<WordEntry :bible="bible" :number="word.number" :entry="word.entry"><slot /></WordEntry>
		</template>
		<slot v-else />
	</div>
</template>

<script setup lang="ts">
import type { Bible } from "@/data/bible";
import type { OriginalWord } from "@/data/interlinear";
import { __ } from "@/data/translate";
import WordEntry from "@/parts/WordEntry.vue";

defineProps<{ bible: Bible; word: OriginalWord }>();
</script>
