<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<!-- Read for a person whose Bible nobody knows, or whose Bible has left the site. -->
	<TopBar :title="__('Read')">
		<button type="button" class="flex size-11 shrink-0 items-center justify-center rounded-full text-ink-gray-7 hover:bg-surface-gray-2" :aria-label="__('Text settings')" @click="openSheet('text')">
			<span class="lucide-a-large-small size-6" aria-hidden="true" />
		</button>
	</TopBar>
	<div class="mx-auto w-full max-w-[40rem] px-6 pb-28 pt-6 lg:pb-14 lg:pt-10">
		<p v-if="isAccountAwaited && !myBible.isChosen" class="is-late flex items-center gap-2.5 text-p-lg text-ink-gray-7" role="status"><LoadingIndicator class="size-4" />{{ __("Waiting for the signal") }}</p>
		<template v-else>
			<p v-if="isGone" class="mb-6 text-p-xl text-ink-gray-7">
				{{ isEnded ? __("You are signed out.") : __("The {0} is no longer on this site.", [name]) }}
				<button v-if="isEnded" type="button" class="link text-start" @click="openSheet('signin')">{{ __("Sign in again to read the {0}", [name]) }}</button>
			</p>
			<h2 class="quote text-balance text-[2rem] leading-tight text-ink-gray-9">{{ __("Which Bible do you read?") }}</h2>
			<ul class="mt-6 divide-y divide-outline-gray-1 border-y border-outline-gray-1">
				<li v-for="bible in sortBibles(boot.bibles)" :key="bible.name">
					<button type="button" class="flex min-h-16 w-full items-center justify-between gap-4 py-3 text-start hover:bg-surface-gray-2" @click="chooseBible(bible)">
						<span class="quote min-w-0 break-words text-[19px] leading-snug text-ink-gray-9" :lang="bible.language" :dir="bible.direction">{{ bible.title }}</span>
						<bdi class="shrink-0 text-base text-ink-gray-6">{{ getLanguageName(bible) }}</bdi>
					</button>
				</li>
			</ul>
			<p v-if="isGone" class="mt-5 text-p-base text-ink-gray-6">{{ __("Your notes stay.") }}</p>
		</template>
	</div>
</template>

<script setup lang="ts">
import { LoadingIndicator } from "frappe-ui";
import { computed } from "vue";

import { boot } from "@/data/boot";
import { getLanguageName, sortBibles } from "@/data/mybible";
import { chooseBible, isAccountAwaited } from "@/data/place";
import { isEnded } from "@/data/server";
import { myBible } from "@/data/settings";
import { __ } from "@/data/translate";
import TopBar from "@/parts/TopBar.vue";
import { openSheet } from "@/ui";

defineProps<{ isGone: boolean }>();
const name = computed(() => myBible.short_title || myBible.work.toUpperCase());

document.title = `${__("Which Bible do you read?")}, Bibleit`;
</script>
