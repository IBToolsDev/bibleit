// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

function get_bible_row({ code, title, short_title, license, is_here }) {
	const escape = frappe.utils.escape_html;
	const box = `<input type="checkbox" class="mt-1" data-code="${escape(code)}" checked>`;
	const state = `<span class="indicator-pill green">${__("On this site")}</span>`;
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
	const dialog = new frappe.ui.Dialog({
		title: __("Add Bibles"),
		fields: [
			{
				fieldtype: "HTML",
				fieldname: "bibles",
				options: `<p class="text-muted small">${__(
					"The King James Version comes with Bibleit. More Bibles will follow."
				)}</p>${bibles.map(get_bible_row).join("")}`,
			},
		],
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

	function show_count() {
		const count = get_ticked().length;
		const label = count === 1 ? __("Get 1 Bible") : __("Get {0} Bibles", [count]);
		dialog.get_primary_btn().prop("disabled", !count).text(count ? label : __("Get"));
	}

	$bibles.on("change", "input", show_count);
	dialog.show();
	show_count();
}

frappe.listview_settings["Bit Work"] = {
	hide_name_column: true,
	primary_action: () => add_bibles(cur_list),
};
