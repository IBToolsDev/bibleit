<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<!-- The help with a verse beside its chapter, from the top of the window to its foot. style.css makes room for it. -->
	<aside class="study-beside fixed inset-y-0 end-0 z-20 flex w-[var(--beside)] flex-col border-s border-outline-gray-1 bg-surface-base pt-[env(safe-area-inset-top)] print:hidden" :aria-label="__('Study')">
		<div class="flex min-h-[53px] items-center gap-2 border-b border-outline-gray-1 pe-1.5 ps-6">
			<h2 ref="heading" tabindex="-1" class="flex-1 text-xl-semibold text-ink-gray-9 !outline-none">{{ __("Study") }}</h2>
			<button type="button" class="flex size-11 shrink-0 items-center justify-center rounded-full text-ink-gray-7 hover:bg-surface-gray-2" :aria-label="__('Close')" @click="emit('close')">
				<span class="lucide-x size-5" aria-hidden="true" />
			</button>
		</div>
		<div ref="scroller" class="flex-1 overflow-y-auto overscroll-contain px-6 pb-10 pt-4">
			<StudyHelps ref="helps" :bible="bible" :passage="passage" @change="scroller!.scrollTop = 0" />
		</div>
	</aside>
</template>

<script setup lang="ts">
import { ref } from "vue";

import type { Bible } from "@/data/bible";
import { __ } from "@/data/translate";
import StudyHelps from "@/parts/StudyHelps.vue";

defineProps<{ bible: Bible; passage: string }>();
const emit = defineEmits<{ close: [] }>();
const heading = ref<HTMLElement>();
const scroller = ref<HTMLElement>();
const helps = ref<InstanceType<typeof StudyHelps>>();
defineExpose({ hasArticle: () => helps.value!.hasArticle(), focus: () => heading.value!.focus({ preventScroll: true }) });
</script>
