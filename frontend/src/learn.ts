// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { ref } from "vue";

import { boot } from "@/data/boot";
import { countDays, getDayName } from "@/data/days";
import { today } from "@/data/memory";
import { __ } from "@/data/translate";

/** How often a sheet opened a verse. */
export const openings = ref(0);

export const getLearnRoute = (key: string) => ({ path: "/learn", query: { verse: key } });

/** Such as "today", "tomorrow", "on Thursday" or "on Thursday, January 7". */
export function getDayText(day: string): string {
	const days = countDays(today.value, day);
	if (days <= 0) return __("today");
	return days === 1 ? __("tomorrow") : __("on {0}", [getDayName(day, today.value, boot.lang)]);
}
