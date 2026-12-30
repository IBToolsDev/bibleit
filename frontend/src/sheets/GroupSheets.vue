<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<FormSheet name="namegroup" typing :title="sheet.name ? __('Change the name') : __('Start a group')">
		<form id="name-group" @submit.prevent="saveTitle()">
			<TextInput v-model="title" size="lg" class="tall" :label="__('Name of the group')" maxlength="100" autocomplete="off" enterkeyhint="done" />
		</form>
		<ErrorMessage class="mt-3" :message="error" />
		<template #actions><Button type="submit" form="name-group" size="lg" variant="solid" class="big w-full" :label="sheet.name ? __('Save') : __('Start')" :disabled="!title.trim()" :loading="isBusy" /></template>
	</FormSheet>

	<FormSheet name="person" :title="person?.first_name ?? ''">
		<template v-if="person">
			<Row v-if="person.is_leader" icon="lucide-star-off" :label="__('No longer a leader')" @click="setLeader(false)" />
			<Row v-else icon="lucide-star" :label="__('Make a leader')" :about="__('A leader sees every name and can change everything in the group.')" @click="setLeader(true)" />
			<Row v-if="!person.is_me" icon="lucide-user-minus" danger :label="__('Remove')" @click="remove()" />
			<ErrorMessage class="mt-3" :message="error" />
		</template>
	</FormSheet>

	<FormSheet name="newlink" :title="__('Make a new link?')">
		<p class="text-p-lg text-ink-gray-8">{{ __("{0} is removed, but still has the old link.", [person?.first_name ?? ""]) }}</p>
		<ErrorMessage class="mt-3" :message="error" />
		<template #actions>
			<div class="grid grid-cols-2 gap-2.5">
				<Button size="lg" variant="outline" class="big" :label="__('Keep the link')" @click="closeSheet()" />
				<Button size="lg" variant="solid" class="big" :label="__('New link')" :loading="isBusy" @click="renewLink()" />
			</div>
		</template>
	</FormSheet>

	<FormSheet name="invite" :title="__('Invitation')">
		<template v-if="group?.join_key">
			<p class="text-p-lg text-ink-gray-8">{{ __("Whoever opens this link sees the name of the group, the first names of its leaders, the reading and the memory verse. They need no account for that.") }}</p>
			<Qr class="mx-auto mt-4 max-w-48" :text="address" :label="group.title" />
			<p class="mt-3 break-all text-center text-p-base text-ink-gray-7">{{ address }}</p>
			<div class="mt-3">
				<Row icon="lucide-refresh-cw" :label="__('New link')" :about="__('The old one no longer works.')" @click="renewLink()" />
				<Row icon="lucide-ban" :label="__('Close the invitation')" :about="__('The link stops working, also for those who only read along.')" @click="act(() => saveInvitation(group!, false))" />
			</div>
		</template>
		<p v-else class="text-p-lg text-ink-gray-8">{{ __("The invitation is closed, so nobody can join.") }}</p>
		<ErrorMessage class="mt-3" :message="error" />
		<template #actions>
			<div v-if="group?.join_key" class="grid grid-cols-2 gap-2.5">
				<Button size="lg" variant="outline" class="big" :label="__('Copy')" @click="copy(address)" />
				<Button size="lg" variant="solid" class="big" :label="__('Share')" @click="share(`${group.title}\n${address}`)" />
			</div>
			<Button v-else size="lg" variant="solid" class="big w-full" :label="__('New link')" :loading="isBusy" @click="renewLink()" />
		</template>
	</FormSheet>

	<FormSheet name="leavegroup" :title="__('Leave the group')">
		<template v-if="heirs.length">
			<p class="mb-2 text-p-lg text-ink-gray-8">{{ __("You are the last leader. Who leads the group now?") }}</p>
			<Row v-for="member in heirs" :key="member.name" icon="lucide-star" :label="member.first_name" @click="leave(member)" />
		</template>
		<p v-else class="text-p-lg text-ink-gray-8">{{ __("What you have read in the group goes. Your notes, your own plans and your memory verses stay.") }}</p>
		<ErrorMessage class="mt-3" :message="error" />
		<template v-if="!heirs.length" #actions><Button size="lg" variant="solid" class="big w-full" :label="__('Leave the group')" :loading="isBusy" @click="leave()" /></template>
	</FormSheet>

	<FormSheet name="deletegroup" :title="__('Delete the group')">
		<p class="text-p-lg text-ink-gray-8">{{ __("The names, the readings and what everyone has read go for all. This cannot be undone.") }}</p>
		<ErrorMessage class="mt-3" :message="error" />
		<template #actions><Button size="lg" variant="solid" theme="red" class="big w-full" :label="__('Delete the group')" :loading="isBusy" @click="drop()" /></template>
	</FormSheet>

	<FormSheet name="showreading" :title="__('May the leaders see when you finish a reading?')">
		<div class="grid gap-2.5">
			<Button size="lg" variant="outline" class="big w-full" :label="__('Yes')" :disabled="isBusy" @click="join(true)" />
			<Button size="lg" variant="outline" class="big w-full" :label="__('No, keep it to myself')" :disabled="isBusy" @click="join(false)" />
		</div>
		<ErrorMessage class="mt-3" :message="error" />
		<p class="mt-4 text-p-base text-ink-gray-7">{{ __("They see your first name in the group. With Yes it also stands there when you finish, so they can notice when it is missing. Nobody in the group can see your notes. You can change this in the group.") }}</p>
	</FormSheet>
