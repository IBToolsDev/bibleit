// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { createRouter, createWebHistory } from "vue-router";

import Group from "./screens/Group.vue";
import Join from "./screens/Join.vue";
import Learn from "./screens/Learn.vue";
import Notes from "./screens/Notes.vue";
import Plan from "./screens/Plan.vue";
import Read from "./screens/Read.vue";
import Search from "./screens/Search.vue";
import Today from "./screens/Today.vue";
import { closeSheet, sheet } from "./ui";

/** True while the browser goes back or forward. This listener has to come before the one of the router. */
let isBack = false;
/** The number that the router gave to the open page in the history. */
let position = -1;
window.addEventListener("popstate", (event) => {
	// From the entry that `openSheet` made for itself. The router would leave the app.
	if (event.state?.position === position) {
		event.stopImmediatePropagation();
		return closeSheet();
	}
	isBack = true;
	window.setTimeout(() => (isBack = false));
});

const router = createRouter({
	history: createWebHistory("/read"),
	routes: [
		{ path: "/search", component: Search },
		{ path: "/notes", component: Notes },
		{ path: "/today", component: Today },
		{ path: "/learn", component: Learn },
		{ path: "/plan/:name", component: Plan, props: true },
		{ path: "/group/:name", component: Group, props: true },
		{ path: "/join/:link", component: Join, props: true },
		{ path: "/plan", redirect: "/today" },
		{ path: "/:address(.*)*", component: Read },
	],
	// Each screen moves to its own place.
	scrollBehavior: () => false,
});

/** Back closes an open sheet and leaves the page as it is. */
router.beforeEach(() => {
	if (!isBack || !sheet.open) return true;
	closeSheet();
	return false;
});

router.afterEach(() => {
	position = window.history.state?.position ?? -1;
});

export default router;
