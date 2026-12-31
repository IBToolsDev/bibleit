<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<button type="button" class="flex size-[44px] shrink-0 items-center justify-center rounded-full" :aria-label="__('You')" @click="openSheet('you')">
		<span class="flex size-[32px] items-center justify-center rounded-full bg-surface-gray-3 text-ink-gray-8">
			<span v-if="letter" class="text-base-medium" aria-hidden="true">{{ letter }}</span>
			<span v-else class="lucide-user-round size-[18px]" aria-hidden="true" />
		</span>
	</button>
</template>

<script setup lang="ts">
import { computed } from "vue";

import { person } from "@/data/person";
import { openSheet } from "@/ui";

const letter = computed(() => Array.from(person.full_name)[0]?.toUpperCase());
</script>
