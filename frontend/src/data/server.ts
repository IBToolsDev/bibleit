// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { ref } from "vue";

import { ApiError, getSessionUser, send } from "./api";
import { getToken, hasSession, person } from "./person";
import { type Answer, GUEST } from "./phone";

// What the records of the person need to talk with the server: notes.ts, plans.ts and memory.ts.

/** The session of the person ended, so nothing is sent until they sign in again. */
export const isEnded = ref(false);

/** What an answer of the server means for a change that waits. */
export async function answer<T>(work: () => Promise<T>): Promise<Answer<T>> {
	try {
		return { kind: "ok", value: await work() };
	} catch (error) {
		if (!(error instanceof ApiError)) throw error;
		const { status, type, message, isSessionEnded } = error;
		if (isSessionEnded) isEnded.value = true;
		if (isSessionEnded || [0, 401, 408, 429].includes(status)) return { kind: "later" };
		if (status >= 500) return { kind: "held" };
		if (status === 409 || type === "TimestampMismatchError") return { kind: "there" };
		if (status === 404) return { kind: "gone" };
		return { kind: "refused", reason: message };
	}
}

/** Send a change. When the token belongs to an older session, get the new one and send it once more. */
export async function change<T>(method: "POST" | "PUT", path: string, values: object): Promise<T> {
	const sendWith = async (isNew: boolean) => {
		const token = await getToken(isNew);
		// Somebody else is signed in now. Their account must not get this.
		if (token === undefined) throw new ApiError("", 0);
		return (await send(method, path, values, token)) as T;
	};
	return sendWith(false).catch((error) => {
		if (error instanceof ApiError && error.type === "CSRFTokenError") return sendWith(true);
		throw error;
	});
}

/* One task at a time, in all windows of this browser. A page without HTTPS has no locks and only its own queue. */

const queues = new Map<string, Promise<unknown>>();
export function runAlone<T>(name: string, task: () => Promise<T>): Promise<T> {
	if (navigator.locks) return navigator.locks.request(name, task) as Promise<T>;
	const run = (queues.get(name) ?? Promise.resolve()).then(task);
	queues.set(
		name,
		run.catch(() => {}),
	);
	return run;
}

/** What sends the changes that wait and takes what changed elsewhere. A call during a run starts one more run after it. */
export function makeSync(name: string, run: () => Promise<void>): () => void {
	let running: Promise<void> | undefined;
	let isWanted = false;
	const runWhileWanted = async () => {
		while (isWanted) {
			isWanted = false;
			await runAlone(name, run);
		}
	};
	return () => {
		isWanted = true;
		running ??= runWhileWanted()
			.catch(console.error)
			.finally(() => (running = undefined));
	};
}

/** Call a method of `bibleit.api` that changes something. */
export async function call<T>(method: string, values: object): Promise<T> {
	return (await change<{ message: T }>("POST", `method/bibleit.api.${method}`, values)).message;
}

/** The name of a new record. A page without HTTPS has no crypto.randomUUID. */
export function makeName(): string {
	const bytes = crypto.getRandomValues(new Uint8Array(16));
	bytes[6] = (bytes[6] & 0x0f) | 0x40;
	bytes[8] = (bytes[8] & 0x3f) | 0x80;
	const hex = Array.from(bytes, (byte) => byte.toString(16).padStart(2, "0")).join("");
	return hex.replace(/(.{8})(.{4})(.{4})(.{4})(.{12})/, "$1-$2-$3-$4-$5");
}

/** Whether the person can send now. A phone that closed the browser forgets the cookie that names them and stays signed
 * in: any answer brings it back. */
export async function canSend(): Promise<boolean> {
	if (person.user === GUEST) return false;
	if (!getSessionUser()) await answer(() => getToken(true));
	isEnded.value = getSessionUser() === GUEST;
	return hasSession();
}
