// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

import preset, { content } from "frappe-ui/tailwind";

export default {
	presets: [preset],
	content: [...content, "./index.html", "./src/**/*.{vue,ts}"],
	theme: {
		extend: {
			// The one accent: the red of the Bibleit mark (bibleit/templates/read/head.html).
			colors: { accent: "var(--accent)" },
		},
	},
};
