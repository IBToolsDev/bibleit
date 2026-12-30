<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<TopBar :title="group?.title ?? __('Group')" back="/today" />
	<div class="mx-auto w-full max-w-[40rem] px-6 pb-28 pt-6 lg:pb-14 lg:pt-10">
		<div v-if="!group" class="py-12 text-center" role="status">
			<template v-if="isGuest || isEnded || hasGroups">
				<Drawing name="signpost" />
				<p class="mt-5 text-xl-semibold text-ink-gray-9">{{ isGuest || isEnded ? __("Sign in to see this group") : __("You are not in this group") }}</p>
				<Button v-if="isGuest || isEnded" size="lg" variant="solid" class="big mt-4 px-5" :label="__('Sign in')" @click="openSheet('signin')" />
			</template>
			<div v-else class="is-late">
				<p class="text-p-lg text-ink-gray-7">{{ __("Waiting for the signal") }}</p>
				<Button size="lg" variant="outline" class="big mt-4 px-5" :label="__('Try again')" @click="syncPlans()" />
			</div>
		</div>
		<template v-else>
			<KeptHere class="mb-5" />
			<h2 class="quote text-balance break-words text-[2rem] leading-tight text-ink-gray-9">
				<button v-if="group.is_leader" type="button" class="min-h-11 max-w-full text-start" :aria-label="__('{0}: change the name', [group.title])" @click="open('namegroup')"><bdi>{{ group.title }}</bdi></button>
				<bdi v-else>{{ group.title }}</bdi>
			</h2>
			<p v-if="!group.is_leader" class="mt-1.5 break-words text-p-lg text-ink-gray-6">{{ getLeaders(group.leaders) }}</p>

			<section v-if="group.readings.length" class="mt-8" :aria-label="__('Reading')">
				<h3 class="text-base text-ink-gray-6">{{ __("Reading") }}</h3>
				<template v-if="line">
					<p class="quote mt-0.5 break-words text-[1.7rem] leading-tight text-ink-gray-9"><bdi>{{ getStepNames(group, place) }}</bdi></p>
					<p v-if="!group.read_together" class="mt-1 text-p-lg text-ink-gray-6">{{ __("For {0}", [getLongDay(getDay(line))]) }}</p>
				</template>
				<p v-else class="mt-1 text-p-xl text-ink-gray-9">{{ __("No reading after {0}", [getStepNames(group, group.readings.length)]) }}</p>
				<p v-if="getFinished(group, place)" class="mt-3 break-words text-p-lg text-ink-gray-9">{{ __("Finished: {0}", [getFinished(group, place)]) }}</p>
				<p v-if="getFinished(group, place - 1)" class="mt-2 break-words text-p-base text-ink-gray-6">{{ getStepNames(group, place - 1) }}: {{ getFinished(group, place - 1) }}</p>
				<div class="mt-4 flex flex-wrap gap-2.5">
					<Button v-if="line" size="lg" variant="solid" class="big px-6" :label="__('Read')" @click="read()" />
					<Button v-if="line && !group.read_together && place > group.read_before" size="lg" variant="subtle" class="big px-5" :icon-left="isDone ? 'lucide-check' : undefined" :label="__('Done')" :aria-pressed="isDone" @click="toggle()" />
					<Button v-if="line && group.is_leader && (group.read_together || isDone)" size="lg" variant="subtle" class="big px-5" :label="__('We read it together')" :disabled="isCounting" @click="count()" />
					<Button v-if="group.is_leader && place >= group.readings.length" size="lg" :variant="line ? 'subtle' : 'solid'" class="big px-5" :label="__('Next reading')" @click="open('reading')" />
				</div>
				<div role="status">
					<p v-if="counted" class="mt-2 flex min-h-11 flex-wrap items-center gap-x-3 text-lg-medium text-ink-gray-9">
						<span class="lucide-check size-5 text-[var(--accent)]" aria-hidden="true" />
						{{ __("{0}: read together", [getStepNames(group, counted.step)]) }}
						<button type="button" class="link text-lg text-ink-gray-8" @click="takeBack()">{{ __("Undo") }}</button>
					</p>
				</div>
				<button v-if="group.is_leader" type="button" class="link mt-2 text-lg text-ink-gray-8" @click="open('readings')">{{ __("All readings") }}</button>
			</section>

			<section v-if="verse" class="mt-8" :class="group.readings.length ? 'border-t border-outline-gray-1 pt-6' : ''" :aria-label="__('Memory verse')">
				<div class="flex min-h-9 items-center justify-between gap-2">
					<h3 class="text-base text-ink-gray-6">{{ __("Memory verse") }}</h3>
					<div v-if="group.verses.length > 1" class="-me-2.5 flex shrink-0">
						<button type="button" class="flex size-11 items-center justify-center rounded-full text-ink-gray-7 hover:bg-surface-gray-2 disabled:opacity-40" :aria-label="__('The verse before')" :disabled="!verseAt" @click="verseAt--"><span class="lucide-arrow-left size-5 rtl:-scale-x-100" aria-hidden="true" /></button>
						<button type="button" class="flex size-11 items-center justify-center rounded-full text-ink-gray-7 hover:bg-surface-gray-2 disabled:opacity-40" :aria-label="__('The verse after')" :disabled="verseAt === group.verses.length - 1" @click="verseAt++"><span class="lucide-arrow-right size-5 rtl:-scale-x-100" aria-hidden="true" /></button>
					</div>
				</div>
				<GroupVerse :verse="verse" />
				<div class="mt-1 flex flex-wrap items-center gap-x-6">
					<button type="button" class="link text-lg text-ink-gray-8" @click="learnIt()">{{ __("Learn") }}</button>
					<button v-if="group.is_leader" type="button" class="link text-lg text-ink-gray-8" @click="open('groupverses')">{{ __("All verses") }}</button>
				</div>
			</section>

			<!-- What the group does not use yet is a row to fill. -->
			<div v-if="group.is_leader && (isAlone || !group.readings.length || !verse)" class="mt-6">
				<Row v-if="isAlone" icon="lucide-users-round" :label="__('People')" :about="__('Send them the invitation')" @click="open('invite')" />
				<Row v-if="!group.readings.length" icon="lucide-book-open" :label="__('Reading')" :about="__('A plan, or your own readings')" @click="open('groupreading')" />
				<Row v-if="!verse" icon="lucide-brain" :label="__('Memory verse')" :about="__('One for each week')" @click="open('addverses')" />
			</div>
			<p v-else-if="!group.readings.length && !verse" class="mt-8 text-p-lg text-ink-gray-7">{{ __("The group has no reading yet.") }}</p>

			<section v-if="group.is_leader && !isAlone" class="mt-10 border-t border-outline-gray-1 pt-6" :aria-label="__('People')">
				<h3 class="text-base text-ink-gray-6">{{ __("People") }}</h3>
				<ul class="mt-1">
					<li v-for="member in group.members" :key="member.name"><Row :label="member.first_name" :value="member.is_leader ? __('Leader') : ''" @click="open('person', member.name)" /></li>
				</ul>
			</section>

			<section class="mt-10 border-t border-outline-gray-1 pt-4">
				<Switch v-if="!isAlone" :model-value="group.shows_reading" class="switch-row" size="md" :label="__('The leaders see when I finish a reading')" :description="__('Nobody in the group can see your notes.')" :disabled="isBusy" @update:model-value="(isOn: boolean) => act(() => saveShowsReading(group!, isOn))" />
				<ErrorMessage class="mb-2" :message="sheet.open ? '' : error" />
				<Row v-if="group.is_leader && !isAlone" icon="lucide-link" :label="__('Invitation')" @click="open('invite')" />
				<Row v-if="!isAlone" icon="lucide-log-out" :label="__('Leave the group')" @click="open('leavegroup')" />
				<Row v-if="group.is_leader" icon="lucide-trash-2" danger :label="__('Delete the group')" @click="open('deletegroup')" />
			</section>
		</template>
	</div>
