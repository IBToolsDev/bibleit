// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

frappe.ui.form.on("Bit Work", {
	refresh(frm) {
		// Nobody types in a Bible: the list has the window that adds one.
		if (frm.is_new()) {
			frappe.set_route("List", "Bit Work");
			return;
		}

		if (frm.doc.status !== "Ready") {
			frm.add_custom_button(__("Try again"), async () => {
				await frappe.call("bibleit.api.library.load_again", { work: frm.doc.name });
				frappe.show_alert(__("The text is on its way. This takes less than a minute."));
			});
		}
	},
});
