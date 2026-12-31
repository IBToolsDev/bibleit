<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<!-- What stands at the foot of Read: a verse or a footnote. The words above it stay in reach. -->
	<Transition name="foot">
		<section
			v-if="open"
			ref="box"
			role="dialog"
			tabindex="-1"
			:aria-label="title"
			class="fixed inset-x-0 bottom-0 end-[var(--beside,0px)] z-30 mx-auto max-h-[60dvh] max-w-[40rem] overflow-y-auto rounded-t-8 border border-b-0 border-outline-gray-2 bg-surface-elevation-2 pb-[max(0.75rem,env(safe-area-inset-bottom))] shadow-2xl !outline-none lg:bottom-[calc(1.25rem+var(--player,0px))] lg:start-60 lg:rounded-8 lg:border-b print:hidden"
		>
			<div class="flex items-center gap-2 pe-2 ps-5 pt-2">
				<h2 class="flex-1 text-xl-semibold text-ink-gray-9"><bdi>{{ title }}</bdi> <bdi v-if="aside" class="ms-1.5 text-base text-ink-gray-6">{{ aside }}</bdi></h2>
				<button
					type="button"
					class="flex size-11 shrink-0 items-center justify-center rounded-full text-ink-gray-7 hover:bg-surface-gray-2"
					:aria-label="__('Close')"
					@click="emit('close')"
				>
					<span class="lucide-x size-5" aria-hidden="true" />
				</button>
			</div>
			<div class="px-5 pb-1"><slot /></div>
		</section>
	</Transition>
</template>

<script setup lang="ts">
import { onUnmounted, ref, watch } from "vue";

import { sheet } from "@/ui";

const props = defineProps<{ open: boolean; title: string; aside?: string }>();
const emit = defineEmits<{ close: [] }>();
const box = ref<HTMLElement>();
defineExpose({ box });

/* Whoever works with the keyboard comes into the foot at once, and goes back to the same place in the words. */
let from: HTMLElement | null = null;
watch(
	() => props.open,
	() => {
		if (!props.open) return from?.focus({ preventScroll: true });
		from = document.querySelector<HTMLElement>(".scripture :focus-visible");
		if (from) box.value?.focus({ preventScroll: true });
	},
	{ flush: "post" },
);
const onKey = (event: KeyboardEvent) => {
	// An open sheet closes first.
	if (event.key === "Escape" && props.open && !sheet.open) emit("close");
};
window.addEventListener("keydown", onKey, true);
onUnmounted(() => window.removeEventListener("keydown", onKey, true));
</script>

<style>
.foot-enter-active,
.foot-leave-active {
	transition: transform 0.22s cubic-bezier(0.2, 0.7, 0.2, 1);
}
.foot-enter-from,
.foot-leave-to {
	transform: translateY(100%);
}
</style>
