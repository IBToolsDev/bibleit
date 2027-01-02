<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<!-- One article of the study notes or of a dictionary, a topic with its passages, verses with the words behind them, or one
	of these words. The way back stays in view on a phone and beside a chapter. -->
	<section :data-work="work.name">
		<div class="-mx-3 flex items-start gap-0.5 bg-surface-base max-lg:sticky max-lg:top-0 lg:bg-transparent [.study-beside_&]:sticky [.study-beside_&]:top-0 [.study-beside_&]:bg-surface-base">
			<button v-if="!isAlone" type="button" class="flex size-11 shrink-0 items-center justify-center rounded-full text-ink-gray-8 hover:bg-surface-gray-2" :aria-label="__('Back')" @click="emit('back')">
				<span class="lucide-chevron-left size-6 rtl:-scale-x-100" aria-hidden="true" />
			</button>
			<h3 ref="heading" tabindex="-1" class="min-w-0 flex-1 break-words pb-2 pe-3 pt-2.5 text-xl-semibold leading-snug text-ink-gray-9 !outline-none" :class="isAlone ? 'ps-3' : ''" v-bind="readPassage(article) ? { lang: boot.lang } : { lang: 'en', dir: 'ltr' }"><span v-if="content && 'word' in content" class="quote -mt-1 block text-[1.75rem] font-normal leading-9"><bdi :lang="content.lang">{{ content.word }}</bdi></span><template v-else>{{ content && "title" in content ? content.title : title }}</template></h3>
		</div>
		<div v-if="failure" class="py-2" role="status">
			<p class="text-p-lg text-ink-gray-8">{{ failure }}</p>
			<Button size="lg" class="big mt-3" :label="__('Try again')" @click="tryAgain()" />
		</div>
		<!-- It says "Loading" for all of them. -->
		<PassageList v-else-if="!content || 'passages' in content" :bible="bible" :passages="passages" :page="30" :empty="__('Not in this translation')">
			<StudyCredit :work="work" class="mt-5" />
		</PassageList>
		<VerseWords v-else-if="Array.isArray(content)" :bible="bible" :passage="article" :verses="content" />
		<OriginalEntry v-else-if="'forms' in content" :bible="bible" :word="content">
			<StudyCredit :work="work" class="mt-5" />
			<StudyCredit v-if="content.entry && boot.words" :work="boot.words" class="mt-3" />
		</OriginalEntry>
		<WordEntry v-else-if="'word' in content" :bible="bible" :number="article" :entry="content"><StudyCredit :work="work" class="mt-5" /></WordEntry>
		<template v-else>
			<!-- eslint-disable-next-line vue/no-v-html -->
			<div class="study" lang="en" dir="ltr" v-html="dressStudy(content.html, bible)" />
			<StudyCredit :work="work" class="mt-5" />
		</template>
	</section>
</template>

<script setup lang="ts">
import { Button } from "frappe-ui";
import { computed, onMounted, ref, shallowRef, watch } from "vue";

import type { Bible } from "@/data/bible";
import { boot } from "@/data/boot";
import type { Interlinear, OriginalWord, StudiedVerse } from "@/data/interlinear";
import { loadArticle, loadOriginal, loadStudied } from "@/data/library";
import { readPassage } from "@/data/passages";
import type { Entry } from "@/data/strongs";
import { type Article, type Credited, type Topic, dressStudy } from "@/data/study";
import { __ } from "@/data/translate";
import OriginalEntry from "@/parts/OriginalEntry.vue";
import PassageList from "@/parts/PassageList.vue";
import StudyCredit from "@/parts/StudyCredit.vue";
import VerseWords from "@/parts/VerseWords.vue";
import WordEntry from "@/parts/WordEntry.vue";
import { getErrorText } from "@/ui";

/** *article* is its name, a number such as "G25", verses such as "JHN.3.16", or a word of the Hebrew or Greek text such as
 * "JHN.3.16#2". *title* stands there until the article comes with its own. One that is alone in its sheet has no way back. */
const props = defineProps<{ bible: Bible; work: Credited; article: string; title: string; isAlone?: boolean }>();
const emit = defineEmits<{ back: [] }>();

const heading = ref<HTMLElement>();
const focusHeading = () => heading.value!.focus({ preventScroll: true });
onMounted(focusHeading);

const content = shallowRef<Article | Topic | Entry | OriginalWord | StudiedVerse[]>();
const passages = computed(() => (content.value && "passages" in content.value ? content.value.passages.split(" ") : undefined));
const failure = ref("");
async function load(): Promise<void> {
	const { bible, work, article } = props;
	failure.value = "";
	try {
		if (readPassage(article)) {
			const verses = await loadStudied(bible, article);
			if (bible.name === props.bible.name) content.value = verses;
		} else if (article.includes("#")) content.value = await loadOriginal(work as Interlinear, bible, article);
		else content.value = await loadArticle<Article | Topic | Entry>(work, article);
	} catch (error) {
		failure.value = getErrorText(error);
	}
}
load();
// Beside a chapter the person can change the Bible, and then a word has another place among those of the verse.
watch(
	() => props.bible.name,
	() => {
		if (!readPassage(props.article)) return;
		content.value = undefined;
		load();
	},
);

/** The button goes away, so the focus goes back to the title. */
function tryAgain(): void {
	focusHeading();
	load();
}
</script>
