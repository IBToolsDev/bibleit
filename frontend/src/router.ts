// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { createRouter, createWebHistory } from "vue-router";

import Learn from "./screens/Learn.vue";
import Notes from "./screens/Notes.vue";
import Plan from "./screens/Plan.vue";
import Read from "./screens/Read.vue";
import Search from "./screens/Search.vue";
import Today from "./screens/Today.vue";
import { closeSheet, sheet } from "./ui";

/** True while the browser goes back or forward. This listener has to come before the one of the router. */
let isBack = false;
window.addEventListener("popstate", () => {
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

export default router;
