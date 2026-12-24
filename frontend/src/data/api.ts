// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { ref } from "vue";

/** A request that failed: the HTTP status, or 0 when no answer came in time. */
export class ApiError extends Error {
	constructor(
		message: string,
		readonly status: number,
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

/** Ask one of our functions, such as "library.get_chapters". After *seconds* with no whole answer it gives up. */
export async function get<T>(method: string, params: Record<string, string> = {}, seconds = 20): Promise<T> {
	const url = `/api/method/bibleit.api.${method}?${new URLSearchParams(params)}`;
	const signal = AbortSignal.timeout(seconds * 1000);

	let response: Response;
	let body: { message: T };
	try {
		response = await fetch(url, { headers: { Accept: "application/json" }, signal });
		body = await response.json();
	} catch (error) {
		// A page of a proxy or of a hotel's Wi-Fi, which is no JSON, counts as no answer too.
		throw new ApiError(String(error), 0);
	}
	if (!response.ok) throw new ApiError(`${method}: ${response.status}`, response.status);
	return body.message;
}
