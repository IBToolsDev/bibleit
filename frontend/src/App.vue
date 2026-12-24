<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<FrappeUIProvider>
		<Sidebar v-if="!isMobile" :collapsible="false" :aria-label="__('Places')" class="!fixed inset-y-0 start-0 z-20 border-e border-outline-gray-1 print:hidden">
			<SidebarHeader title="Bibleit">
				<template #prefix><Mark class="size-8" /></template>
			</SidebarHeader>
			<div class="flex-1 px-2 pt-1">
				<SidebarItem :label="__('Read')" icon="lucide-book-open" active @click="router.push('/')" />
			</div>
			<div class="p-2"><SidebarItem :label="__('You')" icon="lucide-circle-user-round" @click="openSheet('you')" /></div>
		</Sidebar>
		<main class="min-h-dvh lg:ps-60 print:!ps-0"><RouterView /></main>
		<ReadSheets />
		<YouSheets />
	</FrappeUIProvider>
</template>

<script setup lang="ts">
import { FrappeUIProvider, Sidebar, SidebarHeader, SidebarItem } from "frappe-ui";
import { useRouter } from "vue-router";

import Mark from "@/parts/Mark.vue";
import ReadSheets from "@/sheets/ReadSheets.vue";
import YouSheets from "@/sheets/YouSheets.vue";
import { isMobile, openSheet } from "@/ui";

const router = useRouter();
</script>
