<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<FormSheet name="you" :title="person.full_name || __('You')">
		<Row v-if="isGuest || isEnded" icon="lucide-log-in" :label="isEnded ? __('Sign in again') : __('Sign in')" @click="openSheet('signin')" />
		<Row :icon="isPhone ? 'lucide-smartphone' : 'lucide-monitor-smartphone'" :label="deviceLabel" :value="waiting ? __('{0} waiting', [waiting]) : ''" @click="openSheet('device')" />
		<Row icon="lucide-a-large-small" :label="__('Text settings')" @click="openSheet('text')" />
		<Row v-if="reminder && (reminder.hour !== null || open.length)" icon="lucide-bell" :label="__('Reminder')" :value="reminder.hour === null ? __('Off') : getHour(reminder.hour)" @click="openSheet('reminder')" />
		<Row v-if="language" icon="lucide-languages" :label="__('Language')" :value="language.title" @click="openSheet('language')" />
		<Row icon="lucide-eye" :label="__('Who can see what')" @click="openSheet('sees')" />
		<Row icon="lucide-circle-help" :label="__('Help')" :href="boot.manual_url" />
		<Row v-if="boot.can_add_bibles" icon="lucide-settings" :label="__('Bibles of this site')" href="/desk/bit-work" />
		<template v-if="!isGuest">
			<Row icon="lucide-circle-user-round" :label="__('Account')" href="/me" />
			<Row icon="lucide-log-out" :label="__('Sign out')" @click="openSheet('signout')" />
		</template>
	</FormSheet>

	<FormSheet name="language" :title="__('Language')">
		<Row v-for="one in boot.languages" :key="one.name" :lang="one.name" :label="one.title" :aria-pressed="one === language" @click="choose(one.name)">
			<span v-if="one === language" class="lucide-check size-5 text-[var(--accent)]" aria-hidden="true" />
		</Row>
		<p class="mt-3 text-p-base text-ink-gray-7">{{ __("The words of the Bible stay as they are. The rest of this website changes for you too.") }}</p>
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
			v-for="bible in listBibles()"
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
		<p v-if="onlyHereCount" class="mt-3 text-p-lg text-ink-red-7">
			{{ onlyHereCount === 1 ? __("1 note, plan or memory verse is only here. It is gone for good.") : __("{0} notes, plans and memory verses are only here. They are gone for good.", [onlyHereCount]) }}
		</p>
		<p v-if="!isGuest" class="mt-3 text-p-lg text-ink-gray-8">{{ isOffline ? __("There is no signal, so your sign-in stays.") : __("It also signs you out.") }}</p>
		<p class="mt-3 text-p-base text-ink-gray-7">
			{{ __("It cannot clear the history of the browser.") }}
			<template v-if="player.isTold">{{ __("For some time the browser can also keep the sound of the chapters that you have heard here.") }}</template>
		</p>
		<template #actions>
			<Button size="lg" variant="solid" theme="red" class="big w-full" :label="__('Erase all')" :loading="isErasing" @click="erase()" />
		</template>
	</FormSheet>
</template>

<script setup lang="ts">
import { Button, Switch } from "frappe-ui";
import { computed, ref } from "vue";

import { isOffline, send } from "@/data/api";
import type { Bible, Work } from "@/data/bible";
import { boot, listBibles, refreshBoot } from "@/data/boot";
import { eraseAll } from "@/data/erase";
import { deleteBible, hasBook, hasHelps, isLoading, loadWanted, wanted } from "@/data/library";
import { keepWords, onlyHereCount, otherCount as others, waitingCount as waiting } from "@/data/mine";
import { isGuest } from "@/data/notes";
import { BOOKS } from "@/data/passages";
import { hasSession, person, signOut } from "@/data/person";
import { open, reminder } from "@/data/plans";
import { player } from "@/data/player";
import { change, isEnded } from "@/data/server";
import { __ } from "@/data/translate";
import { getOrigin } from "@/listen";
import FormSheet from "@/parts/FormSheet.vue";
import KeptHere from "@/parts/KeptHere.vue";
import Row from "@/parts/Row.vue";
import { getHour } from "@/plan";
import { isPhone, openSheet, showError } from "@/ui";

const deviceLabel = computed(() => (isPhone.value ? __("On this phone") : __("On this device")));

const sees = computed(() => [
	isGuest.value
		? __("You are not signed in, so your notes, what you read and what you learn are not sent anywhere.")
		: __("Other people who use this site cannot see your notes, what you read or what you learn. In a group the leaders see your first name, and when you finish a reading if you said yes to that. The person who manages this website sees the plans that you make, with your name, and could look in the database for the rest."),
	isPhone.value
		? __("Whoever holds this phone can open the app and read your notes. So use the lock of the phone.")
		: __("Whoever uses this device can open the app and read your notes. Sign out on a device that others use."),
	__("The history of the browser lists every passage and search. The web server writes down which address opened which passage."),
	...(boot.bibles.some((bible) => bible.recordings?.length) ? [getOrigin()] : []),
]);

// The app shows es-MX in Spanish, and a language that it does not speak in English.
const language = computed(() => {
	const find = (name: string) => boot.languages?.find((one) => one.name === name);
	return find(boot.lang) ?? find(boot.lang.split("-")[0]) ?? find("en");
});
async function choose(name: string): Promise<void> {
	const path = "method/bibleit.api.member.save_language";
	try {
		await (hasSession() ? change("POST", path, { language: name }) : send("POST", path, { language: name }));
		await refreshBoot();
		window.location.reload();
	} catch (error) {
		showError(error);
	}
}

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

/** The related passages and the study notes come once, with the first Bible. */
const isMissing = (work: Work) => !wanted.size && !BOOKS.every((book) => hasBook(work, book));
const needsRelated = computed(() => Boolean(boot.cross_references) && isMissing(boot.cross_references!));
const needsNotes = computed(() => Boolean(boot.studies?.some((work) => work.kind === "Study notes" && isMissing(work))));
function getState(bible: Bible): string {
	if (!wanted.has(bible.name) && needsNotes.value) return __("About 6 MB, with what helps to study");
	if (!wanted.has(bible.name)) return needsRelated.value ? __("About 3 MB, with the related passages") : __("About 2 MB");
	const { length } = bible.books;
	const count = bible.books.filter((book) => hasBook(bible, book.code)).length;
	const helped = bible.books.filter((book) => hasHelps(book.code)).length;
	if (count === length && helped === length) return __("The whole Bible is here");
	const progress = count < length ? __("{0} of {1} books", [count, length]) : __("All {0} books are here, and what helps to study {1} of them", [length, helped]);
	return isLoading.value ? progress : __("{0}. It goes on when there is a signal.", [progress]);
}

function keepBible(bible: Bible): void {
	wanted.add(bible.name);
	loadWanted().catch(() => {});
}

function drop(bible: Bible): void {
	deleteBible(bible.name).then(keepWords, showError);
}
</script>
