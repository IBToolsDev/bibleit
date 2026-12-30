// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { reactive } from "vue";

import { get, getSessionUser, request, send } from "./api";
import { GUEST } from "./phone";
import { keep, readKept } from "./settings";

const KEPT = "bibleit-person";

/** Whose notes the app shows. An ended session is not another person: whoever signed in last stays until they sign
 * out or somebody else signs in. */
export const person = reactive({ user: GUEST, full_name: "", ...readKept<object>(KEPT) });

/** Take whoever is signed in now. True when that is somebody else than before. */
export function readSession(): boolean {
	const user = getSessionUser();
	if (!user || user === GUEST || user === person.user) return false;
	Object.assign(person, { user, full_name: getCookie("full_name") });
	keep(KEPT, person);
	return true;
}

const getCookie = (name: string) => {
	const cookie = document.cookie.split("; ").find((one) => one.startsWith(`${name}=`));
	return cookie ? decodeURIComponent(cookie.slice(name.length + 1)) : "";
};

export const hasSession = () => person.user !== GUEST && getSessionUser() === person.user;

let token: { user: string; value: string } | undefined;

/** The token that Frappe wants with each change, or nothing when somebody else is signed in. */
export async function getToken(isNew = false): Promise<string | undefined> {
	if (isNew || token?.user !== getSessionUser()) {
		const { user, csrf_token } = await get<{ user: string; csrf_token: string }>("member.get_session");
		token = { user, value: csrf_token };
	}
	return token?.user === person.user ? token.value : undefined;
}

/** Sign in with a password. False when Frappe wants more, such as a code: then its own page has to do it. */
export async function signIn(email: string, password: string): Promise<boolean> {
	await send("POST", "method/login", { usr: email, pwd: password });
	return ![GUEST, ""].includes(getSessionUser());
}

/** End the session, if there is a signal, and forget the person. */
export async function signOut(): Promise<void> {
	await request("method/logout", { method: "POST", headers: { "X-Frappe-CSRF-Token": (await getToken().catch(() => "")) ?? "" } });
}

export function forgetPerson(): void {
	Object.assign(person, { user: GUEST, full_name: "" });
	keep(KEPT, null);
}

/** Frappe's own page, with the way back to this screen. */
export function getSignInPage(part = ""): string {
	return `/login?redirect-to=${encodeURIComponent(window.location.pathname + window.location.search)}${part}`;
}
