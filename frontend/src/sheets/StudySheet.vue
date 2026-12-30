<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<FormSheet name="study" :title="__('Study')">
		<Articles v-if="sheet.bible && verses" :bible="sheet.bible">
			<p class="text-lg text-ink-gray-7 !outline-none" tabindex="-1"><bdi>{{ getReference(sheet.bible, readPassage(verses)!) }}, {{ sheet.bible.short_title }}</bdi></p>
			<section v-for="{ work, notes, links } in helps" :key="work.name" class="mt-5" :data-work="work.name">
				<h3 class="text-base-medium text-ink-gray-6" lang="en" dir="ltr">{{ work.title }}</h3>
				<div v-for="(note, index) in notes" :key="index" class="mt-4 first-of-type:mt-3">
					<h4 v-if="note.passage !== verses" class="mb-1 text-lg-semibold text-ink-gray-9"><bdi>{{ getReference(sheet.bible, readPassage(note.passage)!) }}</bdi></h4>
					<!-- eslint-disable-next-line vue/no-v-html -->
					<div class="study" lang="en" dir="ltr" v-html="dressStudy(note.html, sheet.bible)" />
				</div>
				<div class="mt-2" lang="en" dir="ltr">
					<Row v-for="{ article, title } in opened.has(work.name) ? links : links.slice(0, MOST)" :key="article" icon="lucide-file-text" :label="title" :data-article="article" />
				</div>
				<Button v-if="links.length > MOST && !opened.has(work.name)" size="lg" class="big mt-2 w-full" :label="__('More')" @click="showAll(work, $event)" />
				<StudyCredit :work="work" class="mt-3 !outline-none" tabindex="-1" />
			</section>
			<div v-if="failure" class="py-4" role="status">
				<p class="text-p-lg text-ink-gray-8">{{ failure }}</p>
				<Button size="lg" class="big mt-3" :label="__('Try again')" @click="tryAgain($event)" />
			</div>
			<p v-else-if="isLoading" class="is-late flex items-center gap-2.5 py-4 text-p-lg text-ink-gray-7" role="status"><LoadingIndicator class="size-4" />{{ __("Loading") }}</p>
			<p v-else-if="!helps.length" class="py-4 text-p-lg text-ink-gray-8" role="status">{{ __("No notes for this verse") }}</p>
			<div v-if="introductions.length" class="mt-5 border-t border-outline-gray-1 pt-2" lang="en" dir="ltr">
				<Row v-for="work in introductions" :key="work.name" icon="lucide-book-open" :label="came.titles[work.name]" :data-work="work.name" :data-article="readPassage(verses)!.book" />
			</div>
		</Articles>
	</FormSheet>
</template>

<script setup lang="ts">
import { Button, LoadingIndicator } from "frappe-ui";
import { computed, nextTick, reactive, ref, watch } from "vue";

import { getReference } from "@/data/bible";
import { boot } from "@/data/boot";
import { loadArticle, loadHelp } from "@/data/library";
import { readPassage } from "@/data/passages";
import { type Link, type Note, type Study, dressStudy } from "@/data/study";
import { __ } from "@/data/translate";
import Articles from "@/parts/Articles.vue";
import FormSheet from "@/parts/FormSheet.vue";
import Row from "@/parts/Row.vue";
import StudyCredit from "@/parts/StudyCredit.vue";
import { getErrorText, sheet } from "@/ui";

/** So many articles of a work stand there at first. */
const MOST = 5;

const verses = ref("");
const noteWorks = computed(() => (boot.studies ?? []).filter((work) => work.kind === "Study notes"));
const works = computed(() => [...noteWorks.value, ...(boot.studies ?? []).filter((work) => work.kind === "Dictionary")]);
/** What has come of each work, by its code: its help with these verses, and the title of its introduction. */
interface Came {
	helps: Record<string, { notes: Note[]; links: Link[] }>;
	titles: Record<string, string>;
}
const came = ref<Came>({ helps: {}, titles: {} });
const helps = computed(() =>
	works.value.flatMap((work) => {
		const help = came.value.helps[work.name];
		return help && help.notes.length + help.links.length ? [{ work, ...help }] : [];
	}),
);
const introductions = computed(() => noteWorks.value.filter((work) => work.name in came.value.titles));
/** The works that show all their articles. */
const opened = reactive(new Set<string>());
const isLoading = ref(false);
const failure = ref("");

watch(
	() => sheet.open,
	() => {
		if (sheet.open !== "study") return;
		verses.value = sheet.passage;
		came.value = { helps: {}, titles: {} };
		opened.clear();
		load();
	},
);

/** Show each part when it and those above it have come, so that no row moves under a finger. One that fails holds up none. */
async function load(): Promise<void> {
	const here = came.value;
	const passage = verses.value;
	const { book } = readPassage(passage)!;
	failure.value = "";
	isLoading.value = true;
	let above: Promise<unknown> = Promise.resolve();
	const show = <T>(coming: Promise<T>, put: (part: T) => void) => {
		const shown = Promise.all([coming, above]).then(([part]) => put(part));
		above = Promise.allSettled([above, coming]);
		return shown;
	};
	const parts = await Promise.allSettled([
		...works.value.map((work) => show(loadHelp(work, passage), (help) => (here.helps[work.name] = help))),
		...noteWorks.value.map((work) => show(loadArticle(work, book), ({ title }) => (here.titles[work.name] = title))),
	]);
	if (here !== came.value) return;

	isLoading.value = false;
	const failed = parts.find((part) => part.status === "rejected");
	if (failed) failure.value = getErrorText(failed.reason);
}

/** Show the other articles. The button goes away, so the focus goes to the first of them. */
async function showAll(work: Study, event: MouseEvent): Promise<void> {
	const section = (event.currentTarget as HTMLElement).closest("section")!;
	opened.add(work.name);
	await nextTick();
	section.querySelectorAll<HTMLElement>("button[data-article]")[MOST].focus();
}

/** The button goes away, so the focus goes to the last line before it: what comes now mostly stands below that. */
function tryAgain(event: MouseEvent): void {
	const before = (event.currentTarget as HTMLElement).parentElement!.previousElementSibling as HTMLElement;
	const line = before.matches("section") ? (before.lastElementChild as HTMLElement) : before;
	line.focus({ preventScroll: true });
	load();
}
</script>
