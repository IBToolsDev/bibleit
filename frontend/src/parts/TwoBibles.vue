<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<!-- A chapter in two Bibles, verse beside verse. A table, so that a screen reader says which Bible it reads. -->
	<div role="table">
		<div
			ref="names"
			role="row"
			class="sticky z-[5] grid grid-cols-2 gap-x-12 bg-surface-base transition-transform duration-200 print:static print:!transform-none"
			:style="{ top: `${bar}px`, transform: isBarHidden ? `translateY(calc(env(safe-area-inset-top) - ${bar}px))` : '' }"
		>
			<div v-for="bible in [first, second]" :key="bible.name" role="columnheader" class="relative border-b border-outline-gray-1 pb-1" :aria-label="bible.title">
				<div class="flex items-center gap-2">
					<h2 class="quote min-w-0 flex-1 break-words py-2 text-[1.35rem] leading-tight text-ink-gray-9" :lang="bible.language"><bdi>{{ getChapterTitle(bible, chapter) }}</bdi></h2>
					<Credit :bible="bible" class="justify-end" />
					<template v-if="bible === second">
						<button v-if="boot.bibles.length > 2" type="button" class="flex size-11 shrink-0 items-center justify-center rounded-full text-ink-gray-7 hover:bg-surface-gray-2 print:hidden" :aria-label="__('Choose the second Bible')" @click="openSheet('second', { bible: first, passage: chapter })">
							<span class="lucide-chevron-down size-5" aria-hidden="true" />
						</button>
						<button type="button" class="flex size-11 shrink-0 items-center justify-center rounded-full text-ink-gray-7 hover:bg-surface-gray-2 print:hidden" :aria-label="__('Close the second Bible')" @click="emit('close')">
							<span class="lucide-x size-5" aria-hidden="true" />
						</button>
					</template>
				</div>
				<!-- In the empty column, and in sight wherever the person reads on in the first Bible. -->
				<p v-if="bible === second && failure" class="absolute inset-x-0 top-full flex flex-wrap items-center gap-x-3 pt-2 text-p-lg text-ink-gray-8" role="status">
					{{ failure === "missing" ? __("The {0} has no such passage.", [bible.short_title]) : failure === "signal" ? __("This chapter needs a signal") : __("This chapter did not load") }}
					<button v-if="failure !== 'missing'" type="button" class="link text-lg-medium" @click="emit('again')">{{ __("Try again") }}</button>
				</p>
				<p v-else-if="bible === second && !secondWords" class="is-late absolute inset-x-0 top-full flex items-center gap-2.5 pt-4 text-p-lg text-ink-gray-7" role="status"><LoadingIndicator class="size-4" />{{ __("Waiting for the signal") }}</p>
			</div>
		</div>
		<div role="rowgroup" class="scripture beside" tabindex="-1" :class="{ lines: text.lines, red: text.red }">
			<template v-for="{ verse, cells } in rows" :key="verse">
				<!-- The headings have a row of their own, so that the verses under them begin at the same height. -->
				<div v-if="cells.some((cell) => cell.headings)" role="row" class="grid grid-cols-2 items-end gap-x-12 pt-5">
					<!-- eslint-disable-next-line vue/no-v-html -->
					<div v-for="(cell, side) in cells" :key="side" role="cell" class="min-w-0" v-bind="columns[side]" v-html="cell.headings" />
				</div>
				<div v-if="verse < Infinity" role="row" class="grid grid-cols-2 gap-x-12 py-2">
					<template v-for="(cell, side) in cells" :key="side">
						<div v-if="!cell.words && (side === 0 || secondWords)" role="cell"><span class="text-[0.8em] text-ink-gray-6">{{ __("Not in this translation") }}</span></div>
						<!-- eslint-disable-next-line vue/no-v-html -->
						<div v-else role="cell" class="min-w-0" v-bind="columns[side]" v-html="cell.words" />
					</template>
				</div>
			</template>
		</div>
	</div>
</template>

<script setup lang="ts">
import { LoadingIndicator } from "frappe-ui";
import { computed, ref } from "vue";

import { type Bible, getChapterTitle } from "@/data/bible";
import { boot } from "@/data/boot";
import { getRows } from "@/data/rows";
import { text } from "@/data/settings";
import { __ } from "@/data/translate";
import Credit from "@/parts/Credit.vue";
import { isBarHidden, openSheet } from "@/ui";

/** *words* and *secondWords* as `dress` gives them. *secondWords* is "" until they are here. *bar* is the height of the
 * bar above the names. */
const props = defineProps<{ chapter: string; first: Bible; words: string; second: Bible; secondWords: string; failure: "" | "signal" | "other" | "missing"; bar: number }>();
const emit = defineEmits<{ close: []; again: [] }>();
const names = ref<HTMLElement>();
defineExpose({ names });

const rows = computed(() => getRows(props.words, props.secondWords));
const columns = computed(() => [props.first, props.second].map((bible) => ({ lang: bible.language, dir: bible.direction, "data-work": bible.name })));
</script>
