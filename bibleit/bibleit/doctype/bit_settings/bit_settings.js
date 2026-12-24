// This source code is freely given for the sake of the gospel (Matthew 10:8)
// and is licensed under MIT No Attribution (MIT-0).

function get_account_row({ is_ready, title, text, button, route }) {
	return `<div class="d-flex flex-wrap align-items-center py-3 border-bottom" style="gap: var(--margin-md)">
		<span class="indicator-pill ${is_ready ? "green" : "orange"} no-indicator-dot">
			${is_ready ? __("Ready") : __("To do")}
		</span>
		<div style="flex: 1 1 220px"><div>${title}</div><div class="text-muted">${text}</div></div>
		<a class="btn btn-default btn-sm" href="/desk/${route}">${button}</a>
	</div>`;
}

function get_sign_up_row(is_ready) {
	return get_account_row({
		is_ready,
		title: is_ready ? __("Everyone can sign up") : __("Nobody can sign up yet"),
		text: is_ready
			? __("Turn on Disable signups in Website Settings to stop that.")
			: __("Turn off Disable signups in Website Settings, or add the people yourself, each with a password."),
		button: __("Open Website Settings"),
		route: "website-settings",
	});
}

function get_email_row(is_ready) {
	return get_account_row({
		is_ready,
		title: is_ready ? __("This site can send email") : __("This site cannot send email yet"),
		text: is_ready
			? __("People can confirm a new account, and get a new password.")
			: __("Without it nobody can confirm a new account, or get a new password."),
		button: __("Open Email Accounts"),
		route: "email-account",
	});
}

function get_address_row({ address, qr_code }) {
	return `<div class="d-flex flex-wrap align-items-center py-3" style="gap: var(--margin-md)">
		<img src="${qr_code}" alt="${__("QR code of the address")}" width="116" class="bg-white border rounded p-1">
		<div>
			<div class="text-muted small">${__("The address for your people")}</div>
			<div class="mb-2">${frappe.utils.escape_html(address)}</div>
			<button class="btn btn-default btn-sm copy-address">${__("Copy")}</button>
			<button class="btn btn-default btn-sm print-qr-code">${__("Print the QR code")}</button>
		</div>
	</div>`;
}

function print_qr_code({ address, qr_code }) {
	const page = window.open("");
	page.document.write(`<title>Bibleit</title><center style="font: 24px sans-serif">
		<img src="${qr_code}" width="400" onload="print()"><p>${frappe.utils.escape_html(address)}</p></center>`);
	page.document.close();
}

frappe.ui.form.on("Bit Settings", {
	refresh(frm) {
		const people = frm.doc.__onload.people;
		const help = __(
			"Reading needs no account. People need one to keep their notes and plans when they change phones, and to join a group."
		);
		const $people = frm.get_field("people").$wrapper;
		$people.html(
			`<p class="text-muted">${help}</p>` +
				get_sign_up_row(people.can_sign_up) +
				get_email_row(people.can_send_email) +
				get_address_row(people)
		);
		$people.find(".copy-address").on("click", () => frappe.utils.copy_to_clipboard(people.address));
		$people.find(".print-qr-code").on("click", () => print_qr_code(people));
	},
});
