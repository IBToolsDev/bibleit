<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<TopBar :title="__('Notes')" />

	<div class="mx-auto w-full max-w-[40rem] px-6 pb-28 pt-5 lg:pb-14 lg:pt-10">
		<div v-if="!marks.length" class="py-12 text-center">
			<Drawing name="quill" />
			<p class="mt-5 text-balance text-xl-semibold text-ink-gray-9">{{ __("Tap a verse in Read to highlight it or to write a note") }}</p>
			<KeptHere v-if="!isGuest" class="mt-4" />
			<button v-else type="button" class="link mt-3 text-lg text-ink-gray-8" @click="openSheet('signin')">{{ __("Sign in to see your notes") }}</button>
		</div>
		<template v-else>
			<KeptHere class="mb-4" />
			<TextInput v-model="question" size="lg" class="tall" type="search" :placeholder="__('Search')" :aria-label="__('Search your notes')" autocomplete="off" enterkeyhint="search">
				<template #prefix><span class="lucide-search size-4 text-ink-gray-6" aria-hidden="true" /></template>
			</TextInput>
			<div class="mt-3 flex items-center justify-between gap-2">
				<div class="-ms-1.5 flex" role="group" :aria-label="__('Only this color')">
					<button v-for="{ value, label } in colors" :key="value" type="button" class="flex size-11 items-center justify-center rounded-full" :aria-label="label" :aria-pressed="color === value" @click="color = color === value ? '' : value">
						<span class="flex size-8 items-center justify-center rounded-full border border-outline-gray-3" :class="`is-${value}`"><span v-if="color === value" class="lucide-check size-4 text-ink-gray-9" aria-hidden="true" /></span>
					</button>
				</div>
				<button type="button" class="link text-base text-ink-gray-7" @click="isInOrder = !isInOrder">{{ isInOrder ? __("In Bible order") : __("Newest first") }}</button>
			</div>

			<ul class="mt-2 divide-y divide-outline-gray-1 border-t border-outline-gray-1">
				<li v-for="mark in found.slice(0, limit)" :key="mark.name">
					<RouterLink :to="`/${(getBible(mark) ?? getOwnBible())?.name ?? mark.bible}/${mark.passage}`" class="-mx-3 block rounded-5 px-3 py-4 hover:bg-surface-gray-2">
						<span class="flex items-center gap-2 text-lg-semibold text-ink-gray-9">
							<span v-if="mark.color" class="flex shrink-0 gap-1">
								<span v-for="{ value, label } in getColors(mark)" :key="value" class="size-3.5 rounded-full border border-outline-gray-3" :class="`is-${value}`" role="img" :aria-label="label" />
							</span>
							<span class="min-w-0 flex-1"><bdi>{{ getTitle(mark) }}</bdi> <bdi v-if="boot.bibles.length > 1 || !getBible(mark)" class="ms-1 text-base text-ink-gray-6">{{ getBible(mark)?.short_title ?? mark.bible.toUpperCase() }}</bdi></span>
							<time class="shrink-0 text-base text-ink-gray-6" :datetime="mark.changed">{{ writeDay(mark.changed) }}</time>
						</span>
						<span v-if="mark.note" dir="auto" class="mt-1.5 line-clamp-6 whitespace-pre-line text-p-lg text-ink-gray-9">{{ texts.get(mark.name) }}</span>
						<span v-if="words[mark.name]" class="quote mt-1.5 line-clamp-2 text-[17px] leading-relaxed text-ink-gray-7" dir="auto">{{ words[mark.name] }}</span>
						<span v-if="secondNotes.has(mark.name)" class="mt-1 block text-base text-ink-gray-6">{{ isPhone ? __("From this phone") : __("From this device") }}</span>
						<span v-if="mark.reason" class="mt-1 block text-base text-ink-red-7">{{ __("Not saved on the server") }}</span>
					</RouterLink>
				</li>
			</ul>
			<p v-if="!found.length" class="py-6 text-p-lg text-ink-gray-7" role="status">{{ __("No note is like this") }}</p>
			<Button v-if="found.length > limit" size="lg" class="big mt-4 w-full" :label="__('More')" @click="limit += PAGE" />
			<button type="button" class="link mt-4 text-lg text-ink-gray-8" @click="saveAll()">{{ __("Save all as a text file") }}</button>
		</template>
	</div>
</template>

