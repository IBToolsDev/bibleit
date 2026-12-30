<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<component
		:is="href ? 'a' : 'button'"
		:href="href"
		:type="href ? undefined : 'button'"
		class="-mx-3 flex min-h-14 w-[calc(100%+1.5rem)] items-center gap-3.5 rounded-5 px-3 py-2.5 text-start hover:bg-surface-gray-2"
	>
		<span v-if="icon" :class="icon" class="size-5 shrink-0 text-ink-gray-6" aria-hidden="true" />
		<span class="min-w-0 flex-1">
			<span class="block break-words text-lg leading-snug" :class="danger ? 'text-ink-red-7' : 'text-ink-gray-9'"><bdi>{{ label }}</bdi> <bdi v-if="aside" class="text-base text-ink-gray-6">{{ aside }}</bdi></span>
			<span v-if="about" class="mt-0.5 block break-words text-p-base text-ink-gray-6"><bdi>{{ about }}</bdi></span>
		</span>
		<span v-if="value" class="max-w-[45%] text-end text-base text-ink-gray-6">{{ value }}</span>
		<slot />
	</component>
</template>

<script setup lang="ts">
defineProps<{ label: string; aside?: string; icon?: string; about?: string; value?: string; href?: string; danger?: boolean }>();
</script>
