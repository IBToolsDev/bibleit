<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<header class="sticky top-0 z-10 border-b border-outline-gray-1 bg-surface-base pt-[env(safe-area-inset-top)] print:hidden">
		<div class="flex min-h-[52px] items-center gap-0.5 px-1.5">
			<button type="button" class="flex size-11 shrink-0 items-center justify-center rounded-full text-ink-gray-8 hover:bg-surface-gray-2" :aria-label="__('Back')" @click="goBack()">
				<span class="lucide-chevron-left size-6 rtl:-scale-x-100" aria-hidden="true" />
			</button>
			<h1 class="flex-1 px-1 text-xl-semibold text-ink-gray-9">{{ __("Search") }}</h1>
		</div>
	</header>

	<div v-if="bible" class="mx-auto w-full max-w-[40rem] px-6 pb-14 pt-6">
		<form role="search" @submit.prevent="ask()">
			<TextInput v-model="typed" size="lg" class="tall" type="search" :label="__('Words in the {0}', [bible.short_title])" autocomplete="off" enterkeyhint="search" />
		</form>

		<div v-if="seen.topics.length && !failure" class="mt-4" lang="en" dir="ltr">
			<Row v-for="{ article, title } in seen.topics" :key="article" icon="lucide-tag" :label="title" @click="openSheet('topic', { bible, name: article, words: title })">
				<span class="text-base text-ink-gray-6" :lang="boot.lang">{{ __("Topic") }}</span>
			</Row>
		</div>
		<div v-if="failure" class="mt-6" role="status">
			<Drawing v-if="needsSignal" name="cloud" class="mb-4 [&_svg]:!ms-0" />
			<p class="text-p-xl text-ink-gray-9">{{ failure }}</p>
			<div class="mt-3 flex flex-wrap items-center gap-x-5">
				<Button size="lg" variant="outline" class="big px-5" :label="__('Try again')" @click="run()" />
				<button v-if="needsSignal" type="button" class="link text-lg text-ink-gray-8" @click="openSheet('device')">{{ isPhone ? __("On this phone") : __("On this device") }}</button>
			</div>
		</div>
		<p v-else-if="isSearching" class="is-late mt-6 flex items-center gap-2.5 text-p-lg text-ink-gray-7" role="status"><LoadingIndicator class="size-4" />{{ __("Searching") }}</p>
		<div v-else-if="seen.found && !seen.found.counts.all" class="mt-10 text-center" role="status">
			<Drawing name="search" />
			<p class="mt-4 text-p-xl text-ink-gray-9">{{ __("No verse in the {0} has these words", [bible.short_title]) }}</p>
		</div>
		<template v-else-if="seen.found">
			<TabButtons v-if="hasSeveralWords" :model-value="seen.found.together ? 'together' : 'all'" class="segments mt-4 w-full" size="md" fluid :options="ways" :aria-label="__('How the words stand')" @update:model-value="(way: unknown) => run({ together: way === 'together' })" />
			<p v-else class="mt-5 text-lg text-ink-gray-7" role="status">{{ seen.found.counts.all === 1 ? __("1 verse") : __("{0} verses", [format(seen.found.counts.all)]) }}</p>
			<details v-if="seen.found.books.length > 1" class="mt-3" :open="Boolean(seen.book)">
				<summary class="flex min-h-11 cursor-pointer list-none items-center gap-1.5 text-lg text-ink-gray-8">
					<span class="lucide-chevron-down size-4 text-ink-gray-6" aria-hidden="true" /><bdi>{{ seen.book ? getBook(bible, seen.book)!.name : __("Books") }}</bdi>
				</summary>
				<div class="flex flex-wrap gap-2 pb-2 pt-1">
					<button v-for="[code, count] in seen.found.books" :key="code" type="button" class="inline-flex min-h-11 items-center gap-2 rounded-full px-4 py-1.5 text-lg" :class="seen.book === code ? 'bg-surface-gray-10 text-ink-base' : 'bg-surface-gray-2 text-ink-gray-8 hover:bg-surface-gray-3'" :aria-pressed="seen.book === code" @click="run({ together: seen.found.together, book: seen.book === code ? '' : code })">
						<bdi>{{ getBook(bible, code)!.name }}</bdi><span class="tabular-nums">{{ format(count) }}</span>
					</button>
				</div>
			</details>
			<p class="mt-1"><Credit :bible="bible" long /></p>
			<ol ref="list" class="divide-y divide-outline-gray-1 border-y border-outline-gray-1" @keydown.enter="$event.repeat && $event.preventDefault()">
				<li v-for="[passage, words] in seen.verses" :key="passage">
					<RouterLink :to="`/${bible.name}/${passage}`" class="block py-4 hover:bg-surface-gray-2" :lang="bible.language" :dir="bible.direction">
						<span class="text-lg-medium text-ink-gray-9">{{ getReference(bible, readPassage(passage)!) }}</span>
						<span class="quote mt-1 block text-[18px] leading-relaxed text-ink-gray-8"><template v-for="(piece, index) in getPieces(getQuote(words), seen.question, seen.found.together)" :key="index"><mark v-if="piece.isHit">{{ piece.text }}</mark><template v-else>{{ piece.text }}</template></template></span>
					</RouterLink>
				</li>
			</ol>
			<Button v-if="seen.verses.length < total" size="lg" class="big mt-4 w-full" :label="__('More')" :loading="isLoadingMore" @click="loadMore()" />
		</template>
	</div>
</template>

