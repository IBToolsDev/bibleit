// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { ApiError, get } from "./api";
import type { Group, GroupVerse } from "./group";
import { syncPlans, takeGroup } from "./plans";
import { call, makeName } from "./server";

// What people change in a group. All of it needs a signal, because others change the same group. Only that a group has
// read together waits for one, in plans.ts, which also keeps the groups on this phone.

/** Send a change and keep the answer. When it is refused, get what another leader has changed. */
async function change(method: string, values: object): Promise<Group> {
	try {
		const group = await call<Group>(`groups.${method}`, values);
		takeGroup(group.name, group);
		return group;
	} catch (error) {
		syncPlans();
		throw error;
	}
}

/** Make a group. The answer is its name. */
export const startGroup = async (title: string, name = makeName()): Promise<string> => (await change("save", { name, title })).name;

export interface GroupValues {
	title?: string;
	readings?: string[];
	/** They take the place of the old ones, and everyone begins with the first. */
	is_new_list?: boolean;
	verses?: GroupVerse[];
}
export const saveGroup = ({ name, version }: Group, values: GroupValues) => change("save", { name, version, ...values });

export const saveMember = (group: Group, member: string, values: { is_leader?: boolean; removed?: boolean }) => change("save_member", { group: group.name, member, ...values });

/** A new link, or none. The old one no longer works. */
export const saveInvitation = (group: Group, is_open: boolean) => change("save_invitation", { group: group.name, is_open });

export const saveShowsReading = (group: Group, shows_reading: boolean) => change("save_shows_reading", { group: group.name, shows_reading });

/** The group goes by its days again, and what it has read together stays read. */
export const goByDays = (group: Group) => change("go_by_days", { group: group.name });

export const leaveGroup = (group: Group) => end("leave", group);
export const deleteGroup = (group: Group) => end("delete", group);

async function end(method: string, { name }: Group): Promise<void> {
	try {
		await call(`groups.${method}`, { group: name });
	} catch (error) {
		// The person is out already: an answer got lost, or a leader was faster.
		if (!(error instanceof ApiError && error.status === 404)) {
			syncPlans();
			throw error;
		}
	}
	takeGroup(name, null);
}

/** What `groups.get_invitation` shows to anybody with the link. */
export interface Invitation {
	title: string;
	leaders: string[];
	/** The passages with a space between two, or nothing. */
	reading: string;
	verse: GroupVerse | null;
	/** The name of the group, for somebody who is in it. */
	name: string;
}
export const getInvitation = (key: string) => get<Invitation>("groups.get_invitation", { key });

/** The answer is the name of the group. */
export const joinGroup = async (key: string, shows_reading: boolean): Promise<string> => (await change("join", { key, shows_reading })).name;
