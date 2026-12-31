<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<!-- Who made the notes, the articles or the topics, and their license. A tap opens an address in it. -->
	<p class="break-words text-p-base text-ink-gray-7">
		<template v-for="(piece, index) in pieces" :key="index"><a v-if="index % 2" class="underline" :href="piece" target="_blank" rel="noopener">{{ piece }}</a><template v-else>{{ piece }}</template></template>
	</p>
</template>

<script setup lang="ts">
import { computed } from "vue";

import type { Credited } from "@/data/study";
import { __ } from "@/data/translate";

const props = defineProps<{ work: Credited }>();
/** Every second piece is an address. */
const pieces = computed(() => __(props.work.credit).split(/(https?:\/\/\S*[^\s.])/));
</script>