<script lang="ts">
/** The last search. Back returns to it, with the same verses at the same place. */
const seen = reactive({ key: "", question: "", book: "", topics: [] as Titled[], found: null as Found | null, verses: [] as Found["verses"], top: 0 });
</script>

<script setup lang="ts">
import { Button, LoadingIndicator, TabButtons, TextInput } from "frappe-ui";
import { computed, nextTick, reactive, ref, watch } from "vue";
import { onBeforeRouteLeave, useRoute, useRouter } from "vue-router";

import { ApiError } from "@/data/api";
import { getBook, getReference } from "@/data/bible";
import { boot, getOwnBible } from "@/data/boot";
import { findArticles, searchLibrary } from "@/data/library";
import { readPassage } from "@/data/passages";
import { type Found, fold, getPieces } from "@/data/search";
import { type Titled, findWhole } from "@/data/study";
import { __ } from "@/data/translate";
import { getQuote } from "@/data/words";
import Credit from "@/parts/Credit.vue";
import Drawing from "@/parts/Drawing.vue";
import Row from "@/parts/Row.vue";
import { isPhone, moveTo, openSheet } from "@/ui";

const route = useRoute();
const router = useRouter();
const bible = computed(getOwnBible);
const question = computed(() => String(route.query.q ?? "").trim());
const typed = ref("");

const isSearching = ref(false);
const isLoadingMore = ref(false);
const list = ref<HTMLElement>();
const failure = ref("");
const needsSignal = ref(false);

const format = (count: number) => count.toLocaleString(boot.lang);
const hasSeveralWords = computed(() => fold(seen.question).includes(" "));
const ways = computed(() => [
	{ value: "together", label: __("These words together: {0}", [format(seen.found!.counts.together)]) },
	{ value: "all", label: __("All these words: {0}", [format(seen.found!.counts.all)]) },
]);
const total = computed(() => {
	const { found, book } = seen;
	return found!.books.reduce((sum, [code, count]) => sum + (!book || code === book ? count : 0), 0);
});

/** Search anew, or show the same search in another way or in one book. */
async function run({ together, book = "" }: { together?: boolean; book?: string } = {}): Promise<void> {
	failure.value = "";
	if (!bible.value || !question.value) return;
	const key = `${bible.value.name}/${question.value}`;
	if (seen.key !== key) Object.assign(seen, { found: null, topics: [] });
	isSearching.value = !seen.found;
	Object.assign(seen, { key, question: question.value });
	const coming = seen.found ? seen.topics : findTopics(question.value);
	try {
		const found = await searchLibrary(bible.value, question.value, { together, book });
		// They stand above the verses, so they come together with these. The verses do not wait long for them.
		const topics = await Promise.race([coming, new Promise<Titled[]>((done) => setTimeout(done, 500, []))]);
		if (seen.key === key) Object.assign(seen, { topics, found, book, verses: found.verses });
	} catch (error) {
		if (seen.key === key) showFailure(error);
	} finally {
		if (seen.key === key) isSearching.value = false;
	}
}

/** Up to 3 topics whose name begins with these words. "sin" finds no "Single", because there is "Sin". But "parable"
 * finds "Parables". Three letters would find too much in this way. */
async function findTopics(words: string): Promise<Titled[]> {
	const topics = (await findArticles(words)).filter((one) => one.work === boot.topics?.name);
	const whole = findWhole(topics, words);
	return (whole.length || words.length < 4 ? whole : topics).slice(0, 3);
}

async function loadMore(): Promise<void> {
	isLoadingMore.value = true;
	const { key, book, found, verses } = seen;
	try {
		const more = await searchLibrary(bible.value!, seen.question, { together: found!.together, book, offset: verses.length });
		if (seen.found !== found || seen.key !== key) return;
		seen.verses = [...verses, ...more.verses];

		// The button loses the focus while it waits, so the first new verse gets it, unless the person is elsewhere by now.
		// An Enter that is still held down from "More" does not open that verse.
		await nextTick();
		if (document.activeElement === document.body) list.value?.querySelectorAll("a")[verses.length]?.focus({ preventScroll: true });
	} catch (error) {
		showFailure(error);
	} finally {
		isLoadingMore.value = false;
	}
}

function showFailure(error: unknown): void {
	const status = error instanceof ApiError ? error.status : -1;
	needsSignal.value = status === 0;
	if (status === 429) failure.value = __("Too many searches. Try again in a minute");
	else if (status === 0) failure.value = isPhone.value ? __("Searching needs a signal, or keep this Bible on the phone") : __("Searching needs a signal, or keep this Bible on the device");
	else failure.value = __("Something went wrong. Please try again.");
}

function ask(): void {
	const words = typed.value.trim();
	if (words && words !== question.value) return void router.replace({ path: "/search", query: { q: words } });
	// The topics of a second search could come after the verses of the first one, and push these away.
	if (words && !isSearching.value) run();
}
function goBack(): void {
	if (window.history.state?.back) router.back();
	else router.push("/");
}

watch(
	question,
	async () => {
		typed.value = question.value;
		document.title = question.value ? `${question.value}, ${__("Search")}` : __("Search");
		const isBack = seen.found && seen.key === `${bible.value?.name}/${question.value}`;
		if (!isBack) {
			moveTo(0);
			return run();
		}
		await nextTick();
		moveTo(seen.top);
	},
	{ immediate: true },
);
// The Bible of the person can come from their account in the meantime.
watch(
	() => bible.value?.name,
	() => run(),
);
onBeforeRouteLeave(() => void (seen.top = window.scrollY));
</script>

<style scoped>
mark {
	border-radius: 2px;
	background: var(--found);
	color: inherit;
}
</style>
