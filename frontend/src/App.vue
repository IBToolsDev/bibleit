<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<FrappeUIProvider>
		<Sidebar v-if="!isMobile && !isInvitation" :collapsible="false" :aria-label="__('Places')" class="!fixed inset-y-0 start-0 z-20 border-e border-outline-gray-1 print:hidden">
			<SidebarHeader title="Bibleit">
				<template #prefix><Mark class="size-8" /></template>
			</SidebarHeader>
			<div class="flex-1 px-2 pt-1">
				<SidebarItem v-for="place in places" :key="place.route" :label="place.label" :icon="place.icon" :active="place.isActive" @click="router.push(place.route)" />
			</div>
			<div class="p-2"><SidebarItem :label="person.full_name || __('You')" icon="lucide-circle-user-round" @click="openSheet('you')" /></div>
		</Sidebar>
		<main class="min-h-dvh pb-[var(--player,0px)] pe-[var(--beside,0px)] print:!p-0" :class="isInvitation ? '' : 'lg:ps-60'"><RouterView /></main>
		<!-- The places slide away on the way down the page, and the player comes down to the edge. -->
		<div v-if="!isInvitation" class="feet fixed inset-x-0 bottom-0 end-[var(--beside,0px)] z-20 transition-transform duration-200 lg:start-60 print:hidden" :class="isMobile && isBarHidden ? 'translate-y-full' : ''">
			<Player class="inset-x-0 bottom-full max-lg:absolute" :class="isBarHidden ? 'max-lg:pb-[env(safe-area-inset-bottom)]' : ''" />
			<MobileNav v-if="isMobile" :aria-label="__('Places')" class="places" @focusin="isBarHidden = false">
				<MobileNavItem v-for="place in places" :key="place.route" :label="place.label" :route="place.route" :active="place.isActive" @click="isBarHidden = false">
					<span :class="[place.icon, place.isActive ? 'text-[var(--accent)]' : 'text-ink-gray-6']" class="size-6" aria-hidden="true" />
				</MobileNavItem>
			</MobileNav>
		</div>
		<ReadSheets />
		<ListenSheets />
		<YouSheets />
		<NoteSheet />
		<RelatedSheet />
		<StudySheet />
		<TopicSheet />
		<CompareSheet />
		<PlanSheets />
		<MemorySheets />
		<GroupSheets />
		<GroupListSheets />
		<SignInSheets />
	</FrappeUIProvider>
</template>

<script setup lang="ts">
import { FrappeUIProvider, MobileNav, MobileNavItem, Sidebar, SidebarHeader, SidebarItem } from "frappe-ui";
import { computed } from "vue";
import { useRoute, useRouter } from "vue-router";

import { person } from "@/data/person";
import { __ } from "@/data/translate";
import Mark from "@/parts/Mark.vue";
import Player from "@/parts/Player.vue";
import CompareSheet from "@/sheets/CompareSheet.vue";
import GroupListSheets from "@/sheets/GroupListSheets.vue";
import GroupSheets from "@/sheets/GroupSheets.vue";
import ListenSheets from "@/sheets/ListenSheets.vue";
import MemorySheets from "@/sheets/MemorySheets.vue";
import NoteSheet from "@/sheets/NoteSheet.vue";
import PlanSheets from "@/sheets/PlanSheets.vue";
import ReadSheets from "@/sheets/ReadSheets.vue";
import RelatedSheet from "@/sheets/RelatedSheet.vue";
import SignInSheets from "@/sheets/SignInSheets.vue";
import StudySheet from "@/sheets/StudySheet.vue";
import TopicSheet from "@/sheets/TopicSheet.vue";
import YouSheets from "@/sheets/YouSheets.vue";
import { isBarHidden, isMobile, openSheet } from "@/ui";

const route = useRoute();
const router = useRouter();
/** Whoever opens an invitation perhaps never comes back, so it stands alone. */
const isInvitation = computed(() => route.path.startsWith("/join/"));
const places = computed(() => {
	const isNotes = route.path === "/notes";
	const isToday = ["/today", "/learn"].includes(route.path) || /^\/(plan|group)\//.test(route.path);
	return [
		{ route: "/", label: __("Read"), icon: "lucide-book-open", isActive: !isNotes && !isToday },
		{ route: "/today", label: __("Today"), icon: "lucide-sun", isActive: isToday },
		{ route: "/notes", label: __("Notes"), icon: "lucide-notebook-pen", isActive: isNotes },
	];
});
</script>