</template>

<script setup lang="ts">
import { Button, ErrorMessage, Switch } from "frappe-ui";
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";

import { getOwnBible } from "@/data/boot";
import { getDay, getPlace, getVersePlace } from "@/data/group";
import { saveShowsReading } from "@/data/groups";
import { learn, today } from "@/data/memory";
import { isGuest } from "@/data/notes";
import { choose, getPlan, getTicks, groups, hasGroups, saveTogether, syncPlans, tick } from "@/data/plans";
import { getOpen, getPassages } from "@/data/readings";
import { isEnded } from "@/data/server";
import { __ } from "@/data/translate";
import { getFinished, getLeaders, getLongDay, getStepNames, getVerseBible, useAct } from "@/group";
import { getLearnRoute } from "@/learn";
import Drawing from "@/parts/Drawing.vue";
import GroupVerse from "@/parts/GroupVerse.vue";
import KeptHere from "@/parts/KeptHere.vue";
import Row from "@/parts/Row.vue";
import TopBar from "@/parts/TopBar.vue";
import { type SheetName, moveTo, openSheet, sheet } from "@/ui";

const props = defineProps<{ name: string }>();
const router = useRouter();
const { isBusy, error, act } = useAct();
const group = computed(() => groups.value[props.name]);
/** Nobody but the leader who made it. */
const isAlone = computed(() => group.value?.members?.length === 1);
const open = (name: SheetName, part = "") => openSheet(name, { name: props.name, part });

