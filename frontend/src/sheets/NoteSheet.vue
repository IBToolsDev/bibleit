<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<FormSheet name="note" typing :title="reference">
		<div class="min-h-20"><NoteEditor v-if="start !== null" :note="start" @type="type" /></div>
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
import { Button, toast } from "frappe-ui";
import { computed, defineAsyncComponent, ref, watch } from "vue";

import { getReference } from "@/data/bible";
import { getText } from "@/data/note";
import { closeNote, marks, openNote, typeNote } from "@/data/notes";
import { readPassage } from "@/data/passages";
import { __ } from "@/data/translate";
import FormSheet from "@/parts/FormSheet.vue";
import { closeSheet, isPhone, sheet, showError } from "@/ui";

const NoteEditor = defineAsyncComponent({
	loader: () => import("@/parts/NoteEditor.vue"),
	onError(error, _retry, fail) {
		showError(error);
		fail();
	},
});

const note = ref("");
/** What the editor starts with. Each note gets a new editor, so that nobody undoes into another one. */
const start = ref<string | null>(null);
const reference = ref("");
const reason = computed(() => marks.value.find((mark) => mark.name === sheet.name)?.reason ?? "");

let isOpen = false;
watch(
	() => sheet.open,
	async (name) => {
		if (name !== "note") return close();
		const { bible, passage } = sheet;
		reference.value = getReference(bible!, readPassage(passage)!);
		start.value = null;
		note.value = start.value = await openNote(sheet.name || null, { bible: bible!.name, passage });
		isOpen = true;
	},
);

function type(text: string): void {
	// An editor with no words still holds an empty paragraph.
	note.value = getText(text).trim() ? text : "";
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
				const mark = marks.value.find((one) => one.passage === passage && one.bible === bible!.name && !one.note);
				await openNote(mark?.name ?? null, { passage, bible: bible!.name });
				typeNote(text);
				await closeNote();
			},
		},
	});
}
</script>
