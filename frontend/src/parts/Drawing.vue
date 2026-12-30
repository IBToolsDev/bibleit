<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<!-- One of the small drawings. src/drawings/README.md has the rules. -->
	<!-- eslint-disable-next-line vue/no-v-html -->
	<div aria-hidden="true" v-html="files[`../drawings/${name}.svg`]" />
</template>

<script lang="ts">
const files = import.meta.glob<string>("../drawings/{bible,cloud,done,quill,search,signpost}.svg", { query: "?raw", import: "default", eager: true });
</script>

<script setup lang="ts">
defineProps<{ name: "bible" | "cloud" | "done" | "quill" | "search" | "signpost" }>();
</script>
