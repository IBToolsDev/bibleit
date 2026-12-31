<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<FormSheet name="signin" typing :title="isEnded ? __('Sign in again') : __('Sign in')">
		<p v-if="isEnded && waiting" class="mb-4 text-p-lg text-ink-gray-7">{{ isPhone ? __("Nothing is lost. What you wrote waits on this phone.") : __("Nothing is lost. What you wrote waits on this device.") }}</p>
		<form id="sign-in" class="grid gap-4" @submit.prevent="submit()">
			<TextInput v-model="email" type="email" size="lg" class="tall" :label="__('Email')" autocomplete="username" autocapitalize="none" enterkeyhint="next" required />
			<TextInput v-model="password" :type="isShown ? 'text' : 'password'" size="lg" class="tall [&_input]:pe-12" :label="__('Password')" autocomplete="current-password" enterkeyhint="go" required>
				<template #suffix>
					<button type="button" class="-me-3 flex size-11 items-center justify-center rounded-5 text-ink-gray-6" :aria-label="__('Show password')" :aria-pressed="isShown" @click="isShown = !isShown">
						<span :class="isShown ? 'lucide-eye-off' : 'lucide-eye'" class="size-5" aria-hidden="true" />
					</button>
				</template>
			</TextInput>
			<ErrorMessage :message="error" />
		</form>
		<div class="mt-1 flex flex-wrap gap-x-6">
			<a v-if="boot.can_sign_up" class="link text-lg text-ink-gray-8" :href="getSignInPage('#signup')">{{ __("Make an account") }}</a>
			<a class="link text-lg text-ink-gray-8" :href="getSignInPage()">{{ __("Other ways to sign in") }}</a>
		</div>
		<p v-if="!boot.can_sign_up && !isEnded" class="mt-1 text-p-base text-ink-gray-7">{{ __("No account? Ask the person who runs this site for one.") }}</p>
		<template #actions>
			<Button type="submit" form="sign-in" size="lg" variant="solid" class="big w-full" :label="__('Sign in')" :loading="isBusy" />
		</template>
	</FormSheet>

	<FormSheet name="mine" :title="__('Add this to your account?')">
		<ul class="text-p-lg text-ink-gray-9">
			<li v-if="guestCount">{{ guestCount === 1 ? __("1 note or highlight") : __("{0} notes and highlights", [guestCount]) }}</li>
			<li v-if="guestPlanCount">{{ guestPlanCount === 1 ? __("1 reading plan") : __("{0} reading plans", [guestPlanCount]) }}</li>
			<li v-if="guestVerseCount">{{ guestVerseCount === 1 ? __("1 memory verse") : __("{0} memory verses", [guestVerseCount]) }}</li>
		</ul>
		<p class="mt-2 text-p-lg text-ink-gray-8">{{ isPhone ? __("Made on this phone before you signed in.") : __("Made on this device before you signed in.") }}</p>
		<p class="mt-2 text-p-base text-ink-gray-7">{{ __("With “Not mine”, nothing is sent. It stays here for whoever uses the app without an account.") }}</p>
		<template #actions>
			<div class="grid grid-cols-2 gap-2.5">
				<Button size="lg" variant="outline" class="big" :label="__('Not mine')" @click="answerMine(false)" />
				<Button size="lg" variant="solid" class="big" :label="__('Add')" @click="answerMine(true)" />
			</div>
		</template>
	</FormSheet>

	<FormSheet name="signout" :title="__('Sign out')">
		<p v-if="unsent" class="text-p-lg text-ink-gray-8">
			{{ unsent === 1 ? __("1 change is not sent yet.") : __("{0} changes are not sent yet.", [unsent]) }}
			{{ isPhone ? __("What you wrote stays on this phone until you sign in again.") : __("What you wrote stays on this device until you sign in again.") }}
		</p>
		<p v-else class="text-p-lg text-ink-gray-8">{{ isPhone ? __("Your notes, plans and memory verses go from this phone and stay in your account.") : __("Your notes, plans and memory verses go from this device and stay in your account.") }}</p>
		<ErrorMessage class="mt-3" :message="error" />
		<template #actions>
			<Button size="lg" variant="solid" class="big w-full" :label="__('Sign out')" :loading="isBusy" @click="leave()" />
		</template>
	</FormSheet>
</template>

<script setup lang="ts">
import { Button, ErrorMessage, TextInput } from "frappe-ui";
import { computed, ref, watch } from "vue";

import { ApiError } from "@/data/api";
import { boot } from "@/data/boot";
import { deleteForGuest } from "@/data/library";
import { guestVerseCount } from "@/data/memory";
import { addGuest, declineGuest, forgetMine, refusedCount, waitingCount as waiting } from "@/data/mine";
import { guestCount } from "@/data/notes";
import { guestPlanCount } from "@/data/plans";
import { forgetPerson, getSignInPage, signIn, signOut } from "@/data/person";
import { isEnded } from "@/data/server";
import { __ } from "@/data/translate";
import FormSheet from "@/parts/FormSheet.vue";
import { closeSheet, isPhone, sheet, showError } from "@/ui";

const unsent = computed(() => waiting.value + refusedCount.value);
const email = ref("");
const password = ref("");
const isShown = ref(false);
const isBusy = ref(false);
const error = ref("");
watch(
	() => sheet.open,
	() => {
		password.value = error.value = "";
		isShown.value = isBusy.value = false;
	},
);

const getError = (failure: unknown) => {
	if (!(failure instanceof ApiError)) return __("Something went wrong. Please try again.");
	if (failure.isNoAnswer) return __("This needs a signal.");
	return failure.status === 401 ? __("The email or the password is not correct.") : failure.message;
};

async function submit(): Promise<void> {
	isBusy.value = true;
	error.value = "";
	try {
		// The app opens again for whoever this is, at the same verse.
		if (await signIn(email.value.trim(), password.value)) window.location.reload();
		else window.location.assign(getSignInPage());
	} catch (failure) {
		error.value = getError(failure);
		isBusy.value = false;
	}
}

async function answerMine(isMine: boolean): Promise<void> {
	try {
		await (isMine ? addGuest() : declineGuest());
		closeSheet();
	} catch (failure) {
		showError(failure);
	}
}

async function leave(): Promise<void> {
	isBusy.value = true;
	try {
		if (!isEnded.value) await signOut();
		await forgetMine();
		// Where the browser refuses its storage, no word of them is here.
		await deleteForGuest().catch(() => {});
		forgetPerson();
		window.location.assign("/read");
	} catch (failure) {
		error.value = getError(failure);
		isBusy.value = false;
	}
}
</script>
