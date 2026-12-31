# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""Translation extraction that Frappe's own extractors miss (see babel_extractors.csv)."""

import json
import re

# __("...") in a .vue file. Frappe's own reads a call only when it fits on one line and its text has no escaped quote.
VUE_CALL = re.compile(r"""\b__\(\s*(?P<quote>["'`])(?P<message>(?:\\.|(?!(?P=quote)).)*?)(?P=quote)""", re.S)
ESCAPE = re.compile(r"\\(.)", re.S)


def extract_vue(fileobj, keywords, comment_tags, options):
	"""The first argument of each `__()` call in a Vue file."""
	code = fileobj.read().decode("utf-8")
	for match in VUE_CALL.finditer(code):
		message = match.group("message")
		if match.group("quote") == "`" and "${" in message:
			continue
		yield code.count("\n", 0, match.start()) + 1, "_", ESCAPE.sub(r"\1", message), []


def extract_plan(fileobj, keywords, comment_tags, options):
	"""The title of a reading plan that ships, and the line about it."""
	plan = json.loads(fileobj.read().decode("utf-8"))
	for key in ("title", "about"):
		yield 1, "_", plan[key], []


def extract_catalog(fileobj, keywords, comment_tags, options):
	"""The credit of each work that a site can add, and of its recordings."""
	for work in json.loads(fileobj.read().decode("utf-8")):
		for credited in (work, *work.get("recordings", [])):
			yield 1, "_", credited["credit"], []
