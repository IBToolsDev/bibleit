<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<!-- Passages to open, each with its words in this Bible: a page of them, and more with "More". A row comes when its words
	are here or cannot come, so that none grows under a finger. What is inside stands below the rows. The slot "words" can
	mark something in the words of a passage, and then they stand there as a whole. -->
	<div>
		<p v-if="there && !there.length" class="py-4 text-p-lg text-ink-gray-8" role="status">{{ empty }}</p>
		<p v-else-if="!count" class="is-late flex items-center gap-2.5 py-4 text-p-lg text-ink-gray-7" role="status"><LoadingIndicator class="size-4" />{{ __("Loading") }}</p>
		<template v-else>
			<ul ref="list" class="mt-1 divide-y divide-outline-gray-1" :lang="bible.language" :dir="bible.direction" @keydown.enter="$event.repeat && $event.preventDefault()">
				<li v-for="passage in there!.slice(0, count)" :key="passage">
					<button type="button" class="-mx-2 block min-h-14 w-[calc(100%+1rem)] rounded-5 px-2 py-3.5 text-start hover:bg-surface-gray-2" @click="go(passage)">
						<bdi class="text-lg-semibold text-ink-gray-9">{{ getReference(bible, readPassage(passage)!) }}</bdi>
						<span v-if="words[passage]" class="quote mt-1 text-[17px] leading-relaxed text-ink-gray-8" :class="$slots.words ? 'block' : 'line-clamp-4'"><slot name="words" :passage="passage" :words="words[passage]">{{ words[passage] }}</slot></span>
						<span v-else-if="passage in words" class="mt-1 block text-p-base text-ink-gray-6" :lang="boot.lang">{{ __("Not in this translation") }}</span>
					</button>
				</li>
			</ul>
			<Button v-if="there!.length > count" size="lg" class="big mt-2 w-full" :label="__('More')" :loading="isLoading" @click="showMore()" />
			<slot />
		</template>
	</div>
</template>

<script setup lang="ts">
import { Button, LoadingIndicator } from "frappe-ui";
import { computed, nextTick, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

import { type Bible, getReference, hasStart } from "@/data/bible";
import { boot } from "@/data/boot";
import { loadWords } from "@/data/library";
import { readPassage } from "@/data/passages";
import { __ } from "@/data/translate";
import { getLinkWay } from "@/read";
import { closeSheet } from "@/ui";

/** No *passages* while they are on their way. *empty* stands there when the Bible has none of them. */
const props = defineProps<{ bible: Bible; passages?: string[]; page: number; empty: string }>();
const route = useRoute();
const router = useRouter();

const there = computed(() => props.passages?.filter((passage) => hasStart(props.bible, readPassage(passage)!)));
const words = ref<Record<string, string>>({});
/** So many rows stand there. */
const count = ref(0);
const isLoading = ref(false);
const list = ref<HTMLElement>();

watch(
	there,
	() => {
		words.value = {};
		count.value = 0;
		show();
	},
	{ immediate: true },
);

/** Get the words of the next rows, and then show these. */
async function show(): Promise<void> {
	const asked = there.value;
	if (!asked?.length) return;
	isLoading.value = true;
	const next = count.value + props.page;
	const loaded = await loadWords(props.bible, asked.slice(count.value, next));
	if (asked !== there.value) return;
	words.value = { ...words.value, ...loaded };
	count.value = next;
	isLoading.value = false;
}

/** The button loses the focus while it waits, and then the page or the sheet around the rows has it. So the first new row
 * gets it, unless the person is elsewhere by now. An Enter that is still held down from "More" does not open that row. */
async function showMore(): Promise<void> {
	const first = count.value;
	await show();
	await nextTick();
	if (list.value && document.activeElement?.contains(list.value)) list.value.querySelectorAll<HTMLElement>("li button")[first]?.focus({ preventScroll: true });
}

function go(passage: string): void {
	closeSheet();
	router.push(getLinkWay(props.bible, passage, route));
}
</script>
