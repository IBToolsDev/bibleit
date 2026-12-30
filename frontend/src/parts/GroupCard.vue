<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<section class="border-b border-outline-gray-1 py-7 first-of-type:pt-0">
		<RouterLink :to="`/group/${group.name}`" class="-mt-2 flex min-h-11 items-center justify-between gap-3 text-xl-semibold text-ink-gray-9">
			<bdi class="min-w-0 break-words">{{ group.title }}</bdi><span class="lucide-chevron-right size-5 shrink-0 text-ink-gray-6 rtl:-scale-x-100" aria-hidden="true" />
		</RouterLink>
		<template v-if="next">
			<h2 class="quote mt-1 break-words text-[1.7rem] leading-tight text-ink-gray-9"><bdi>{{ getNames(next.open) }}</bdi></h2>
			<p v-if="isBehind" class="mt-1 text-p-lg text-ink-gray-6">{{ __("The group is at {0}", [getStepNames(group, place)]) }}</p>
			<p v-else-if="!group.read_together" class="mt-1 text-p-lg text-ink-gray-6">{{ __("For {0}", [getLongDay(getDay(group.readings[next.step - 1]))]) }}</p>
		</template>
		<p v-else-if="group.readings.length" class="mt-1 text-p-lg text-ink-gray-7">{{ __("No reading after {0}", [getStepNames(group, group.readings.length)]) }}</p>
		<p v-if="getFinished(group, next?.step ?? place)" class="mt-1.5 break-words text-p-lg text-ink-gray-8">{{ __("Finished: {0}", [getFinished(group, next?.step ?? place)]) }}</p>
		<Button v-if="next" size="lg" :variant="isFirst ? 'solid' : 'subtle'" class="big mt-4 px-6" :label="__('Read')" @click="emit('read', next)" />
		<div v-if="verse" class="mt-3 flex flex-wrap items-center justify-between gap-x-3">
			<span class="min-w-0 break-words text-p-lg text-ink-gray-7">{{ __("Memory verse: {0}", [getVerseName(verse)]) }}</span>
			<button type="button" class="link text-lg text-ink-gray-8" @click="router.push(getLearnRoute(learn(getVerseBible(verse!)!.name, verse!.passage)))">{{ __("Learn") }}</button>
		</div>
	</section>
</template>

<script setup lang="ts">
import { Button } from "frappe-ui";
import { computed } from "vue";
import { useRouter } from "vue-router";

import { type Group, getDay, getPlace, getVersePlace } from "@/data/group";
import { learn, today } from "@/data/memory";
import { getGroupNext } from "@/data/plans";
import type { Reading } from "@/data/readings";
import { __ } from "@/data/translate";
import { getFinished, getLongDay, getNames, getStepNames, getVerseBible, getVerseName } from "@/group";
import { getLearnRoute } from "@/learn";

/** A group in Today: where the person is in its reading, and its memory verse. */
const props = defineProps<{ group: Group; isFirst: boolean }>();
const emit = defineEmits<{ read: [reading: Reading] }>();
const router = useRouter();

const next = computed(() => getGroupNext(props.group));
const place = computed(() => getPlace(props.group, today.value));
/** Not when the list is over, because then the group is at no reading. */
const isBehind = computed(() => !props.group.read_together && place.value <= props.group.readings.length && next.value!.step < place.value);
const verse = computed(() => props.group.verses[getVersePlace(props.group.verses, today.value)]);
</script>
