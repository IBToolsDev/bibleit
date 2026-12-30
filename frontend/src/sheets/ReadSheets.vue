<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<FormSheet name="goto" :title="__('Go to')">
		<form v-if="sheet.bible" @submit.prevent="enter()">
			<TextInput v-model="typed" size="lg" class="tall" :label="__('A passage or words')" :placeholder="__('John 3:16')" autocomplete="off" enterkeyhint="go" :autofocus="!isMobile" />
		</form>
		<template v-if="sheet.bible && typed.trim()">
			<Row v-for="one in found" :key="one.passage" icon="lucide-book-open" class="mt-1" :label="one.label" @click="go(one.passage)" />
			<p v-if="isMissing" class="mt-3 text-p-lg text-ink-gray-7" role="status">{{ __("No such passage") }}</p>
			<Row v-if="!found.some((one) => readPassage(one.passage))" icon="lucide-search" class="mt-1" :label="__('Search for “{0}”', [typed.trim()])" @click="look()" />
		</template>
		<template v-else-if="sheet.bible && book">
			<button type="button" class="-ms-2 mt-3 flex min-h-11 items-center gap-1 rounded-5 px-2 text-lg-medium text-ink-gray-9 hover:bg-surface-gray-2" @click="book = undefined">
				<span class="lucide-chevron-left size-5 rtl:-scale-x-100" aria-hidden="true" /><bdi>{{ book.name }}</bdi>
			</button>
			<div class="mt-2 grid grid-cols-[repeat(auto-fill,minmax(max(48px,2.8em),1fr))] gap-1.5 text-lg">
				<button v-for="(_last, number) in book.last_verses" :key="number" type="button" class="flex min-h-12 items-center justify-center rounded-5 bg-surface-gray-2 tabular-nums text-ink-gray-9 hover:bg-surface-gray-3" :aria-label="getChapterTitle(sheet.bible, `${book.code}.${number}`)" @click="go(`${book.code}.${number}`)">
					{{ number }}
				</button>
			</div>
		</template>
		<div v-else-if="sheet.bible" class="mt-4 text-lg" :lang="sheet.bible.language" :dir="sheet.bible.direction">
			<div v-for="(part, index) in parts" :key="index" class="grid grid-cols-[repeat(auto-fill,minmax(max(8.5rem,8.5em),1fr))] gap-x-2" :class="index ? 'mt-3 border-t border-outline-gray-1 pt-3' : ''">
				<button v-for="one in part" :key="one.code" type="button" class="min-h-11 min-w-0 break-words rounded-5 px-2.5 py-1.5 text-start leading-snug text-ink-gray-9 hover:bg-surface-gray-2" @click="open(one)">
					{{ one.name }}
				</button>
			</div>
		</div>
	</FormSheet>

	<FormSheet name="credit" :title="sheet.bible?.short_title ?? ''">
		<dl v-if="sheet.bible" class="grid gap-4 text-p-lg text-ink-gray-9">
			<div v-for="[term, value] in facts" :key="term">
				<dt class="text-base text-ink-gray-6">{{ term }}</dt>
				<dd class="break-words"><bdi>{{ value }}</bdi></dd>
			</div>
		</dl>
	</FormSheet>

	<FormSheet name="text" :title="__('Text settings')">
		<div class="flex items-center gap-3">
			<Button size="lg" class="big min-w-14 !text-[16px]" label="A" :aria-label="__('Smaller')" :disabled="size === 0" @click="text.size = SIZES[size - 1]" />
			<p class="flex-1 text-center text-lg text-ink-gray-7" aria-live="polite">{{ __("Size {0} of {1}", [size + 1, SIZES.length]) }}</p>
			<Button size="lg" class="big min-w-14 !text-[24px]" label="A" :aria-label="__('Larger')" :disabled="size === SIZES.length - 1" @click="text.size = SIZES[size + 1]" />
		</div>
		<TabButtons v-model="scheme" class="segments mt-4 w-full" size="md" fluid :options="schemes" :aria-label="__('Light or dark')" />
		<Switch v-model="text.lines" class="switch-row mt-3" size="md" :label="__('Each verse on its own line')" />
		<Switch v-model="text.red" class="switch-row" size="md" :label="__('Words of Jesus in red')" />
	</FormSheet>

	<FormSheet name="share" :title="__('Share')">
		<template v-if="sheet.bible && sheet.passage">
			<p class="quote text-[19px] leading-relaxed text-ink-gray-9" :lang="sheet.bible.language" :dir="sheet.bible.direction">{{ sheet.words }}</p>
			<p class="mt-3 text-p-lg text-ink-gray-7"><bdi>{{ getReference(sheet.bible, readPassage(sheet.passage)!) }}, {{ sheet.bible.title }}</bdi></p>
			<p v-if="needsCredit(sheet.bible)" class="mt-1 text-p-base text-ink-gray-6">{{ sheet.bible.credit }} {{ sheet.bible.license }}</p>
			<p class="mt-1 break-all text-p-base text-ink-gray-6">{{ getAddress(sheet.bible, sheet.passage) }}</p>
		</template>
		<template #actions>
			<div class="grid grid-cols-2 gap-2.5">
				<Button size="lg" variant="outline" class="big" :label="__('Copy')" @click="copy(shareText)" />
				<Button size="lg" variant="solid" class="big" :label="__('Share')" @click="share(shareText)" />
			</div>
		</template>
	</FormSheet>