</template>

<script setup lang="ts">
import { Button, ErrorMessage, TextInput, toast } from "frappe-ui";
import { computed, ref, watch } from "vue";
import { useRouter } from "vue-router";

import type { Member } from "@/data/group";
import { deleteGroup, joinGroup, leaveGroup, saveGroup, saveInvitation, saveMember, startGroup } from "@/data/groups";
import { makeName } from "@/data/server";
import { __ } from "@/data/translate";
import { getJoinAddress, isConflict, useAct, useSheetGroup } from "@/group";
import FormSheet from "@/parts/FormSheet.vue";
import Qr from "@/parts/Qr.vue";
import Row from "@/parts/Row.vue";
import { copy, share } from "@/share";
import { closeSheet, openSheet, sheet } from "@/ui";

const router = useRouter();
const { group, follow } = useSheetGroup();
const { isBusy, error, act } = useAct();
const address = computed(() => getJoinAddress(group.value?.join_key ?? ""));

/* The name */
const title = ref("");
let newName = "";
watch(
	() => sheet.open,
	(name) => {
		if (name !== "namegroup") return;
		title.value = sheet.name ? group.value!.title : "";
		newName = makeName();
	},
);
const saveTitle = () =>
	act(async () => {
		if (sheet.name) await saveGroup(group.value!, { title: title.value.trim() }).catch((failure) => {
			if (isConflict(failure)) follow();
			throw failure;
		});
		// A second try after a bad signal makes no second group.
		else await router.push(`/group/${await startGroup(title.value.trim(), newName)}`);
		closeSheet();
	});

/* People */
const person = ref<Member>();
watch(
	() => sheet.open === "person" && group.value?.members?.find((member) => member.name === sheet.part),
	(found) => found && (person.value = found),
);
const setLeader = (isLeader: boolean) =>
	act(async () => {
		await saveMember(group.value!, person.value!.name, { is_leader: isLeader });
		closeSheet();
	});
const remove = () =>
	act(async () => {
		const { join_key } = await saveMember(group.value!, person.value!.name, { removed: true });
		if (join_key) openSheet("newlink");
		else closeSheet();
	});
const renewLink = () =>
	act(async () => {
		await saveInvitation(group.value!, true);
		openSheet("invite");
	});

/* The ways out */
/** Who can lead the group when its last leader goes. */
const heirs = computed(() => {
	const members = group.value?.members ?? [];
	return members.some((member) => member.is_leader && !member.is_me) ? [] : members.filter((member) => !member.is_me);
});
const leave = (heir?: Member) =>
	act(async () => {
		if (heir) await saveMember(group.value!, heir.name, { is_leader: true });
		await leaveGroup(group.value!);
		goAway(__("You have left the group"));
	});
const drop = () =>
	act(async () => {
		await deleteGroup(group.value!);
		goAway(__("The group is deleted"));
	});
function goAway(message: string): void {
	closeSheet();
	router.replace("/today");
	toast.success(message);
}

const join = (showsReading: boolean) =>
	act(async () => {
		const name = await joinGroup(sheet.part, showsReading);
		closeSheet();
		await router.replace(`/group/${name}`);
	});
</script>
