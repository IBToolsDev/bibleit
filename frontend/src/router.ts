// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { createRouter, createWebHistory } from "vue-router";

import Notes from "./screens/Notes.vue";
import Plan from "./screens/Plan.vue";
import Read from "./screens/Read.vue";
import Search from "./screens/Search.vue";
import Today from "./screens/Today.vue";

export default createRouter({
	history: createWebHistory("/read"),
	routes: [
		{ path: "/search", component: Search },
		{ path: "/notes", component: Notes },
		{ path: "/today", component: Today },
		{ path: "/plan/:name", component: Plan, props: true },
		{ path: "/plan", redirect: "/today" },
		{ path: "/:address(.*)*", component: Read },
	],
	// Each screen moves to its own place.
	scrollBehavior: () => false,
});