<script lang="ts">
const PAGE = 50;
/** What the person looked for. It stays while they open a verse and come back. */
const question = ref("");
const color = ref("");
const isInOrder = ref(false);
const limit = ref(PAGE);
let top = 0;
</script>

<script setup lang="ts">
import { Button, TextInput } from "frappe-ui";
import { computed, nextTick, onMounted, ref, watch } from "vue";
import { onBeforeRouteLeave } from "vue-router";

import type { Bible } from "@/data/bible";
import { boot, findBible, getOwnBible } from "@/data/boot";
import { hasColor } from "@/data/colors";
import { getKeptWords } from "@/data/library";
import { getText } from "@/data/note";
import { isGuest, marks, secondNotes } from "@/data/notes";
import { BOOKS, EXTRA_BOOKS, readPassage } from "@/data/passages";
import type { Mark } from "@/data/phone";
import { getName } from "@/data/readings";
import { fold } from "@/data/search";
import { __ } from "@/data/translate";
import Drawing from "@/parts/Drawing.vue";
import KeptHere from "@/parts/KeptHere.vue";
import TopBar from "@/parts/TopBar.vue";
import { colors, isPhone, moveTo, openSheet, showError } from "@/ui";

const getBible = (mark: Mark): Bible | undefined => findBible(mark.bible);
/** A note stays when its Bible is gone from the site. Then another Bible names the passage and opens it. */
function getTitle(mark: Mark): string {
	const bible = getBible(mark) ?? getOwnBible();
	return bible ? getName(bible, mark.passage) : mark.passage;
}

const getColors = (mark: Mark) => colors.value.filter(({ value }) => hasColor(mark, value));

const ORDER = [...BOOKS, ...EXTRA_BOOKS];
const getPlace = ({ passage }: Mark) => {
	const { book, chapter, verse } = readPassage(passage)!;
	return ORDER.indexOf(book) * 1e6 + chapter * 1e3 + verse!;
};

const texts = computed(() => new Map(marks.value.map((mark) => [mark.name, getText(mark.note)])));
/** What a search looks through, folded once for each note. */
const folded = computed(() => new Map(marks.value.map((mark) => [mark.name, fold(`${getTitle(mark)} ${texts.value.get(mark.name)}`)])));
const found = computed(() => {
	const wanted = fold(question.value);
	const list = marks.value.filter((mark) => (!color.value || hasColor(mark, color.value)) && (!wanted || folded.value.get(mark.name)!.includes(wanted)));
	return isInOrder.value ? list.sort((a, b) => getPlace(a) - getPlace(b)) : list;
});
watch([question, color, isInOrder], () => (limit.value = PAGE));

/* The words of the verses, when their chapter is on this phone. */
const words = ref<Record<string, string>>({});
async function getWords(mark: Mark): Promise<string> {
	const bible = getBible(mark);
	return (bible && (await getKeptWords(bible, mark.passage))) ?? "";
}
watch(
	() => found.value.slice(0, limit.value).filter((mark) => !(mark.name in words.value)),
	async (missing) => {
		const loaded = await Promise.all(missing.map(async (mark) => [mark.name, await getWords(mark)]));
		if (loaded.length) words.value = { ...words.value, ...Object.fromEntries(loaded) };
	},
	{ immediate: true },
);

const writeDay = (time: string) => {
	const day = new Date(time.slice(0, 19));
	const isThisYear = day.getFullYear() === new Date().getFullYear();
	return day.toLocaleDateString(boot.lang, { day: "numeric", month: "short", year: isThisYear ? undefined : "numeric" });
};

async function saveAll(): Promise<void> {
	try {
		const parts = await Promise.all(
			marks.value.map(async (mark) => {
				const label = getColors(mark).map((one) => one.label).join(", ");
				return [`${getTitle(mark)}, ${getBible(mark)?.title ?? mark.bible.toUpperCase()}`, label, await getWords(mark), texts.value.get(mark.name)].filter(Boolean).join("\n");
			}),
		);
		const link = document.createElement("a");
		link.href = URL.createObjectURL(new Blob([`${parts.join("\n\n")}\n`], { type: "text/plain" }));
		link.download = `${__("Notes")}.txt`;
		link.click();
		setTimeout(() => URL.revokeObjectURL(link.href), 60_000);
	} catch (error) {
		showError(error);
	}
}

document.title = `${__("Notes")}, Bibleit`;
onBeforeRouteLeave(() => void (top = window.scrollY));
onMounted(() => nextTick(() => moveTo(window.history.state?.forward ? top : 0)));
</script>
