// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

function get_bible_row({ code, title, short_title, license, is_here }, is_ticked) {
	const escape = frappe.utils.escape_html;
	const checked = is_ticked ? "checked" : "";
	const box = `<input type="checkbox" class="mt-1" data-code="${escape(code)}" ${checked}>`;
	const state = `<span class="indicator-pill green text-nowrap">${__("On this site")}</span>`;
	return `<label class="d-flex align-items-start py-2 mb-0" style="gap: var(--margin-sm)">
		${is_here ? "" : box}
		<span class="flex-fill">
			<span class="d-block">${escape(title)}</span>
			<span class="d-block text-muted small">${escape(short_title)} · ${escape(__(license))}</span>
		</span>
		${is_here ? state : ""}
	</label>`;
}

async function add_bibles(listview) {
	const bibles = await frappe.xcall("bibleit.api.library.get_catalog", {}, "GET");
	// A new site begins with one Bible and the related passages. Whoever adds anything else chooses it.
	const first = bibles.find(({ kind }) => kind === "Bible");
	const has_bible = bibles.some(({ kind, is_here }) => kind === "Bible" && is_here);
	const is_ticked = (bible) => bible.kind === "Cross-references" || (bible === first && !has_bible);
	const rows = bibles.map((bible) => get_bible_row(bible, is_ticked(bible)));

	const dialog = new frappe.ui.Dialog({
		title: __("Add Bibles"),
		fields: [
			{
				fieldtype: "HTML",
				fieldname: "bibles",
				options: `<p class="text-muted small">${__(
					"These Bibles come with Bibleit, and so do related passages, topics, study notes and a Bible dictionary. You can add more later."
				)}</p>${rows.join("")}`,
			},
		],
		secondary_action_label: __("Use your own file"),
		secondary_action() {
			dialog.hide();
			frappe.ui.form.make_quick_entry("Bit Work", () => listview.refresh());
		},
		primary_action_label: __("Get"),
		async primary_action() {
			await frappe.call({
				method: "bibleit.api.library.add_works",
				args: { codes: get_ticked() },
				btn: dialog.get_primary_btn(),
			});
			dialog.hide();
			frappe.show_alert(__("The text is on its way. This takes less than a minute."));
			listview.refresh();
		},
	});
	const $bibles = dialog.get_field("bibles").$wrapper;
	const get_ticked = () =>
		$bibles
			.find("input:checked")
			.get()
			.map((box) => box.dataset.code);

	const update_button = () => dialog.get_primary_btn().prop("disabled", !get_ticked().length);

	$bibles.on("change", "input", update_button);
	dialog.show();
	update_button();
}

frappe.listview_settings["Bit Work"] = {
	hide_name_column: true,
	primary_action: () => add_bibles(cur_list),
};