</template>

<script setup lang="ts">
import { Button, Switch, TabButtons, TextInput } from "frappe-ui";
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";

import { type Book, getBook, getChapterTitle, getReference, hasStart } from "@/data/bible";
import { findPassages } from "@/data/names";
import { BOOKS, readPassage } from "@/data/passages";
import { SIZES, scheme, text } from "@/data/settings";
import { __ } from "@/data/translate";
import FormSheet from "@/parts/FormSheet.vue";
import Row from "@/parts/Row.vue";
import { copy, getAddress, getShareText, needsCredit, share } from "@/share";
import { closeSheet, isMobile, isPhone, sheet } from "@/ui";

const router = useRouter();

/* Go to */
const typed = ref("");
const book = ref<Book>();
watch(
	() => sheet.open,
	() => {
		if (sheet.open !== "goto") return;
		typed.value = "";
		book.value = undefined;
	},
);
const parts = computed(() => {
	const isOld = (one: Book) => BOOKS.indexOf(one.code) < BOOKS.indexOf("MAT");
	const books = sheet.bible!.books;
	return [books.filter(isOld), books.filter((one) => !isOld(one))].filter((part) => part.length);
});
const passages = computed(() => findPassages(typed.value, sheet.bible!));
const found = computed(() => {
	const bible = sheet.bible!;
	return passages.value.flatMap((passage) => {
		const read = readPassage(passage);
		if (!read) return [{ passage, label: getBook(bible, passage)!.name }];
		return hasStart(bible, read) ? [{ passage, label: getReference(bible, read) }] : [];
	});
});
const isMissing = computed(() => passages.value.length > 0 && !found.value.length);
function enter(): void {
	if (found.value.length) go(found.value[0].passage);
	else if (!isMissing.value) look();
}
function look(): void {
	if (!typed.value.trim()) return;
	closeSheet();
	router.push({ path: "/search", query: { q: typed.value.trim() } });
}
/** Open a passage, or show the chapters of a book. A book with one chapter opens. */
function go(passage: string): void {
	const one = getBook(sheet.bible!, passage);
	if (one) {
		typed.value = "";
		return open(one);
	}
	closeSheet();
	// Forced, so that the page also moves back to a passage that it already has as its address.
	router.push({ path: `/${sheet.bible!.name}/${passage}`, force: true });
}
function open(one: Book): void {
	const chapters = Object.keys(one.last_verses);
	if (chapters.length === 1) go(`${one.code}.${chapters[0]}`);
	else book.value = one;
}

/* Credit */
const facts = computed(() => {
	const { title, credit, license, source } = sheet.bible!;
	return [[__("Title"), title], [__("Credit"), __(credit)], [__("License"), license], [__("Source"), source]];
});

/* Text settings */
const size = computed(() => Math.max(0, SIZES.indexOf(text.size)));
const schemes = computed(() => [
	{ label: __("Light"), value: "light" },
	{ label: __("Dark"), value: "dark" },
	{ label: isPhone.value ? __("As the phone") : __("As the device"), value: "system" },
]);

/* Share */
const shareText = computed(() => getShareText(sheet.bible!, sheet.passage, sheet.words));
</script>
