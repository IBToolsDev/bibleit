<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<FormSheet name="learnverse" typing :title="__('Learn a verse')"><AddVerse :label="__('Passage')" @pick="begin" /></FormSheet>

	<FormSheet name="verse" :title="verse ? getVerseName(verse) : ''">
		<template v-if="verse">
			<div v-if="bible" :lang="bible.language" :dir="bible.direction">
				<p v-if="words" class="quote text-[19px] leading-relaxed text-ink-gray-9">{{ words }}</p>
				<p v-else-if="words === ''" class="text-p-lg text-ink-gray-6" :lang="boot.lang">{{ __("Not in this translation") }}</p>
				<Credit :bible="bible" />
			</div>
			<p class="text-p-lg text-ink-gray-7">{{ __("Comes {0}", [getDayText(verse.comes)]) }}</p>
			<p v-if="verse.reason" class="mt-2 text-p-lg text-ink-red-7">{{ __("This is not saved on the server: {0}", [verse.reason]) }}</p>
		</template>
		<template #actions>
			<div class="grid grid-cols-2 gap-2.5">
				<Button size="lg" variant="outline" class="big" :label="__('Remove')" @click="remove()" />
				<Button size="lg" variant="solid" class="big" :label="__('Learn')" @click="open(sheet.name)" />
			</div>
		</template>
	</FormSheet>
</template>

<script setup lang="ts">
import { Button, toast } from "frappe-ui";
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";

import { boot, getOwnBible } from "@/data/boot";
import { loadWords } from "@/data/library";
import { type Verse, getBible, getVerse, getVerseName, learn, setRemoved } from "@/data/memory";
import { __ } from "@/data/translate";
import { getDayText, getLearnRoute, openings } from "@/learn";
import AddVerse from "@/parts/AddVerse.vue";
import Credit from "@/parts/Credit.vue";
import FormSheet from "@/parts/FormSheet.vue";
import { closeSheet, moveTo, sheet } from "@/ui";

const router = useRouter();
/** It stays while the sheet slides away after Remove. */
const verse = ref<Verse>();
watch(
	() => getVerse(sheet.name),
	(found) => found && (verse.value = found),
	{ immediate: true },
);
const bible = computed(() => verse.value && getBible(verse.value));

/** Nothing until an answer came. */
const words = ref<string>();
watch(
	() => sheet.open === "verse" && verse.value?.key,
	async (key) => {
		words.value = undefined;
		if (!key || !bible.value) return;
		const { passage } = verse.value!;
		const loaded = await loadWords(bible.value, [passage]);
		if (key === sheet.name) words.value = loaded[passage];
	},
);

function open(key: string): void {
	closeSheet();
	router.push(getLearnRoute(key));
	// The list of all verses is further down on the same page.
	openings.value++;
	moveTo(0);
}
const begin = (passage: string) => open(learn(getOwnBible()!.name, passage));

function remove(): void {
	const key = sheet.name;
	setRemoved(key, true);
	closeSheet();
	toast.success(__("The verse is removed"), { action: { label: __("Undo"), onClick: () => setRemoved(key, false) } });
}
</script>
