<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<div v-if="bible">
		<form @submit.prevent="found.length === 1 && pick(found[0])">
			<TextInput v-model="typed" size="lg" class="tall" :label="label" :placeholder="__('John 3:16')" autocomplete="off" enterkeyhint="go" />
		</form>
		<p v-if="typed.trim() && !found.length" class="mt-3 text-p-lg text-ink-gray-7" role="status">{{ fault }}</p>
		<ul class="mt-2 divide-y divide-outline-gray-1" :lang="bible.language" :dir="bible.direction">
			<li v-for="passage in shown" :key="passage">
				<button type="button" class="-mx-2 block min-h-14 w-[calc(100%+1rem)] rounded-5 px-2 py-3 text-start hover:bg-surface-gray-2" @click="pick(passage)">
					<bdi class="text-lg-medium text-ink-gray-9">{{ getName(bible, passage) }}</bdi>
					<bdi class="ms-1.5 text-base text-ink-gray-6">{{ bible.short_title }}</bdi>
					<span v-if="words[passage]" class="quote mt-0.5 line-clamp-2 text-[17px] leading-relaxed text-ink-gray-7">{{ words[passage] }}</span>
					<span v-else-if="passage in words" class="mt-0.5 block text-p-base text-ink-gray-6" :lang="boot.lang">{{ __("Not in this translation") }}</span>
				</button>
			</li>
		</ul>
		<Button v-if="!typed.trim() && limit < STARTERS.length" size="lg" class="big mt-2 w-full" :label="__('More')" @click="limit += PAGE" />
	</div>
	<p v-else class="text-p-lg text-ink-gray-7">{{ isGuest || isEnded ? __("This site has no Bible for guests yet") : __("This site has no Bible yet") }}</p>
</template>

<script setup lang="ts">
import { Button, TextInput } from "frappe-ui";
import { computed, ref, watch } from "vue";

import STARTERS from "../../../bibleit/library/memory_verses.json";
import { boot, getOwnBible } from "@/data/boot";
import { loadWords } from "@/data/library";
import { isGuest } from "@/data/notes";
import { findVerses, getName } from "@/data/readings";
import { isEnded } from "@/data/server";
import { __ } from "@/data/translate";

/* A box for a passage, and the verses that many people learn first. */
defineProps<{ label: string }>();
const emit = defineEmits<{ pick: [passage: string] }>();

const PAGE = 10;
const limit = ref(PAGE);
const typed = ref("");
const bible = computed(getOwnBible);

const found = computed(() => findVerses(typed.value, bible.value!));
const fault = computed(() => (/\p{L}.*\d/u.test(typed.value) ? __("No such passage. It has to be in one chapter.") : __("Type a passage, such as {0}", [__("John 3:16")])));
const shown = computed(() => (typed.value.trim() ? found.value : STARTERS.slice(0, limit.value)));

const words = ref<Record<string, string>>({});
// The Bible of the person can come from their account in the meantime.
watch(
	() => bible.value?.name,
	() => (words.value = {}),
);
watch(
	[shown, () => bible.value?.name],
	async ([passages, name]) => {
		if (!name) return;
		const missing = passages.filter((passage) => !(passage in words.value));
		const loaded = missing.length ? await loadWords(bible.value!, missing) : {};
		if (name === bible.value?.name) words.value = { ...loaded, ...words.value };
	},
	{ immediate: true },
);

/** Nobody can learn a verse that this Bible does not have. */
function pick(passage: string): void {
	if (words.value[passage] !== "") emit("pick", passage);
}
</script>
