<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<!-- Verses of a Bible, each with its Hebrew or Greek words below it. A tap on a word opens what stands behind it
	(parts/Articles.vue). Whoever listens hears each verse first as a sentence, and then its words. -->
	<div>
		<p class="text-balance text-p-lg text-ink-gray-7">{{ hasWords ? __("Tap a word to learn more about it.") : __("No words to tap in this verse") }}</p>
		<div v-for="{ number, words, pieces, originals } in verses" :key="number" class="mt-3">
			<p v-if="number === '0'" class="text-base-medium text-ink-gray-6">{{ __("The title of the psalm") }}</p>
			<p v-else class="tagged quote text-ink-gray-9" :lang="bible.language" :dir="bible.direction" :data-work="boot.words?.name">
				<span class="sr-only select-none">{{ words }}</span>
				<span v-if="verses.length > 1" class="verse">{{ number }}</span>
				<template v-for="({ text: piece, place }, index) in pieces" :key="index"><a v-if="place" role="link" tabindex="0" :data-article="place[2]" :aria-label="`${piece}, ${place[2]}`">{{ piece }}</a><template v-else>{{ piece }}</template></template>
			</p>
			<ul v-if="text && originals.length" class="originals" :dir="text.language === 'he' ? 'rtl' : 'ltr'" :data-work="text.name">
				<li v-for="{ article, word: [word, say, meaning] } in originals" :key="article">
					<button type="button" :data-article="article" :data-title="word">
						<bdi class="quote" :lang="text.language">{{ word }}</bdi>
						<bdi class="text-sm text-ink-gray-6" lang="en">{{ say }}</bdi>
						<bdi class="text-base text-ink-gray-8" lang="en">{{ meaning || "-" }}</bdi>
					</button>
				</li>
			</ul>
		</div>
		<template v-if="text">
			<p v-if="text.language === 'grc'" class="mt-5 text-p-base text-ink-gray-7">{{ bible.name === "kjv" ? __("The Greek text behind the KJV") : __("The Greek text behind most Bibles of today") }}</p>
			<StudyCredit :work="text" class="mt-3" />
		</template>
	</div>
</template>

<script setup lang="ts">
import { computed } from "vue";

import type { Bible } from "@/data/bible";
import { boot, findInterlinear } from "@/data/boot";
import type { StudiedVerse } from "@/data/interlinear";
import { __ } from "@/data/translate";
import StudyCredit from "@/parts/StudyCredit.vue";

const props = defineProps<{ bible: Bible; passage: string; verses: StudiedVerse[] }>();
/** The site can have got it only after these verses came, and then they have none of its words. */
const text = computed(() => findInterlinear(props.passage));
const hasWords = computed(() => props.verses.some(({ pieces, originals }) => originals.length || pieces.some((piece) => piece.place)));
</script>
