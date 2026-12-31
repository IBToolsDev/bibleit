<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<button type="button" class="flex shrink-0 items-center justify-center rounded-full" :aria-label="player.state === 'paused' ? __('Play') : __('Pause')" @click="player.state === 'paused' ? play() : pause()">
		<span v-if="player.state !== 'waiting'" :class="player.state === 'paused' ? 'lucide-play' : 'lucide-pause'" class="size-[24px]" aria-hidden="true" />
		<LoadingIndicator v-else class="size-[20px]" aria-hidden="true" />
	</button>
</template>

<script setup lang="ts">
import { LoadingIndicator } from "frappe-ui";

import { pause, play, player } from "@/data/player";
</script>
