// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import { createRouter, createWebHistory } from "vue-router";

import Read from "./screens/Read.vue";

export default createRouter({
	history: createWebHistory("/read"),
	routes: [{ path: "/:address(.*)*", component: Read }],
	// Read.vue moves to the verse of the address.
	scrollBehavior: () => false,
});
