<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<FormSheet name="note" typing :title="reference">
		<Textarea id="note-box" :model-value="note" size="lg" class="note-box" :rows="isMobile ? 5 : 9" :aria-label="__('Note')" :placeholder="__('Your own words')" dir="auto" @update:model-value="(text: string) => type(text)" />
		<p v-if="reason" class="mt-2 text-p-base text-ink-red-7" role="status">
			{{ isPhone ? __("Not saved on the server. It stays on this phone.") : __("Not saved on the server. It stays on this device.") }} {{ reason }}
		</p>
		<template #actions>
			<div class="flex gap-2.5">
				<Button v-if="note" size="lg" variant="ghost" class="big px-4" :label="__('Delete')" @click="remove()" />
				<Button size="lg" variant="solid" class="big flex-1" :label="__('Done')" @click="closeSheet()" />
			</div>
		</template>
	</FormSheet>
</template>

<script setup lang="ts">
import { Button, Textarea, toast } from "frappe-ui";
import { computed, ref, watch } from "vue";

import { getReference } from "@/data/bible";
import { closeNote, marks, openNote, typeNote } from "@/data/notes";
import { readPassage } from "@/data/passages";
import { __ } from "@/data/translate";
import FormSheet from "@/parts/FormSheet.vue";
import { closeSheet, isMobile, isPhone, sheet, showError } from "@/ui";

const note = ref("");
const reference = ref("");
const reason = computed(() => marks.value.find((mark) => mark.name === sheet.name)?.reason ?? "");

let isOpen = false;
watch(
	() => sheet.open,
	async (name) => {
		if (name !== "note") return close();
		const { bible, passage } = sheet;
		reference.value = getReference(bible!, readPassage(passage)!);
		note.value = "";
		note.value = await openNote(sheet.name || null, { bible: bible!.name, passage });
		isOpen = true;
		// An empty note wants words at once. Over one that is there, the keys would cover what a person wants to read.
		if (!note.value) requestAnimationFrame(() => document.getElementById("note-box")?.focus());
	},
);

function type(text: string): void {
	note.value = text;
	if (isOpen) typeNote(text);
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
