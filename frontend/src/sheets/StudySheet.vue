<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<FormSheet name="study" :title="__('Study')">
		<StudyHelps v-if="sheet.bible && passage" :key="visit" :bible="sheet.bible" :passage="passage" />
	</FormSheet>
</template>

<script setup lang="ts">
import { ref, watch } from "vue";

import { __ } from "@/data/translate";
import FormSheet from "@/parts/FormSheet.vue";
import StudyHelps from "@/parts/StudyHelps.vue";
import { sheet } from "@/ui";

const passage = ref("");
/** The sheet begins anew also when it opens again before it has moved away. */
const visit = ref(0);
watch(
	() => sheet.open,
	() => {
		if (sheet.open !== "study") return;
		passage.value = sheet.passage;
		visit.value++;
	},
);
</script>
