<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<TopBar :title="__('Today')" />
	<div class="mx-auto w-full max-w-[40rem] px-6 pb-28 pt-6 lg:pb-14 lg:pt-10">
		<KeptHere v-if="running.length || verses.length || groupList.length" class="mb-6" />

		<section v-for="({ name, plan, next }, place) in cards" :key="name" class="border-b border-outline-gray-1 py-7 first-of-type:pt-0">
			<template v-if="!plan">
				<p class="text-lg text-ink-gray-8">{{ isGone(name) ? __("This plan is no longer here") : __("This plan needs a signal") }}</p>
				<button v-if="isGone(name)" type="button" class="link text-lg text-ink-gray-8" @click="stopPlan(name)">{{ __("Take it off this page") }}</button>
			</template>
			<template v-else>
				<RouterLink :to="`/plan/${name}`" class="link max-w-full text-base text-ink-gray-7"><bdi class="min-w-0 break-words">{{ getTitle(plan) }}</bdi></RouterLink>
				<template v-if="next">
					<h2 class="quote break-words text-[2rem] leading-tight text-ink-gray-9"><bdi>{{ getName(next.open[0]) }}</bdi></h2>
					<p class="mt-1.5 text-p-lg text-ink-gray-6">{{ getStepText(plan, next.step) }}</p>
					<Button size="lg" :variant="place ? 'subtle' : 'solid'" class="big mt-4 px-6" :label="__('Read')" @click="read(name, next.step, next.open[0])" />
				</template>
				<template v-else>
					<h2 class="break-words text-xl-semibold text-ink-gray-9">{{ __("You have read all of {0}.", [getTitle(plan)]) }}</h2>
					<Button size="lg" variant="subtle" class="big mt-4 px-5" :label="__('Start another plan')" @click="openSheet('startplan')" />
				</template>
			</template>
		</section>

		<GroupCard v-for="(group, place) in groupList" :key="group.name" :group="group" :is-first="!place && !cards.length" @read="(next) => read(group.progress_key, next.step, next.open[0])" />

		<section v-if="dueVerses.length" class="border-b border-outline-gray-1 py-7 first-of-type:pt-0">
			<h2 class="text-base text-ink-gray-7">{{ __("Memory verses") }}</h2>
			<ul class="mt-1.5 text-xl-medium leading-relaxed text-ink-gray-9">
				<li v-for="verse in dueVerses" :key="verse.key"><bdi>{{ getVerseName(verse) }}</bdi> <bdi class="text-base text-ink-gray-6">{{ getBibleName(verse) }}</bdi></li>
			</ul>
			<Button size="lg" variant="subtle" class="big mt-3 px-6" :label="__('Learn')" @click="router.push('/learn')" />
		</section>

		<section v-if="bible && isFree && passage" class="pt-7 first-of-type:pt-0" :aria-label="__('A short passage for today')">
			<h2 class="text-lg-medium text-ink-gray-6">{{ __("A short passage for today") }}</h2>
			<RouterLink :to="`/${bible.name}/${passage}`" class="quote mt-1 block py-0.5 text-[2rem] leading-tight text-ink-gray-9" v-bind="language"><bdi>{{ getName(passage) }}</bdi></RouterLink>
			<p v-if="words" class="quote mt-4 leading-[1.65] text-ink-gray-9 [font-size:var(--size)]" v-bind="language">{{ words }}</p>
			<p class="mt-2"><Credit :bible="bible" /></p>
		</section>

		<div class="mt-7">
			<Row icon="lucide-list-checks" :label="__('Start a plan')" @click="openSheet('startplan')" />
			<Row icon="lucide-brain" :label="verses.length ? __('Memory verses') : __('Learn a verse')" @click="verses.length ? router.push('/learn') : openSheet('learnverse')" />
			<Row icon="lucide-users-round" :label="__('Start a group')" @click="isGuest ? openSheet('signin') : openSheet('namegroup', { name: '' })" />
		</div>
	</div>
</template>

<script setup lang="ts">
import { Button } from "frappe-ui";
import { computed, onMounted, ref, watch } from "vue";
import { useRouter } from "vue-router";

import { getChapter } from "@/data/bible";
import { getOwnBible } from "@/data/boot";
import { getKeptWords, loadChapter } from "@/data/library";
import { dueVerses, getBibleName, getVerseName, verses } from "@/data/memory";
import { isGuest } from "@/data/notes";
import { choose, getGroupNext, getPassageOfToday, getPlan, groups, hasReadToday, isGone, loadOffered, loadPlan, offered, running, stopPlan } from "@/data/plans";
import { type Plan, getName as getPassageName, getPassages } from "@/data/readings";
import { __ } from "@/data/translate";
import Credit from "@/parts/Credit.vue";
import GroupCard from "@/parts/GroupCard.vue";
import KeptHere from "@/parts/KeptHere.vue";
import Row from "@/parts/Row.vue";
import TopBar from "@/parts/TopBar.vue";
import { getStepName, getTitle } from "@/plan";
import { getOwnAddress } from "@/read";
import { moveTo, openSheet } from "@/ui";

const router = useRouter();
const bible = computed(getOwnBible);
const language = computed(() => ({ lang: bible.value?.language, dir: bible.value?.direction }));
const getName = (one: string) => (bible.value ? getPassageName(bible.value, one) : one);

/** A finished plan says so on the day of its last reading. */
const cards = computed(() => running.value.filter(({ name, plan, next }) => !plan || next || hasReadToday(name)));

function getStepText(plan: Plan, step: number): string {
	const passages = getPassages(plan.readings, step);
	const name = getStepName(plan, step);
	return passages.length > 1 ? `${name}: ${passages.map(getName).join(", ")}` : name;
}

function read(plan: string, step: number, one: string): void {
	choose(plan, step);
	router.push(getOwnAddress(one));
}

const groupList = computed(() => Object.values(groups.value));

/* A person with no plan gets a few verses, when the site still offers them. */
const SHORT = "few-verses";
const passage = computed(() => {
	const plan = offered.value.some(({ name }) => name === SHORT) && getPlan(SHORT);
	return plan ? getPassageOfToday(plan) : "";
});
/** No plan and no group has a reading for this person. */
const isFree = computed(() => Boolean(bible.value) && !cards.value.length && !groupList.value.some(getGroupNext));
const words = ref("");
watch(
	() => isFree.value && passage.value && `${bible.value!.name}/${passage.value}`,
	async (asked) => {
		words.value = "";
		if (!asked) return;
		const [one, at] = [bible.value!, passage.value];
		// The whole chapter, because a tap on the name opens it.
		await loadChapter(one, getChapter(at)).catch(() => {});
		const found = await getKeptWords(one, at);
		if (asked === `${bible.value!.name}/${passage.value}`) words.value = found ?? "";
	},
	{ immediate: true },
);

document.title = `${__("Today")}, Bibleit`;
onMounted(() => {
	moveTo(0);
	loadOffered().catch(() => {});
	if (!getPlan(SHORT)) loadPlan(SHORT).catch(() => {});
});
</script>
