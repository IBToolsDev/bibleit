<!-- This source code is freely given for the sake of the gospel (Matthew 10:8)
and is licensed under MIT No Attribution (MIT-0). -->

<template>
	<!-- Frappe UI's editor. It is a file of its own, because only a person who opens a note needs it. -->
	<Editor ref="own" v-slot="{ editor }" :model-value="first" :extensions="extensions" :placeholder="__('Your own words')" @change="(value) => emit('type', String(value))" @transaction="(now) => (isInTable = now.isActive('table'))">
		<EditorContent id="note-box" class="note-box" role="textbox" aria-multiline="true" :aria-label="__('Note')" dir="auto" />
		<Teleport defer to="#note-tools">
			<div ref="bar" role="toolbar" :aria-label="__('Format')" class="note-tools" data-no-sheet-drag>
				<EditorFixedMenu :editor="editor" :items="isInTable ? [...tableTools, ...tools] : tools" size="sm" />
			</div>
		</Teleport>
	</Editor>
</template>

<script setup lang="ts">
import type { MenuItem, TiptapEditor } from "frappe-ui/editor";
import {
	AlignCenter,
	AlignLeft,
	AlignRight,
	Blockquote,
	Bold,
	BulletList,
	Color,
	Editor,
	EditorContent,
	EditorFixedMenu,
	FontColor,
	FontHighlight,
	H2,
	H3,
	Heading,
	Highlight,
	InsertLink,
	InsertTable,
	Italic,
	Link,
	OrderedList,
	Placeholder,
	Redo,
	Separator,
	StarterKit,
	Strike,
	Table,
	TableAddColumnAfter,
	TableAddRowAfter,
	TableCell,
	TableDelete,
	TableDeleteColumn,
	TableDeleteRow,
	TableHeader,
	TableRow,
	TableSelectionOverlay,
	TaskItem,
	TaskList,
	TextAlign,
	TextStyle,
	Undo,
} from "frappe-ui/editor";
import { onMounted, onUnmounted, ref, watch } from "vue";

import { __ } from "@/data/translate";

const props = defineProps<{ note: string }>();
/** Only the first text. What comes later is what the person types here, and must not come back into the editor. */
const first = props.note;
const emit = defineEmits<{ type: [note: string] }>();

/** A browser reads at most 1,000 columns for one cell. A larger number would hold up the page. */
function getCellAttributes(this: { parent?: () => Record<string, object> }): Record<string, object> {
	return {
		...this.parent?.(),
		colspan: { default: 1, parseHTML: (cell: HTMLTableCellElement) => cell.colSpan },
		rowspan: { default: 1, parseHTML: (cell: HTMLTableCellElement) => Math.min(cell.rowSpan, 1000) },
	};
}

/** What a person typed or pasted stays as it is: spaces before the lines of a poem, stars, lines. Only lists and links make themselves. */
const Plain = Placeholder.extend({
	onBeforeCreate() {
		Object.assign(this.editor.options, {
			parseOptions: { preserveWhitespace: "full" },
			enableInputRules: ["bulletList", "orderedList", "taskItem"],
			enablePasteRules: ["link"],
		});
	},
});

const extensions = [
	// The heading of the kit gives each heading an id for a table of contents, and so changes a note that somebody only opens.
	StarterKit.configure({ heading: false }),
	Heading.configure({ levels: [2, 3] }),
	Plain,
	// Only the address of a link. A class that comes with pasted words could lay it over the whole page.
	Link.extend({
		addAttributes() {
			return { href: (this.parent!() as Record<string, object>).href };
		},
	}).configure({ HTMLAttributes: { target: "_blank", rel: "noopener noreferrer" } }),
	TaskList,
	TaskItem.configure({ a11y: { checkboxLabel: (node) => __("Done: {0}", [node.textContent]) } }),
	TextStyle,
	Color,
	Highlight,
	TextAlign,
	Table,
	TableRow,
	TableHeader.extend({ addAttributes: getCellAttributes }),
	TableCell.extend({ addAttributes: getCellAttributes }),
	TableSelectionOverlay,
];

const tools: MenuItem[] = [
	{ ...Bold, label: __("Bold") },
	{ ...Italic, label: __("Italic") },
	{
		label: __("Underline"),
		icon: "lucide-underline",
		action: (editor) => editor.chain().focus().toggleUnderline().run(),
		isActive: (editor) => editor.isActive("underline"),
	},
	{ ...H2, label: __("Heading"), icon: "lucide-heading" },
	{ ...BulletList, label: __("List") },
	{ ...OrderedList, label: __("Numbered list") },
	{
		label: __("Checklist"),
		icon: "lucide-list-checks",
		action: (editor) => editor.chain().focus().toggleTaskList().run(),
		isActive: (editor) => editor.isActive("taskList"),
	},
	{ ...Blockquote, label: __("Quote") },
	{ ...FontHighlight, label: __("Marker") },
	{ ...FontColor, label: __("Color of the words") },
	{ ...InsertLink, label: __("Link"), isDisabled: (editor: TiptapEditor) => editor.state.selection.empty && !editor.isActive("link") },
	// Without its button it asks for no size. The tools for a table add rows and columns.
	{ ...InsertTable, label: __("Table"), action: (editor) => InsertTable.action(editor), isDisabled: (editor: TiptapEditor) => editor.isActive("table") },
	{ ...H3, label: __("Smaller heading") },
	{ ...Strike, label: __("Strike through") },
	{ ...AlignLeft, label: __("To the left") },
	{ ...AlignCenter, label: __("In the middle") },
	{ ...AlignRight, label: __("To the right") },
	Separator,
	{ ...Undo, label: __("Undo") },
	{ ...Redo, label: __("Redo") },
];

/** They come first while a person writes in a table. */
const tableTools: MenuItem[] = [
	{ ...TableAddRowAfter, label: __("Add a row"), icon: "lucide-between-horizontal-start" },
	{ ...TableAddColumnAfter, label: __("Add a column"), icon: "lucide-between-vertical-start" },
	{ ...TableDeleteRow, label: __("Delete the row"), icon: "lucide-fold-vertical" },
	{ ...TableDeleteColumn, label: __("Delete the column"), icon: "lucide-fold-horizontal" },
	{ ...TableDelete, label: __("Delete the table") },
	Separator,
];
const bar = ref<HTMLElement>();
const isInTable = ref(false);
watch(isInTable, () => bar.value?.scrollTo({ left: 0 }), { flush: "post" });

/* A tap in a small window, such as that of a link, must not take the keys away first: the window would move under the thumb. */
function holdKeys(event: MouseEvent): void {
	const target = event.target as HTMLElement;
	if (target.closest(".editor-popover") && !target.closest("input")) event.preventDefault();
}
document.addEventListener("mousedown", holdKeys);
onUnmounted(() => document.removeEventListener("mousedown", holdKeys));

const own = ref<InstanceType<typeof Editor>>();
// An empty note wants words at once. Over one that is there, the keys would cover what a person wants to read.
onMounted(() => !first && requestAnimationFrame(() => own.value?.editor?.commands.focus()));
</script>
