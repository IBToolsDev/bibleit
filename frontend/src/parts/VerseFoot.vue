<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<!-- What a person can do with the verses that they tapped. -->
	<Foot ref="foot" :open="Boolean(passage)" :title="reference" :aside="boot.bibles.length > 1 ? bible.short_title : ''" @close="emit('close')">
		<ul v-if="notes.length" class="mb-1">
			<li v-for="mark in notes" :key="mark.name">
				<button type="button" class="-mx-2 flex min-h-12 w-[calc(100%+1rem)] flex-col justify-center rounded-5 px-2 py-2 text-start hover:bg-surface-gray-2" @click="openSheet('note', { bible, passage: mark.passage, name: mark.name })">
					<span class="line-clamp-3 whitespace-pre-line text-p-lg text-ink-gray-9" dir="auto">{{ getText(mark.note) }}</span>
					<span v-if="secondNotes.has(mark.name)" class="text-base text-ink-gray-6">{{ isPhone ? __("From this phone") : __("From this device") }}</span>
				</button>
			</li>
		</ul>
		<div class="-ms-1.5 flex gap-1 py-1" role="group" :aria-label="__('Highlight')">
			<button v-for="{ value, label } in colors" :key="value" type="button" class="flex size-12 items-center justify-center rounded-full" :aria-label="label" :aria-pressed="isOn(value)" @click="tapColor({ passage: shown, bible: bible.name }, value).catch(showError)">
				<span class="flex size-9 items-center justify-center rounded-full border border-outline-gray-3" :class="`is-${value}`"><span v-if="isOn(value)" class="lucide-check size-5 text-ink-gray-9" aria-hidden="true" /></span>
			</button>
		</div>
		<!-- One row. Where the words are too long for it, the second half goes below the first. -->
		<div class="-mx-2 flex flex-wrap">
			<div v-for="(half, place) in halves" :key="place" class="flex basis-auto" :style="{ flexGrow: half.length }">
				<button v-for="{ label, icon, run } in half" :key="label" type="button" class="flex min-h-14 min-w-max flex-1 flex-col items-center justify-center gap-1.5 rounded-5 py-1.5 text-[13px] text-ink-gray-8 hover:bg-surface-gray-2" @click="run()">
					<span :class="icon" class="size-5 text-ink-gray-7" aria-hidden="true" /><span class="min-w-12 whitespace-nowrap px-1 text-center">{{ label }}</span>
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
import { boot, hasOriginalWords } from "@/data/boot";
import { isColored } from "@/data/colors";
import { learn } from "@/data/memory";
import { getText } from "@/data/note";
import { findMark, marks, secondNotes, tapColor } from "@/data/notes";
import { readPassage } from "@/data/passages";
import { __ } from "@/data/translate";
import Foot from "@/parts/Foot.vue";
import KeptHere from "@/parts/KeptHere.vue";
import { getLearnRoute } from "@/learn";
import { colors, isPhone, openSheet, showError } from "@/ui";

const props = defineProps<{ bible: Bible; passage: string }>();
const emit = defineEmits<{ close: []; share: []; study: []; compare: [] }>();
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

const actions = computed(() => {
	const about = { bible: props.bible, passage: shown.value };
	return [
		{ label: __("Note"), icon: "lucide-pencil-line", run: () => openSheet("note", { ...about, name: own.value?.name ?? "" }) },
		{ label: __("Share"), icon: "lucide-share", run: () => emit("share") },
		...(boot.cross_references ? [{ label: __("Related"), icon: "lucide-link-2", run: () => openSheet("related", about) }] : []),
		...(boot.studies?.length || hasOriginalWords(props.bible, shown.value) ? [{ label: __("Study"), icon: "lucide-graduation-cap", run: () => emit("study") }] : []),
		...(boot.bibles.length > 1 ? [{ label: __("Compare"), icon: "lucide-columns-2", run: () => emit("compare") }] : []),
		{ label: __("Learn"), icon: "lucide-brain", run: () => void router.push(getLearnRoute(learn(props.bible.name, shown.value))) },
	];
});
const halves = computed(() => {
	const middle = Math.ceil(actions.value.length / 2);
	return [actions.value.slice(0, middle), actions.value.slice(middle)];
});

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
