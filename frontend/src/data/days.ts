// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

// Days as text, such as "2026-12-30", by the clock of this device. Two of them compare as text.

const pad = (part: number) => String(part).padStart(2, "0");

export function getToday(now = new Date()): string {
	return [now.getFullYear(), pad(now.getMonth() + 1), pad(now.getDate())].join("-");
}

/** A day has 24 hours only in UTC. */
const getNumber = (day: string) => Date.parse(`${day}T00:00:00Z`) / 86_400_000;

export function addDays(day: string, count: number): string {
	return new Date((getNumber(day) + count) * 86_400_000).toISOString().slice(0, 10);
}

/** How many days after *from* the day *to* is. */
export const countDays = (from: string, to: string): number => getNumber(to) - getNumber(from);

/** Such as "Tuesday, December 22", or "Dec 22" when it is *short*. A day that is far away has its year too. */
export function getDate(day: string, today: string, language: string, isShort = false): string {
	const look = isShort ? ({ month: "short" } as const) : ({ weekday: "long", month: "long" } as const);
	const year = Math.abs(countDays(today, day)) < 300 ? {} : ({ year: "numeric" } as const);
	return new Date(`${day}T00:00:00Z`).toLocaleDateString(language, { ...look, ...year, day: "numeric", timeZone: "UTC" });
}

/** Such as "Thursday", or "Thursday, January 7" when that is a week away or more. */
export function getDayName(day: string, today: string, language: string): string {
	const date = countDays(today, day) < 7 ? {} : ({ day: "numeric", month: "long" } as const);
	return new Date(`${day}T00:00:00Z`).toLocaleDateString(language, { weekday: "long", ...date, timeZone: "UTC" });
}
