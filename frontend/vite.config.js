// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import vue from "@vitejs/plugin-vue";
import frappeui from "frappe-ui/vite";
import { createHash } from "node:crypto";
import { readFileSync, writeFileSync } from "node:fs";
import { fileURLToPath, URL } from "node:url";
import { defineConfig } from "vite";

const BASE_URL = "/assets/bibleit/frontend/";
const PAGE = "../bibleit/www/read.html";
const SERVICE_WORKER = "../bibleit/www/read-sw.js";
const TEMPLATES = ["head.html", "body.html", "scripture.css"].map((name) => `../bibleit/templates/read/${name}`);

const read = (path) => readFileSync(new URL(path, import.meta.url), "utf8");

export default defineConfig({
	plugins: [
		openingScreen(),
		frappeui({
			frontendRoute: "/read",
			// The page that a phone keeps holds no data of a person: the app asks for its start data itself.
			jinjaBootData: false,
			buildConfig: { outDir: "../bibleit/public/frontend", baseUrl: BASE_URL, indexHtmlPath: PAGE },
		}),
		vue(),
		serviceWorker(),
	],
	resolve: {
		alias: { "@": fileURLToPath(new URL("./src", import.meta.url)) },
	},
});

/** Puts the lamp into index.html, which is there before any file of the app is. */
function openingScreen() {
	const lamp = `<style>${read("./src/drawings/drawings.css")}</style><div class="opening">${read("./src/drawings/lamp.svg")}</div>`;
	return { name: "bibleit-opening-screen", transformIndexHtml: (html) => html.replace("<!-- opening -->", () => lamp) };
}

/** Writes www/read-sw.js from read-sw.js, with the files of this build to keep for use with no signal. */
function serviceWorker() {
	return {
		name: "bibleit-service-worker",
		apply: "build",
		writeBundle: {
			// After Frappe UI's plugin has written PAGE.
			order: "post",
			sequential: true,
			handler(_options, bundle) {
				const files = Object.keys(bundle).filter((file) => file !== "index.html");
				const assets = files.map((file) => BASE_URL + file).sort();
				// The page counts too, or a phone would keep its old one when only the page changed.
				const version = createHash("sha256");
				for (const path of ["./read-sw.js", PAGE, ...TEMPLATES]) version.update(read(path));
				version.update(assets.join("\n"));

				const worker = read("./read-sw.js")
					.replace('const VERSION = "dev";', `const VERSION = "${version.digest("hex").slice(0, 12)}";`)
					.replace("const ASSETS = [];", `const ASSETS = ${JSON.stringify(assets, null, "\t")};`);
				if (/\{[{%#]/.test(worker)) throw new Error("read-sw.js holds Jinja, which Frappe would render");
				writeFileSync(new URL(SERVICE_WORKER, import.meta.url), worker);
			},
		},
	};
}
