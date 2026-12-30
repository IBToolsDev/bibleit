// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

/** A tag with its attributes, or the words between two tags. A value in quotes can hold any sign, as the address of a link does. */
const PIECE = /<(\/?)([a-z]\w*)((?:\s+[\w:-]+(?:="[^"]*")?)*\s*|[^<>]*)>|[^<]+/gi;
const SIGNS: Record<string, string> = { amp: "&", lt: "<", gt: ">", quot: '"', nbsp: " " };

/** The words of a formatted note, to show, search and save them as plain text. */
export function getText(note: string): string {
	/** The next number of each open list. A list without numbers has 0. */
	const lists: number[] = [];
	let text = "";
	let isInCell = false;

	for (const [piece, end, tag, attributes] of note.matchAll(PIECE)) {
		if (!tag) {
			text += piece.replace(/&(\w+);/g, (sign, name: string) => SIGNS[name] ?? sign);
			continue;
		}
		const name = tag.toLowerCase();
		if (name === "ul" || name === "ol") {
			if (end) lists.pop();
			else lists.push(name === "ol" ? Number(/\bstart="(\d+)"/.exec(attributes)?.[1] ?? 1) : 0);
		} else if (name === "li" && !end) {
			text += "  ".repeat(Math.min(9, Math.max(0, lists.length - 1))) + getSign(lists, attributes);
		} else if (name === "td" || name === "th") {
			isInCell = !end;
			if (end) text += "\t";
		} else if (name === "hr") {
			text += "* * *\n";
		} else if (name === "br" || name === "tr" || /^(?:p|h[1-6])$/.test(name)) {
			if (end || name === "br") text += isInCell ? " " : "\n";
		}
	}
	const lines = text.replaceAll(" \t", "\t").split("\n");
	return lines.map((line) => line.trimEnd()).join("\n").trimEnd();
}

function getSign(lists: number[], attributes: string): string {
	const checked = /\bdata-checked="(\w+)"/.exec(attributes)?.[1];
	if (checked) return checked === "true" ? "☑ " : "☐ ";
	const number = lists.at(-1);
	if (!number) return "• ";
	lists[lists.length - 1] = number + 1;
	return `${number}. `;
}
