// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { ref } from "vue";

interface Body {
	message?: unknown;
	data?: unknown;
	exc_type?: string;
	exception?: string;
	session_expired?: number;
	_server_messages?: string;
}

/** A request that failed: the HTTP status, or 0 when no answer came in time, and the type of Frappe's exception. */
export class ApiError extends Error {
	constructor(
		message: string,
		readonly status: number,
		readonly type = "",
		readonly isSessionEnded = false,
	) {
		super(message);
		this.name = "ApiError";
	}

	get isNoAnswer(): boolean {
		return this.status === 0;
	}
}

/** True while the browser has no network connection. */
export const isOffline = ref(!navigator.onLine);
window.addEventListener("online", () => (isOffline.value = false));
window.addEventListener("offline", () => (isOffline.value = true));

/** Whether a reload would bring this page back, from the worker or from the site. */
export async function hasPage(): Promise<boolean> {
	const page = "/read?shell";
	if (await globalThis.caches?.match(page).catch(() => undefined)) return true;
	return fetch(page).then(
		(response) => response.ok,
		() => false,
	);
}

/** Ask one of our functions, such as "library.get_chapters". After *seconds* with no whole answer it gives up. */
export async function get<T>(method: string, params: Record<string, string> = {}, seconds = 20): Promise<T> {
	return (await request(`method/bibleit.api.${method}?${new URLSearchParams(params)}`, {}, seconds)).message as T;
}

/** Any request to /api/. The answer is its whole body. */
export async function request(path: string, init: RequestInit = {}, seconds = 20): Promise<Body> {
	const signal = AbortSignal.timeout(seconds * 1000);
	let response: Response;
	let body: Body;
	try {
		response = await fetch(`/api/${path}`, { ...init, headers: { Accept: "application/json", ...init.headers }, signal });
		body = await response.json();
	} catch (error) {
		// A page of a proxy or of a hotel's Wi-Fi, which is no JSON, counts as no answer too.
		throw new ApiError(String(error), 0);
	}
	if (response.ok) return body;
	const isEnded = Boolean(body.session_expired) || ([401, 403].includes(response.status) && getSessionUser() === "Guest");
	throw new ApiError(getMessage(body) || `${path.split("?")[0]}: ${response.status}`, response.status, body.exc_type, isEnded);
}

/** Send values with the token that Frappe asks for. With *isLast* the request outlives the page. */
export function send(method: "POST" | "PUT", path: string, values: object, token = "", isLast = false): Promise<Body> {
	const headers = { "Content-Type": "application/json", "X-Frappe-CSRF-Token": token };
	return request(path, { method, headers, body: JSON.stringify(values), keepalive: isLast });
}

/** Who is signed in, from the cookie that Frappe sends with each answer: "Guest", or "" before the first answer. */
export function getSessionUser(): string {
	const cookie = document.cookie.split("; ").find((one) => one.startsWith("user_id="));
	return cookie ? decodeURIComponent(cookie.slice("user_id=".length)) : "";
}

/** The first message of the server for the person, without markup. */
function getMessage(body: Body): string {
	let message = body.exception?.replace(/^[\w.]+: /, "") ?? "";
	try {
		message = JSON.parse(JSON.parse(body._server_messages ?? "[]")[0]).message || message;
	} catch {
		// No message, or one that is not JSON.
	}
	return new DOMParser().parseFromString(message, "text/html").body.textContent?.trim() ?? "";
}
