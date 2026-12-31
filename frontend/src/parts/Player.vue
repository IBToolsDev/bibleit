<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<!-- What is read aloud, on every screen of the app. A tap on its words opens the sheet Listen. -->
	<section v-if="track" ref="box" class="player border-t border-outline-gray-2 bg-surface-elevation-2" :aria-label="__('Listen')">
		<div class="mx-auto flex min-h-[56px] max-w-[40rem] items-center gap-0.5 px-1.5">
			<PlayButton ref="playButton" class="size-[44px] text-ink-gray-9 hover:bg-surface-gray-2" />
			<!-- "Try again" goes under the words where both have no room. -->
			<div class="flex min-w-0 flex-1 flex-wrap items-center self-stretch">
				<button type="button" class="min-w-0 flex-[1_1_10rem] self-stretch rounded-5 px-2 py-1.5 text-start hover:bg-surface-gray-2" aria-haspopup="dialog" @click="openSheet('listen', { bible: track.bible, passage: track.chapter })">
					<span class="block break-words text-base-medium leading-snug text-ink-gray-9"><bdi>{{ getChapterTitle(track.bible, track.chapter) }}</bdi> <bdi v-if="boot.bibles.length > 1" class="ms-1 font-normal text-ink-gray-6">{{ track.bible.short_title }}</bdi></span>
					<span class="mt-0.5 block break-words text-[13px] leading-snug text-ink-gray-6">{{ getProblem() || getReaderName(track.recording) }}</span>
				</button>
				<button v-if="player.problem === 'other'" type="button" class="link px-2 text-base-medium text-ink-gray-8" @click="playAgain()">{{ __("Try again") }}</button>
			</div>
			<button type="button" class="flex size-[44px] shrink-0 items-center justify-center rounded-full text-ink-gray-7 hover:bg-surface-gray-2" :aria-label="__('Close')" @click="closePlayer">
				<span class="lucide-x size-[20px]" aria-hidden="true" />
			</button>
		</div>
		<p class="sr-only" role="status">{{ getProblem() }}</p>
	</section>
</template>

<script setup lang="ts">
import { onUnmounted, ref, watch } from "vue";

import { getChapterTitle } from "@/data/bible";
import { boot } from "@/data/boot";
import { close, play, player, track } from "@/data/player";
import { getReaderName } from "@/data/recordings";
import { getProblem } from "@/listen";
import PlayButton from "@/parts/PlayButton.vue";
import { openSheet } from "@/ui";

/* The player grows with its words, and style.css makes as much room for it. The room for the home line is not in it. */
const box = ref<HTMLElement>();
const observer = new ResizeObserver(([{ contentRect }]) => document.documentElement.style.setProperty("--player-height", `${contentRect.height}px`));
watch(box, () => {
	observer.disconnect();
	if (box.value) observer.observe(box.value);
});
onUnmounted(() => observer.disconnect());

/* Both buttons go when they are used. Whoever works with the keys goes on beside them, or at the top of the page. */
const playButton = ref<InstanceType<typeof PlayButton>>();
function playAgain(): void {
	playButton.value!.$el.focus();
	play();
}
function closePlayer(event: MouseEvent): void {
	if ((event.currentTarget as HTMLElement).matches(":focus-visible")) document.querySelector<HTMLElement>("main button, main a")?.focus({ preventScroll: true });
	close();
}
</script>
