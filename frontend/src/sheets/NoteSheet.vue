<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<FormSheet name="note" typing :title="reference">
		<div class="min-h-20">
			<component :is="editor" v-if="editor && start !== null" :key="opened" :note="note" @type="type" />
			<template v-else>
				<p v-if="start" dir="auto" class="whitespace-pre-line text-p-lg text-ink-gray-9">{{ getText(start) }}</p>
				<div v-if="hasFailed" class="py-2" role="status">
					<p class="text-p-lg text-ink-gray-7">{{ __("You cannot write now, because a part of the app did not load.") }}</p>
					<Button size="lg" variant="outline" class="big mt-3 px-5" :label="__('Try again')" @click="reload()" />
				</div>
				<p v-else class="is-late flex items-center gap-2.5 py-2 text-p-lg text-ink-gray-7" role="status"><LoadingIndicator class="size-4" />{{ __("Loading") }}</p>
			</template>
		</div>
		<p v-if="reason" class="mt-2 text-p-base text-ink-red-7" role="status">
			{{ isPhone ? __("Not saved on the server. It stays on this phone.") : __("Not saved on the server. It stays on this device.") }} {{ reason }}
		</p>
		<template #actions>
			<!-- A tap here must not take the keys away first, because the buttons would move under the thumb. -->
			<div class="note-foot" @mousedown.prevent>
				<div id="note-tools" />
				<div class="flex gap-2.5">
					<Button v-if="note" size="lg" variant="ghost" class="note-delete big px-4" :label="__('Delete')" @click="remove()" />
					<Button size="lg" variant="solid" class="big flex-1" :label="__('Done')" @click="closeSheet()" />
				</div>
			</div>
		</template>
	</FormSheet>
</template>

<script setup lang="ts">
import { Button, LoadingIndicator, toast } from "frappe-ui";
import { type Component, computed, ref, shallowRef, watch } from "vue";

import { hasPage } from "@/data/api";
import { getReference } from "@/data/bible";
import { getText } from "@/data/note";
import { closeNote, marks, openName, openNote, typeNote } from "@/data/notes";
import { readPassage } from "@/data/passages";
import { findExact } from "@/data/phone";
import { __ } from "@/data/translate";
import FormSheet from "@/parts/FormSheet.vue";
import { closeSheet, isPhone, sheet, showError } from "@/ui";

/* The editor is a file of its own. A browser that did not get it asks again only after a reload. */
const editor = shallowRef<Component>();
const hasFailed = ref(false);
async function loadEditor(): Promise<void> {
	try {
		editor.value = (await import("@/parts/NoteEditor.vue")).default;
	} catch (error) {
		console.error(error);
		hasFailed.value = true;
	}
}
async function reload(): Promise<void> {
	if (await hasPage()) window.location.reload();
	else toast.error(__("This needs a signal."));
}

const note = ref("");
/** The text when the note was opened. */
const start = ref<string | null>(null);
const reference = ref("");
const reason = computed(() => marks.value.find((mark) => mark.name === openName.value)?.reason ?? "");

let isOpen = false;
/** Each note gets a new editor, so that nobody undoes into another one. */
const opened = ref(0);
watch(
	() => sheet.open,
	async (name) => {
		if (name !== "note") return close();
		const mine = ++opened.value;
		const { bible, passage } = sheet;
		reference.value = getReference(bible!, readPassage(passage)!);
		start.value = null;
		if (!editor.value) loadEditor();
		const text = await openNote(sheet.name || null, { bible: bible!.name, passage });
		// The person was faster, and closed this sheet or opened another note.
		if (mine !== opened.value || sheet.open !== "note") return;
		note.value = start.value = text;
		isOpen = true;
	},
);

function type(text: string): void {
	// An editor with no words still holds an empty paragraph, or the signs of an empty list.
	note.value = getText(text.replace(/<\/?(?:ul|ol|li)\b[^>]*>/g, "")).trim() ? text : "";
	if (isOpen) typeNote(note.value);
}

/** Every way out of the sheet keeps the last words. */
function close(): void {
	if (!isOpen) return;
	isOpen = false;
	closeNote().catch(showError);
}

function remove(): void {
	const [text, { passage, bible }] = [note.value, { ...sheet }];
	type("");
	closeSheet();
	toast.success(__("Note deleted"), {
		action: {
			label: __("Undo"),
			onClick: async () => {
				const verses = { passage, bible: bible!.name };
				const mark = findExact(marks.value.filter((one) => !one.note), verses);
				await openNote(mark?.name ?? null, verses);
				typeNote(text);
				await closeNote();
			},
		},
	});
}
</script>
