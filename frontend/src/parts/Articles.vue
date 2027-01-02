<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<!-- What is inside, and over it the articles and topics that somebody opened from it, the last one on top. Those below keep
	their place. A tap on anything with data-article opens that article of the work whose code stands in data-work around it. -->
	<div ref="box" @click="onTap" @keydown.enter="onEnter">
		<div v-show="!trail.length"><slot /></div>
		<Article v-for="({ work, article, title }, index) in trail" v-show="index === trail.length - 1" :key="index" :bible="bible" :work="work" :article="article" :title="title" @back="goBack()" />
	</div>
</template>

<script setup lang="ts">
import { computed, nextTick, ref, watch } from "vue";
import { useRoute, useRouter } from "vue-router";

import type { Bible } from "@/data/bible";
import { boot } from "@/data/boot";
import type { Credited } from "@/data/study";
import Article from "@/parts/Article.vue";
import { getLinkWay } from "@/read";
import { closeSheet, sheet } from "@/ui";

const props = defineProps<{ bible: Bible }>();
const route = useRoute();
const router = useRouter();
const box = ref<HTMLElement>();

/** The open articles, each with what was tapped to open it and how far the sheet had moved then. */
const trail = ref<{ work: Credited; article: string; title: string; from: HTMLElement; top: number }[]>([]);
/** The work of the one on top. */
const work = computed(() => trail.value.at(-1)?.work);
defineExpose({ work });

// They are still there when a sheet opens again before it has moved away. Beside a chapter they stay under a sheet.
watch(
	() => sheet.open,
	() => sheet.open && box.value?.closest("[role=dialog]") && (trail.value = []),
);

// The element that scrolls: beside a chapter, and in Frappe UI's BottomSheet and Dialog.
const getScroller = () => box.value!.closest(".overflow-y-auto")!;

function onTap(event: MouseEvent): void {
	const from = (event.target as HTMLElement).closest<HTMLElement>("[data-article], a[href^='/read/']");
	if (!from) return;
	if (from.dataset.article) return void open(from);
	// A new tab or window gets the address itself.
	if (event.ctrlKey || event.metaKey || event.shiftKey) return;
	event.preventDefault();
	closeSheet();
	router.push(getLinkWay(props.bible, from.getAttribute("href")!.slice("/read/".length), route));
}

/** A link to an article has no address, so the browser makes no click from this key. One that is still held down from
 * another button, such as "More" or Back, opens nothing. */
function onEnter(event: KeyboardEvent): void {
	if (event.repeat) return event.preventDefault();
	const from = event.target as HTMLElement;
	if (from.matches("a[data-article]")) open(from);
}

async function open(from: HTMLElement): Promise<void> {
	const code = from.closest<HTMLElement>("[data-work]")!.dataset.work;
	const works = [boot.topics, boot.words, ...(boot.interlinear ?? []), ...(boot.studies ?? [])];
	// The site can have deleted the work of an open article since.
	const opened = works.find((one) => one?.name === code) ?? work.value!;
	trail.value.push({ work: opened, article: from.dataset.article!, title: from.dataset.title ?? from.textContent!.trim(), from, top: getScroller().scrollTop });
	await nextTick();
	getScroller().scrollTop = 0;
}

async function goBack(): Promise<void> {
	const { from, top } = trail.value.pop()!;
	await nextTick();
	getScroller().scrollTop = top;
	from.focus({ preventScroll: true });
}
</script>
