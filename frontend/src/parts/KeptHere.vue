<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<!-- Where the notes are, when that is not on the server yet. It says nothing when all is well. -->
	<div v-if="isGuest || isEnded || waiting || refusedCount" class="text-p-base text-ink-gray-7" role="status">
		<p v-if="isGuest">
			{{ isStorageRefused ? __("This browser keeps nothing, so what you write and read here goes when you close it.") : isPhone ? __("Kept on this phone only.") : __("Kept on this device only.") }}
			<button type="button" class="link text-base-medium text-ink-gray-9" @click="openSheet('signin')">{{ __("Sign in to keep it safe") }}</button>
		</p>
		<p v-else-if="isEnded">
			{{ __("Your sign-in ended.") }}
			<button type="button" class="link text-base-medium text-ink-gray-9" @click="openSheet('signin')">{{ waiting ? (waiting === 1 ? __("Sign in to send 1 change") : __("Sign in to send {0} changes", [waiting])) : __("Sign in again") }}</button>
		</p>
		<p v-else-if="waiting && isOffline" class="py-2">{{ waiting === 1 ? __("1 change waits for a signal") : __("{0} changes wait for a signal", [waiting]) }}</p>
		<p v-if="refusedCount" class="py-2 text-ink-red-7">{{ refusedCount === 1 ? __("1 note is not saved on the server. Open it to see why.") : __("{0} notes are not saved on the server. Open them to see why.", [refusedCount]) }}</p>
	</div>
</template>

<script setup lang="ts">
import { computed } from "vue";

import { isOffline } from "@/data/api";
import { isGuest, isStorageRefused, marks, waitingCount } from "@/data/notes";
import { waitingPlanCount } from "@/data/plans";
import { isEnded } from "@/data/server";
import { isPhone, openSheet } from "@/ui";

const waiting = computed(() => waitingCount.value + waitingPlanCount.value);
const refusedCount = computed(() => marks.value.filter((mark) => mark.reason).length);
</script>
