// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { computed, ref, shallowRef, watch } from "vue";

import { ApiError } from "@/data/api";
import { boot, getOwnBible } from "@/data/boot";
import { getDate } from "@/data/days";
import type { Group, GroupVerse } from "@/data/group";
import { today } from "@/data/memory";
import { groups } from "@/data/plans";
import { getName, getPassages } from "@/data/readings";
import { isEnded } from "@/data/server";
import { __ } from "@/data/translate";
import { type SheetName, sheet } from "@/ui";

export const getLongDay = (day: string): string => getDate(day, today.value, boot.lang);
export const getShortDay = (day: string): string => getDate(day, today.value, boot.lang, true);

export const getJoinAddress = (key: string): string => `${window.location.origin}/read/join/${key}`;

/** Such as "Leader: Joel". */
export const getLeaders = (names: string[]): string => (names.length === 1 ? __("Leader: {0}", names) : __("Leaders: {0}", [names.join(", ")]));

/** The names of passages, in the Bible of the person. */
export const getNames = (passages: string[]): string => passages.map((passage) => (getOwnBible() ? getName(getOwnBible()!, passage) : passage)).join(", ");
/** The names of the passages of a step. */
export const getStepNames = ({ readings }: Group, step: number): string => getNames(getPassages(readings, step).slice(1));

export const getVerseBible = (verse: GroupVerse) => boot.bibles.find((bible) => bible.name === verse.bible) ?? getOwnBible();
export const getVerseName = (verse: GroupVerse): string => getNames([verse.passage]);

/** Such as "Ann, Bob. 7 others." Nothing while nobody has finished, because a leader does not need to hear that. */
export function getFinished(group: Group, step: number): string {
	const { names = [], others = 0 } = group.finished?.find((one) => one.step === step) ?? {};
	if (!names.length) return "";
	const list = names.join(", ");
	if (!others) return __("{0}.", [list]);
	return others === 1 ? __("{0}. 1 other.", [list]) : __("{0}. {1} others.", [list, others]);
}

const FORMS: SheetName[] = ["namegroup", "groupplan", "reading", "groupverse", "addverses"];

/** The group of the open sheet. It stays while the sheet slides away. A form keeps the group that the leader saw when
 * it opened, so that a save never writes over what another leader has changed, and a second try sends the same.
 * *follow* takes the newest one after a refusal. */
export function useSheetGroup() {
	const group = shallowRef<Group>();
	const isFollowing = ref(true);
	watch(
		() => [sheet.open, sheet.part, sheet.name].join(),
		() => {
			isFollowing.value = !FORMS.includes(sheet.open);
			take();
		},
		{ immediate: true },
	);
	watch(groups, () => isFollowing.value && take());
	function take(): void {
		group.value = groups.value[sheet.name] ?? group.value;
	}
	function follow(): void {
		isFollowing.value = true;
		take();
	}
	return { group, follow };
}

/** Another leader has changed the group in the meantime. */
export const isConflict = (failure: unknown): boolean => failure instanceof ApiError && failure.type === "TimestampMismatchError";

/** Do one change at a time, and say why it did not work. */
export function useAct() {
	const isBusy = ref(false);
	const error = ref("");
	watch(
		() => sheet.open,
		() => (error.value = ""),
	);

	async function act(work: () => Promise<unknown>): Promise<void> {
		if (isBusy.value) return;
		isBusy.value = true;
		error.value = "";
		try {
			await work();
		} catch (failure) {
			error.value = getFault(failure);
		}
		isBusy.value = false;
	}
	return { isBusy, error, act };
}

export function getFault(failure: unknown): string {
	const isApi = failure instanceof ApiError;
	if (!isApi || failure.status >= 500) {
		console.error(failure);
		return __("Something went wrong. Please try again.");
	}
	if (failure.isSessionEnded || (failure.isNoAnswer && isEnded.value)) return __("Your sign-in ended.");
	return failure.isNoAnswer ? __("This needs a signal.") : failure.message;
}
