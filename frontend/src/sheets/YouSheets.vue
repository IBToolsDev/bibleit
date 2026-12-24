<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<FormSheet name="you" :title="__('You')">
		<Row :icon="isPhone ? 'lucide-smartphone' : 'lucide-monitor-smartphone'" :label="deviceLabel" @click="openSheet('device')" />
		<Row icon="lucide-a-large-small" :label="__('Text settings')" @click="openSheet('text')" />
		<Row icon="lucide-circle-help" :label="__('Help')" :href="boot.manual_url" />
		<Row v-if="boot.can_add_bibles" icon="lucide-settings" :label="__('Bibles of this site')" href="/desk/bit-work" />
	</FormSheet>

	<FormSheet name="device" :title="deviceLabel">
		<p class="text-p-lg text-ink-gray-7">{{ __("A Bible that is kept here also opens with no signal.") }}</p>
		<Switch
			v-for="bible in boot.bibles"
			:key="bible.name"
			:model-value="wanted.has(bible.name)"
			class="switch-row mt-2"
			size="md"
			:label="bible.title"
			:description="getState(bible)"
			@update:model-value="(isOn: boolean) => (isOn ? keepBible(bible) : drop(bible))"
		/>
		<div class="mt-2 border-t border-outline-gray-1 pt-2">
			<Row icon="lucide-trash-2" danger :label="__('Erase all')" @click="openSheet('erase')" />
		</div>
	</FormSheet>

	<FormSheet name="erase" :title="__('Erase all')">
		<p class="text-p-lg text-ink-gray-8">
			{{ isPhone ? __("This erases the kept Bibles, the settings and your place on this phone.") : __("This erases the kept Bibles, the settings and your place on this device.") }}
		</p>
		<p class="mt-3 text-p-base text-ink-gray-7">{{ __("It cannot clear the history of the browser.") }}</p>
		<template #actions>
			<Button size="lg" variant="solid" theme="red" class="big w-full" :label="__('Erase all')" @click="eraseAll()" />
		</template>
	</FormSheet>
</template>

<script setup lang="ts">
import { Button, Switch } from "frappe-ui";
import { computed } from "vue";

import type { Bible } from "@/data/bible";
import { boot } from "@/data/boot";
import { eraseAll } from "@/data/erase";
import { deleteBible, hasBook, isLoading, loadWanted, wanted } from "@/data/library";
import { __ } from "@/data/translate";
import FormSheet from "@/parts/FormSheet.vue";
import Row from "@/parts/Row.vue";
import { isPhone, openSheet, showError } from "@/ui";

const deviceLabel = computed(() => (isPhone.value ? __("On this phone") : __("On this device")));

function getState(bible: Bible): string {
	const count = bible.books.filter((book) => hasBook(bible, book.code)).length;
	if (!wanted.has(bible.name)) return __("About 2 MB");
	if (count === bible.books.length) return __("The whole Bible is here");
	const progress = __("{0} of {1} books", [count, bible.books.length]);
	return isLoading.value ? progress : __("{0}. It goes on when there is a signal.", [progress]);
}

function keepBible(bible: Bible): void {
	wanted.add(bible.name);
	loadWanted().catch(() => {});
}

function drop(bible: Bible): void {
	deleteBible(bible.name).catch(showError);
}
</script>
