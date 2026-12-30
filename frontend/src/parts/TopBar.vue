<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<header class="sticky top-0 z-10 border-b border-outline-gray-1 bg-surface-base pt-[env(safe-area-inset-top)] print:hidden">
		<div class="flex min-h-[52px] items-center px-1.5">
			<RouterLink v-if="back" :to="back" class="flex size-11 shrink-0 items-center justify-center rounded-full text-ink-gray-8 hover:bg-surface-gray-2" :aria-label="__('Back')" @click.capture="goBack">
				<span class="lucide-chevron-left size-6 rtl:-scale-x-100" aria-hidden="true" />
			</RouterLink>
			<h1 class="min-w-0 flex-1 break-words text-xl-semibold text-ink-gray-9" :class="back ? 'ps-1' : 'ps-3.5'">{{ title }}</h1>
			<slot />
			<YouButton v-if="isMobile" />
		</div>
	</header>
</template>

<script setup lang="ts">
import { useRouter } from "vue-router";

import YouButton from "@/parts/YouButton.vue";
import { isMobile } from "@/ui";

defineProps<{ title: string; back?: string }>();

/** Back leads to where the person came from. Whoever came with a link goes to the place above. */
const router = useRouter();
function goBack(event: MouseEvent): void {
	if (!window.history.state?.back) return;
	event.preventDefault();
	event.stopPropagation();
	router.back();
}
</script>