/* The reading of the group. Today shows where the person is. */
const place = computed(() => getPlace(group.value, today.value));
const line = computed(() => group.value.readings[place.value - 1]);
const key = computed(() => group.value.progress_key);
const openNow = computed(() => getOpen(getPlan(key.value)!.readings, place.value, getTicks(key.value)));
const isDone = computed(() => !openNow.value.length);
const passages = computed(() => getPassages(getPlan(key.value)!.readings, place.value));

function read(): void {
	choose(key.value, place.value);
	router.push(`/${getOwnBible()!.name}/${openNow.value[0] ?? passages.value[0]}`);
}
function toggle(): void {
	const ticks = passages.value.map((_passage, one) => `${place.value}.${one + 1}`);
	tick(key.value, ticks, !isDone.value);
}

/** What the leader has just counted for everyone. */
const counted = ref<{ before: number; step: number } | null>(null);
/** The button stands for the next reading at once, and a second tap would count that too. */
const isCounting = ref(false);
function count(): void {
	counted.value = { before: group.value.read_together, step: place.value };
	saveTogether(group.value, place.value);
	isCounting.value = true;
	setTimeout(() => (isCounting.value = false), 1000);
}
function takeBack(): void {
	const { before, step } = counted.value!;
	saveTogether(group.value, before, step);
	counted.value = null;
}
watch(
	() => group.value?.progress_key,
	() => (counted.value = null),
);

/* The memory verse */
const verseAt = ref(0);
const verse = computed(() => group.value?.verses[verseAt.value]);
watch(
	() => group.value && [getVersePlace(group.value.verses, today.value), group.value.verses.length].join(),
	() => (verseAt.value = Math.max(0, group.value ? getVersePlace(group.value.verses, today.value) : 0)),
	{ immediate: true },
);
/** From now on it is a verse of the person, whatever the leader changes. */
const learnIt = () => router.push(getLearnRoute(learn(getVerseBible(verse.value!)!.name, verse.value!.passage)));

watch(
	() => props.name,
	() => moveTo(0),
	{ immediate: true },
);
watch(
	() => group.value?.title,
	(title) => (document.title = `${title ?? __("Group")}, Bibleit`),
	{ immediate: true },
);
</script>
