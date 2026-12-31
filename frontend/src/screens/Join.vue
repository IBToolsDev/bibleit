<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<!-- What somebody sees who opens the link of a group. Perhaps they have never seen this app. -->
	<div class="mx-auto flex min-h-dvh w-full max-w-[32rem] flex-col px-6 pb-[max(2rem,env(safe-area-inset-bottom))] pt-[max(2rem,env(safe-area-inset-top))]">
		<RouterLink to="/" class="-ms-1 flex min-h-11 items-center gap-2.5 self-start px-1 text-lg-medium text-ink-gray-8"><Mark class="size-8" />Bibleit</RouterLink>
		<div v-if="!invitation" class="py-12 text-center" role="status">
			<template v-if="fault">
				<Drawing :name="isOver ? 'signpost' : 'cloud'" />
				<p class="mt-5 text-balance text-xl-semibold text-ink-gray-9">{{ fault }}</p>
				<Button v-if="!isOver" size="lg" variant="outline" class="big mt-4 px-5" :label="__('Try again')" @click="load()" />
			</template>
			<p v-else class="is-late text-p-lg text-ink-gray-7">{{ __("Waiting for the signal") }}</p>
		</div>
		<template v-else>
			<h1 class="quote mt-7 text-balance break-words text-[2.1rem] leading-tight text-ink-gray-9"><bdi>{{ invitation.title }}</bdi></h1>
			<p class="mt-1.5 break-words text-p-lg text-ink-gray-6">{{ getLeaders(invitation.leaders) }}</p>

			<section v-if="passages.length" class="mt-8">
				<h2 class="text-base text-ink-gray-6">{{ __("Reading") }}</h2>
				<RouterLink v-for="passage in passages" :key="passage" :to="getOwnAddress(passage)" class="quote flex min-h-14 items-center justify-between gap-3 text-[1.5rem] leading-tight text-ink-gray-9">
					<bdi class="min-w-0 break-words">{{ getNames([passage]) }}</bdi><span class="lucide-arrow-right size-5 shrink-0 text-ink-gray-6 rtl:-scale-x-100" aria-hidden="true" />
				</RouterLink>
			</section>
			<section v-if="invitation.verse" class="mt-5" :class="passages.length ? 'border-t border-outline-gray-1 pt-5' : ''">
				<h2 class="mb-1 text-base text-ink-gray-6">{{ __("Memory verse") }}</h2>
				<GroupVerse :verse="invitation.verse" />
			</section>

			<div class="mt-auto pt-10 lg:mt-0">
				<Button size="lg" variant="solid" class="big w-full" :label="__('Join')" @click="join()" />
				<p v-if="isOut && !boot.can_sign_up" class="mt-4 text-p-base text-ink-gray-7">{{ __("No account? Ask {0}, or the person who runs this site, for an account.", [invitation.leaders[0]]) }}</p>
				<p class="mt-4 text-p-base text-ink-gray-7">{{ __("Under 13? Read along with this link, without joining.") }}</p>
			</div>
		</template>
	</div>
</template>

<script setup lang="ts">
import { Button } from "frappe-ui";
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";

import { ApiError } from "@/data/api";
import { boot } from "@/data/boot";
import { type Invitation, getInvitation } from "@/data/groups";
import { isGuest } from "@/data/notes";
import { isEnded } from "@/data/server";
import { __ } from "@/data/translate";
import { getFault, getLeaders, getNames } from "@/group";
import Drawing from "@/parts/Drawing.vue";
import GroupVerse from "@/parts/GroupVerse.vue";
import Mark from "@/parts/Mark.vue";
import { getOwnAddress } from "@/read";
import { moveTo, openSheet } from "@/ui";

const props = defineProps<{ link: string }>();
const router = useRouter();
const invitation = ref<Invitation>();
const fault = ref("");
const isOver = ref(false);
const passages = computed(() => invitation.value!.reading.split(" ").filter(Boolean));

async function load(): Promise<void> {
	const asked = props.link;
	fault.value = "";
	invitation.value = undefined;
	try {
		const answer = await getInvitation(asked);
		if (asked !== props.link) return;
		if (answer.name) return void router.replace(`/group/${answer.name}`);
		invitation.value = answer;
		document.title = `${answer.title}, Bibleit`;
	} catch (failure) {
		isOver.value = failure instanceof ApiError && failure.status === 404;
		fault.value = getFault(failure);
	}
}
watch(
	() => props.link,
	() => {
		moveTo(0);
		load();
	},
	{ immediate: true },
);

const isOut = computed(() => isGuest.value || isEnded.value);
/** After the sign-in the app opens here again. */
const join = () => (isOut.value ? openSheet("signin") : openSheet("showreading", { part: props.link }));
</script>
