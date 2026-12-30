<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<!-- What a person can do with the verses that they tapped. -->
	<Foot ref="foot" :open="Boolean(passage)" :title="reference" @close="emit('close')">
		<ul v-if="notes.length" class="mb-1">
			<li v-for="mark in notes" :key="mark.name">
				<button type="button" class="-mx-2 flex min-h-12 w-[calc(100%+1rem)] flex-col justify-center rounded-5 px-2 py-2 text-start hover:bg-surface-gray-2" @click="openSheet('note', { bible, passage: mark.passage, name: mark.name })">
					<span class="line-clamp-3 whitespace-pre-line text-p-lg text-ink-gray-9" dir="auto">{{ getText(mark.note) }}</span>
					<span v-if="secondNotes.has(mark.name)" class="text-base text-ink-gray-6">{{ isPhone ? __("From this phone") : __("From this device") }}</span>
				</button>
			</li>
		</ul>
		<div class="flex flex-wrap items-center justify-between gap-x-1 py-1">
			<div class="-ms-1.5 flex flex-wrap min-[360px]:gap-1" role="group" :aria-label="__('Highlight')">
				<button v-for="{ value, label } in colors" :key="value" type="button" class="flex size-12 items-center max-[359px]:w-11 justify-center rounded-full" :aria-label="label" :aria-pressed="isOn(value)" @click="tapColor({ passage: shown, bible: bible.name }, value).catch(showError)">
					<span class="flex size-9 items-center justify-center rounded-full border border-outline-gray-3" :class="`is-${value}`"><span v-if="isOn(value)" class="lucide-check size-5 text-ink-gray-9" aria-hidden="true" /></span>
				</button>
			</div>
			<div class="-mx-2 flex grow flex-wrap justify-around sm:grow-0">
				<button type="button" class="flex min-h-14 min-w-14 min-[360px]:min-w-16 flex-col items-center justify-center gap-1.5 rounded-5 px-2 py-1.5 text-[13px] text-ink-gray-8 hover:bg-surface-gray-2" @click="openSheet('note', { bible, passage: shown, name: own?.name ?? '' })">
					<span class="lucide-pencil-line size-5 text-ink-gray-7" aria-hidden="true" />{{ __("Note") }}
				</button>
				<button v-if="boot.cross_references" type="button" class="flex min-h-14 min-w-14 min-[360px]:min-w-16 flex-col items-center justify-center gap-1.5 rounded-5 px-2 py-1.5 text-[13px] text-ink-gray-8 hover:bg-surface-gray-2" @click="openSheet('related', { bible, passage: shown })">
					<span class="lucide-link-2 size-5 text-ink-gray-7" aria-hidden="true" />{{ __("Related") }}
				</button>
				<button type="button" class="flex min-h-14 min-w-14 min-[360px]:min-w-16 flex-col items-center justify-center gap-1.5 rounded-5 px-2 py-1.5 text-[13px] text-ink-gray-8 hover:bg-surface-gray-2" @click="emit('share')">
					<span class="lucide-share size-5 text-ink-gray-7" aria-hidden="true" />{{ __("Share") }}
				</button>
				<button type="button" class="flex min-h-14 min-w-14 min-[360px]:min-w-16 flex-col items-center justify-center gap-1.5 rounded-5 px-2 py-1.5 text-[13px] text-ink-gray-8 hover:bg-surface-gray-2" @click="router.push(getLearnRoute(learn(bible.name, shown)))">
					<span class="lucide-brain size-5 text-ink-gray-7" aria-hidden="true" />{{ __("Learn") }}
				</button>
			</div>
		</div>
		<KeptHere v-if="marks.length" class="mt-1 border-t border-outline-gray-1 pt-1" />
	</Foot>
</template>

<script setup lang="ts">
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";

import { type Bible, getChapter, getReference } from "@/data/bible";
import { boot } from "@/data/boot";
import { isColored } from "@/data/colors";
import { learn } from "@/data/memory";
import { getText } from "@/data/note";
import { findMark, marks, secondNotes, tapColor } from "@/data/notes";
import { readPassage } from "@/data/passages";
import Foot from "@/parts/Foot.vue";
import KeptHere from "@/parts/KeptHere.vue";
import { getLearnRoute } from "@/learn";
import { colors, isPhone, openSheet, showError } from "@/ui";

const props = defineProps<{ bible: Bible; passage: string }>();
const emit = defineEmits<{ close: []; share: [] }>();
const router = useRouter();
const foot = ref<InstanceType<typeof Foot>>();
defineExpose({ getBox: () => foot.value?.box });

/* The words stay while the foot slides away. */
const shown = ref("");
watch(
	() => props.passage,
	(passage) => passage && (shown.value = passage),
	{ immediate: true },
);
const reference = computed(() => (shown.value ? getReference(props.bible, readPassage(shown.value)!) : ""));
const own = computed(() => findMark({ passage: shown.value, bible: props.bible.name }));
/** As the page shows it: the color can come from a highlight on more verses, or on fewer. */
const isOn = (color: string) => Boolean(shown.value) && isColored(marks.value, shown.value, color);

/** The notes on any of these verses. */
const notes = computed(() => {
	const here = readPassage(shown.value);
	if (!here) return [];
	return marks.value.filter(({ note, passage }) => {
		const { verse, lastVerse } = readPassage(passage)!;
		return note && getChapter(passage) === getChapter(shown.value) && lastVerse! >= here.verse! && verse! <= here.lastVerse!;
	});
});
</script>
