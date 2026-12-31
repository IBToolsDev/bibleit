<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<!-- A topic that somebody opened from a search. -->
	<FormSheet name="topic" :title="__('Topic')">
		<Article v-if="sheet.bible && boot.topics" :key="sheet.name" :bible="sheet.bible" :work="boot.topics" :article="sheet.name" :title="sheet.words" is-alone />
	</FormSheet>
</template>

<script setup lang="ts">
import { boot } from "@/data/boot";
import { __ } from "@/data/translate";
import Article from "@/parts/Article.vue";
import FormSheet from "@/parts/FormSheet.vue";
import { sheet } from "@/ui";
</script>
