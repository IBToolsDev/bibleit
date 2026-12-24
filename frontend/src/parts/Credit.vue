<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<!-- The name of a Bible stands wherever its words stand. A tap opens its credit and license. -->
	<button type="button" class="link text-base text-ink-gray-6" :aria-label="__('{0}: credit and license', [name])" @click="openSheet('credit', { bible })">
		<bdi>{{ name }}</bdi>
	</button>
</template>

<script setup lang="ts">
import { computed } from "vue";

import type { Bible } from "@/data/bible";
import { openSheet } from "@/ui";

const props = defineProps<{ bible: Bible; long?: boolean }>();
const name = computed(() => (props.long ? props.bible.title : props.bible.short_title));
</script>
