# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""Counters of requests that never end.

Frappe's `rate_limit` makes a counter with an end and adds to it in two steps. When the counter ends between the two,
the second step makes one without an end. It grows for weeks, and then nobody behind this address, such as everyone in
the Wi-Fi of a church, can open a chapter any more."""

import frappe


def end_stuck_counters() -> None:
	for counter in frappe.cache.get_keys("rl:bibleit."):
		if frappe.cache.ttl(counter) == -1:
			frappe.cache.delete(counter)
