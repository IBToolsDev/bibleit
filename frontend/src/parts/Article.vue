<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<!-- One article of the study notes or of a dictionary, or a topic with its passages. The way back stays in view on a phone and beside a chapter. -->
	<section :data-work="work.name">
		<div class="-mx-3 flex items-start gap-0.5 bg-surface-base max-lg:sticky max-lg:top-0 lg:bg-transparent [.study-beside_&]:sticky [.study-beside_&]:top-0 [.study-beside_&]:bg-surface-base">
			<button v-if="!isAlone" type="button" class="flex size-11 shrink-0 items-center justify-center rounded-full text-ink-gray-8 hover:bg-surface-gray-2" :aria-label="__('Back')" @click="emit('back')">
				<span class="lucide-chevron-left size-6 rtl:-scale-x-100" aria-hidden="true" />
			</button>
			<h3 ref="heading" tabindex="-1" class="min-w-0 flex-1 break-words pb-2 pe-3 pt-2.5 text-xl-semibold leading-snug text-ink-gray-9 !outline-none" :class="isAlone ? 'ps-3' : ''" lang="en" dir="ltr">{{ content?.title ?? title }}</h3>
		</div>
		<div v-if="failure" class="py-2" role="status">
			<p class="text-p-lg text-ink-gray-8">{{ failure }}</p>
			<Button size="lg" class="big mt-3" :label="__('Try again')" @click="tryAgain()" />
		</div>
		<template v-else-if="content && 'html' in content">
			<!-- eslint-disable-next-line vue/no-v-html -->
			<div class="study" lang="en" dir="ltr" v-html="dressStudy(content.html, bible)" />
			<StudyCredit :work="work" class="mt-5" />
		</template>
		<!-- It says "Loading" for an article too. -->
		<PassageList v-else :bible="bible" :passages="passages" :page="30" :empty="__('Not in this translation')">
			<StudyCredit :work="work" class="mt-5" />
		</PassageList>
	</section>
</template>

<script setup lang="ts">
import { Button } from "frappe-ui";
import { computed, onMounted, ref } from "vue";

import type { Bible } from "@/data/bible";
import { loadArticle } from "@/data/library";
import { type Article, type Credited, type Topic, dressStudy } from "@/data/study";
import { __ } from "@/data/translate";
import PassageList from "@/parts/PassageList.vue";
import StudyCredit from "@/parts/StudyCredit.vue";
import { getErrorText } from "@/ui";

/** *title* stands there until the article comes with its own. One that is alone in its sheet has no way back. */
const props = defineProps<{ bible: Bible; work: Credited; article: string; title: string; isAlone?: boolean }>();
const emit = defineEmits<{ back: [] }>();

const heading = ref<HTMLElement>();
const focusHeading = () => heading.value!.focus({ preventScroll: true });
onMounted(focusHeading);

const content = ref<Article | Topic>();
const passages = computed(() => (content.value && "passages" in content.value ? content.value.passages.split(" ") : undefined));
const failure = ref("");
async function load(): Promise<void> {
	failure.value = "";
	try {
		content.value = await loadArticle(props.work, props.article);
	} catch (error) {
		failure.value = getErrorText(error);
	}
}
load();

/** The button goes away, so the focus goes back to the title. */
function tryAgain(): void {
	focusHeading();
	load();
}
</script>
