<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<FormSheet name="goto" :title="title">
		<!-- It fills the sheet, so that no row moves when others come below it. -->
		<Articles v-if="sheet.bible" ref="articles" class="min-h-[calc(90dvh-7rem)] lg:min-h-[calc(100dvh-12rem)]" :bible="sheet.bible">
			<form @submit.prevent="enter()">
				<TextInput v-model="typed" size="lg" class="tall" :label="__('A passage or words')" :placeholder="__('John 3:16')" autocomplete="off" enterkeyhint="go" :autofocus="!isMobile" />
			</form>
			<template v-if="typed.trim()">
				<Row v-for="one in found" :key="one.passage" icon="lucide-book-open" class="mt-1" :label="one.label" @click="go(one.passage)" />
				<p v-if="isMissing" class="mt-3 text-p-lg text-ink-gray-7" role="status">{{ __("No such passage") }}</p>
				<Row v-if="!found.some((one) => readPassage(one.passage))" icon="lucide-search" class="mt-1" :label="__('Search for “{0}”', [typed.trim()])" @click="look()" />
				<section v-if="topics.length" class="mt-4" :data-work="boot.topics!.name" lang="en" dir="ltr">
					<h3 class="text-base-medium text-ink-gray-6" :lang="boot.lang">{{ __("Topics") }}</h3>
					<Row v-for="{ article, title } in topics" :key="article" icon="lucide-tag" :label="title" :data-article="article" />
				</section>
				<section v-for="{ work, found: ofWork } in dictionaries" :key="work.name" class="mt-4" :data-work="work.name" lang="en" dir="ltr">
					<h3 class="text-base-medium text-ink-gray-6">{{ work.title }}</h3>
					<Row v-for="{ article, title } in ofWork" :key="article" icon="lucide-file-text" :label="title" :data-article="article" />
				</section>
			</template>
			<template v-else-if="book">
				<button type="button" class="-ms-2 mt-3 flex min-h-11 items-center gap-1 rounded-5 px-2 text-lg-medium text-ink-gray-9 hover:bg-surface-gray-2" @click="book = undefined">
					<span class="lucide-chevron-left size-5 rtl:-scale-x-100" aria-hidden="true" /><bdi>{{ book.name }}</bdi>
				</button>
				<div class="mt-2 grid grid-cols-[repeat(auto-fill,minmax(max(48px,2.8em),1fr))] gap-1.5 text-lg">
					<button v-for="(_last, number) in book.last_verses" :key="number" type="button" class="flex min-h-12 items-center justify-center rounded-5 bg-surface-gray-2 tabular-nums text-ink-gray-9 hover:bg-surface-gray-3" :aria-label="getChapterTitle(sheet.bible, `${book.code}.${number}`)" @click="go(`${book.code}.${number}`)">
						{{ number }}
					</button>
				</div>
			</template>
			<div v-else class="mt-4 text-lg" :lang="sheet.bible.language" :dir="sheet.bible.direction">
				<div v-for="(part, index) in parts" :key="index" class="grid grid-cols-[repeat(auto-fill,minmax(max(8.5rem,8.5em),1fr))] gap-x-2" :class="index ? 'mt-3 border-t border-outline-gray-1 pt-3' : ''">
					<button v-for="one in part" :key="one.code" type="button" class="min-h-11 min-w-0 break-words rounded-5 px-2.5 py-1.5 text-start leading-snug text-ink-gray-9 hover:bg-surface-gray-2" @click="open(one)">
						{{ one.name }}
					</button>
				</div>
			</div>
		</Articles>
	</FormSheet>

	<!-- The Bible of the page, or the second one beside it. -->
	<FormSheet :name="isSecond ? 'second' : 'bibles'" :title="__('Bibles')">
		<ul v-if="sheet.bible" class="divide-y divide-outline-gray-1">
			<li v-for="bible in bibles" :key="bible.name" class="flex items-center gap-1">
				<button type="button" class="flex min-h-16 min-w-0 flex-1 items-center gap-3 rounded-5 py-2.5 text-start" :class="unreachable.has(bible.name) ? '' : 'hover:bg-surface-gray-2'" :disabled="unreachable.has(bible.name)" :aria-current="bible.name === current" @click="pick(bible)">
					<span class="min-w-0 flex-1">
						<span class="block break-words text-lg leading-snug" :class="unreachable.has(bible.name) ? 'text-ink-gray-6' : 'text-ink-gray-9'"><bdi>{{ bible.title }}</bdi></span>
						<span class="mt-0.5 block text-base text-ink-gray-6"><bdi>{{ getLanguageName(bible) }}</bdi>, <bdi>{{ bible.short_title }}</bdi><template v-if="unreachable.has(bible.name)">, {{ __("needs a signal") }}</template></span>
					</span>
					<span v-if="bible.name === current" class="lucide-check size-5 shrink-0 text-[var(--accent)]" aria-hidden="true" />
				</button>
				<button type="button" class="flex size-11 shrink-0 items-center justify-center rounded-full text-ink-gray-7 hover:bg-surface-gray-2" :aria-label="__('{0}: credit and license', [bible.title])" @click="openSheet('credit', { bible })">
					<span class="lucide-info size-5" aria-hidden="true" />
				</button>
			</li>
		</ul>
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
			<p v-if="needsCredit(sheet.bible)" class="mt-1 text-p-base text-ink-gray-6">{{ getCredit(sheet.bible) }}</p>
			<p class="mt-1 break-all text-p-base text-ink-gray-6">{{ getAddress(sheet.bible, sheet.passage) }}</p>
			<p v-if="needsAccount(sheet.bible)" class="mt-1 text-p-base text-ink-gray-7">{{ __("The link opens for people who sign in here.") }}</p>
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
import { useRoute, useRouter } from "vue-router";

