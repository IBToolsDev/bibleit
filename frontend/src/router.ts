// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { createRouter, createWebHistory } from "vue-router";

import Read from "./screens/Read.vue";
import Search from "./screens/Search.vue";

export default createRouter({
	history: createWebHistory("/read"),
	routes: [
		{ path: "/search", component: Search },
		{ path: "/:address(.*)*", component: Read },
	],
	// Each screen moves to its own place.
	scrollBehavior: () => false,
});
