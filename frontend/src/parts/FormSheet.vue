<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<!-- A sheet from below on a phone, a dialog on a wide screen. The buttons always stay in view. -->
	<BottomSheet v-if="isMobile" :open="open" :title="title" @update:open="(value: boolean) => !value && closeSheet()">
		<div class="px-5 pt-1" :class="$slots.actions ? 'pb-4' : 'pb-[max(1.75rem,env(safe-area-inset-bottom))]'"><slot /></div>
		<div
			v-if="$slots.actions"
			class="sticky bottom-0 z-10 border-t border-outline-gray-1 bg-surface-base px-5 pb-[max(1rem,env(safe-area-inset-bottom))] pt-3"
		>
			<slot name="actions" />
		</div>
	</BottomSheet>
	<Dialog v-else :open="open" :title="title" size="lg" @update:open="(value: boolean) => !value && closeSheet()">
		<slot />
		<template v-if="$slots.actions" #actions>
			<div class="w-full"><slot name="actions" /></div>
		</template>
	</Dialog>
</template>

<script setup lang="ts">
import { BottomSheet, Dialog } from "frappe-ui";
import { computed } from "vue";

import { closeSheet, isMobile, sheet, type SheetName } from "@/ui";

const props = defineProps<{ name: SheetName; title: string }>();
const open = computed(() => sheet.open === props.name);
</script>
