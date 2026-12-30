<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<FormSheet name="you" :title="person.full_name || __('You')">
		<Row v-if="isGuest || isEnded" icon="lucide-log-in" :label="isEnded ? __('Sign in again') : __('Sign in')" @click="openSheet('signin')" />
		<Row :icon="isPhone ? 'lucide-smartphone' : 'lucide-monitor-smartphone'" :label="deviceLabel" :value="waiting ? __('{0} waiting', [waiting]) : ''" @click="openSheet('device')" />
		<Row icon="lucide-a-large-small" :label="__('Text settings')" @click="openSheet('text')" />
		<Row v-if="reminder && (reminder.hour !== null || running.some((one) => one.next))" icon="lucide-bell" :label="__('Reminder')" :value="reminder.hour === null ? __('Off') : getHour(reminder.hour)" @click="openSheet('reminder')" />
		<Row icon="lucide-eye" :label="__('Who can see what')" @click="openSheet('sees')" />
		<Row icon="lucide-circle-help" :label="__('Help')" :href="boot.manual_url" />
		<Row v-if="boot.can_add_bibles" icon="lucide-settings" :label="__('Bibles of this site')" href="/desk/bit-work" />
		<template v-if="!isGuest">
			<Row icon="lucide-circle-user-round" :label="__('Account')" href="/me" />
			<Row icon="lucide-log-out" :label="__('Sign out')" @click="openSheet('signout')" />
		</template>
	</FormSheet>

	<FormSheet name="sees" :title="__('Who can see what')">
		<div class="grid gap-4 text-p-lg text-ink-gray-8">
			<p v-for="line in sees" :key="line">{{ line }}</p>
		</div>
	</FormSheet>

	<FormSheet name="device" :title="deviceLabel">
		<KeptHere class="mb-3" />
		<p v-if="others" class="mb-3 text-p-base text-ink-gray-7">{{ others === 1 ? __("1 change of another person waits here until they sign in.") : __("{0} changes of another person wait here until they sign in.", [others]) }}</p>
		<p class="text-p-lg text-ink-gray-7">{{ __("A Bible that is kept here also opens with no signal.") }}</p>
		<Switch
			v-for="bible in boot.bibles"
			:key="bible.name"
			:model-value="wanted.has(bible.name)"
			class="switch-row mt-2"
			size="md"
			:label="bible.title"
			:description="getState(bible)"
			@update:model-value="(isOn: boolean) => (isOn ? keepBible(bible) : drop(bible))"
		/>
		<div class="mt-2 border-t border-outline-gray-1 pt-2">
			<Row icon="lucide-trash-2" danger :label="__('Erase all')" @click="openSheet('erase')" />
		</div>
	</FormSheet>

	<FormSheet name="erase" :title="__('Erase all')">
		<p class="text-p-lg text-ink-gray-8">
			{{ isPhone ? __("This erases the kept Bibles, the settings and your place on this phone.") : __("This erases the kept Bibles, the settings and your place on this device.") }}
		</p>
		<p v-if="lostCount" class="mt-3 text-p-lg text-ink-red-7">
			{{ lostCount === 1 ? __("1 note or plan is only here. It is gone for good.") : __("{0} notes and plans are only here. They are gone for good.", [lostCount]) }}
		</p>
		<p v-if="!isGuest" class="mt-3 text-p-lg text-ink-gray-8">{{ isOffline ? __("There is no signal, so your sign-in stays.") : __("It also signs you out.") }}</p>
		<p class="mt-3 text-p-base text-ink-gray-7">{{ __("It cannot clear the history of the browser.") }}</p>
		<template #actions>
			<Button size="lg" variant="solid" theme="red" class="big w-full" :label="__('Erase all')" :loading="isErasing" @click="erase()" />
		</template>
	</FormSheet>
</template>

<script setup lang="ts">
import { Button, Switch } from "frappe-ui";
import { computed, ref } from "vue";

import { isOffline } from "@/data/api";
import type { Bible } from "@/data/bible";
import { boot } from "@/data/boot";
import { eraseAll } from "@/data/erase";
import { deleteBible, hasBook, isLoading, loadWanted, wanted } from "@/data/library";
import { guestCount, isGuest, marks, otherCount, waitingCount } from "@/data/notes";
import { person, signOut } from "@/data/person";
import { guestPlanCount, otherPlanCount, reminder, running, waitingPlanCount } from "@/data/plans";
import { isEnded } from "@/data/server";
import { __ } from "@/data/translate";
import FormSheet from "@/parts/FormSheet.vue";
import KeptHere from "@/parts/KeptHere.vue";
import Row from "@/parts/Row.vue";
import { getHour } from "@/plan";
import { isPhone, openSheet, showError } from "@/ui";

const waiting = computed(() => waitingCount.value + waitingPlanCount.value);
const others = computed(() => otherCount.value + otherPlanCount.value);
const deviceLabel = computed(() => (isPhone.value ? __("On this phone") : __("On this device")));

const sees = computed(() => [
	isGuest.value
		? __("You are not signed in, so your notes and what you read are not sent anywhere.")
		: __("Other people who use this site cannot see your notes or what you read. The person who manages this website could look in the database."),
	isPhone.value
		? __("Whoever holds this phone can open the app and read your notes. So use the lock of the phone.")
		: __("Whoever uses this device can open the app and read your notes. Sign out on a device that others use."),
	__("The history of the browser lists every passage and search. The web server writes down which address opened which passage."),
]);

/** What is on no server: the notes and plans of a guest, and what still waits. */
const lostCount = computed(() => guestCount.value + guestPlanCount.value + others.value + waitingPlanCount.value + (isGuest.value ? 0 : marks.value.filter((mark) => mark.isWaiting).length));
const isErasing = ref(false);
async function erase(): Promise<void> {
	isErasing.value = true;
	try {
		if (!isGuest.value) await signOut().catch(() => {});
		await eraseAll();
	} catch (error) {
		isErasing.value = false;
		showError(error);
	}
}

function getState(bible: Bible): string {
	const count = bible.books.filter((book) => hasBook(bible, book.code)).length;
	if (!wanted.has(bible.name)) return boot.cross_references ? __("About 3 MB, with the related passages") : __("About 2 MB");
	if (count === bible.books.length) return __("The whole Bible is here");
	const progress = __("{0} of {1} books", [count, bible.books.length]);
	return isLoading.value ? progress : __("{0}. It goes on when there is a signal.", [progress]);
}

function keepBible(bible: Bible): void {
	wanted.add(bible.name);
	loadWanted().catch(() => {});
}

function drop(bible: Bible): void {
	deleteBible(bible.name).catch(showError);
}
</script>