import { isOffline } from "@/data/api";
import { type Bible, type Book, getBook, getChapter, getChapterTitle, getReference, hasStart, needsAccount } from "@/data/bible";
import { boot, listBibles } from "@/data/boot";
import { findArticles, hasChapter } from "@/data/library";
import { getLanguageName } from "@/data/mybible";
import { findPassages } from "@/data/names";
import { BOOKS, readPassage } from "@/data/passages";
import { chooseBible } from "@/data/place";
import { SIZES, scheme, text } from "@/data/settings";
import type { Titled } from "@/data/study";
import { __ } from "@/data/translate";
import Articles from "@/parts/Articles.vue";
import FormSheet from "@/parts/FormSheet.vue";
import Row from "@/parts/Row.vue";
import { getLinkWay, getWay } from "@/read";
import { copy, getAddress, getCredit, getShareText, needsCredit, share } from "@/share";
import { closeSheet, isMobile, isPhone, openSheet, sheet } from "@/ui";

const route = useRoute();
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

/* The topics and the articles of the dictionaries come in one answer and stand below everything else. They are there only
 * for what is typed now, because a better one that comes above them would move them. */
const articles = ref<InstanceType<typeof Articles>>();
const title = computed(() => {
	const work = articles.value?.work;
	if (!work) return __("Go to");
	return work.name === boot.topics?.name ? __("Topic") : __("Study");
});
const answered = ref({ question: "", found: [] as Titled[] });
let timer = 0;
watch(typed, () => {
	clearTimeout(timer);
	timer = window.setTimeout(async () => {
		const question = typed.value.trim();
		const found = await findArticles(question);
		if (question === typed.value.trim()) answered.value = { question, found };
	}, 250);
});
const titles = computed(() => (answered.value.question === typed.value.trim() ? answered.value.found : []));
const topics = computed(() => titles.value.filter((one) => one.work === boot.topics?.name));
const dictionaries = computed(() =>
	(boot.studies ?? []).flatMap((work) => {
		const found = titles.value.filter((one) => one.work === work.name);
		return found.length ? [{ work, found }] : [];
	}),
);

/** Open a passage, or show the chapters of a book. A book with one chapter opens. */
function go(passage: string): void {
	const one = getBook(sheet.bible!, passage);
	if (one) {
		typed.value = "";
		return open(one);
	}
	closeSheet();
	router.push(getLinkWay(sheet.bible!, passage, route));
}
function open(one: Book): void {
	const chapters = Object.keys(one.last_verses);
	if (chapters.length === 1) go(`${one.code}.${chapters[0]}`);
	else book.value = one;
}

/* Bibles */
const isSecond = ref(false);
const current = computed(() => (isSecond.value ? route.query.with : sheet.bible!.name));
const bibles = computed(() => listBibles().filter((bible) => !isSecond.value || bible.name !== sheet.bible!.name));
/** The Bibles whose words cannot come now. */
const unreachable = ref(new Set<string>());
watch(
	() => [sheet.open, isOffline.value] as const,
	async ([name, isCutOff]) => {
		if (name !== "bibles" && name !== "second") return;
		isSecond.value = name === "second";
		const isHere = await Promise.all(bibles.value.map((bible) => !isCutOff || hasChapter(bible, getChapter(sheet.passage))));
		unreachable.value = new Set(bibles.value.filter((_bible, place) => !isHere[place]).map((bible) => bible.name));
	},
);
/** This Bible is the one of the person from now on, or the second one, and the page stays where it is. */
function pick(bible: Bible): void {
	const isBeside = isSecond.value;
	closeSheet();
	if (isBeside) return void router.replace({ path: route.path, query: { ...route.query, with: bible.name } });
	chooseBible(bible);
	if (bible.name !== sheet.bible!.name) router.push(getWay(bible, sheet.passage, sheet.bible!, route.query));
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
