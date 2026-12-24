// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import type { App } from "vue";

let messages: Record<string, string> = {};

/** Use the translations of the start data (boot.ts sets them before the app mounts). */
export function setTranslations(translations: Record<string, string>): void {
	messages = translations;
}

/** Translate *text* the way Frappe's __() does, and put *values* in the place of {0}, {1} and so on. */
export function __(text: string, values: (string | number)[] = []): string {
	return (messages[text] || text).replace(/{(\d+)}/g, (sign, index) => String(values[index] ?? sign));
}

/** The Vue plugin that gives every template __(). */
export const translation = {
	install(app: App) {
		app.config.globalProperties.__ = __;
	},
};

declare module "vue" {
	interface ComponentCustomProperties {
		__: typeof __;
	}
}
