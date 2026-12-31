# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The page /read and every address under it, for anyone and with no JavaScript.

/read/kjv/JHN.10.11-18 is a passage in one Bible, /read/JHN.10 is one in the person's own Bible, /read/kjv lists the
books, /read/plan/john-21 lists the readings of a plan, /read/join/<key> invites into a group, and /read alone begins
with John 1. The own Bible is the one that a signed-in person chose, else the one where they stopped, else the one for
new readers.

The build of the app (frontend/) writes read.html. Its page includes templates/read/head.html and body.html, so the
words are there before the app is. /read?shell is the same page without words: the phone keeps it, and the app draws
every address into it.
"""

import re
from urllib.parse import quote

import frappe
from frappe import _
from frappe.utils import cstr
from frappe.utils.jinja_globals import is_rtl

from bibleit.api.groups import get_invitation
from bibleit.api.member import get_place
from bibleit.library import get_bibles
from bibleit.library.names import find_passage, get_chapter_title, get_reference
from bibleit.library.words import get_verses
from bibleit.passages import OUR_WORDS, Passage, read_passage
from bibleit.plans import SHIPPED

no_cache = 1
sitemap = 0

VERSE = re.compile(r'<span data-v="([^"]+)">')


def get_context(context):
	path = (frappe.form_dict.app_path or "").strip("/ ")
	# Only the app can search, has the notes and knows what a person reads.
	if (
		"shell" in frappe.request.args
		or path in ("search", "notes", "today", "learn", "plan")
		or path.startswith("group/")
	):
		context.update({"view": "shell", "title": "Bibleit"})
	else:
		context.update(get_page(path))
	context.language = frappe.local.lang
	context.direction = "rtl" if is_rtl() else "ltr"


def get_page(path: str) -> dict:
	"""What the address shows. Raises frappe.Redirect for a passage that somebody typed in their own way."""
	bibles = {bible["name"]: bible for bible in get_bibles(frappe.session.user)}
	is_guest = frappe.session.user == "Guest"
	if not bibles:
		# A plan and an invitation need no Bible in the app.
		if path.startswith(("plan/", "join/")):
			return {"view": "shell", "title": "Bibleit"}
		return {
			"view": "empty",
			"title": _("This site has no Bible for guests yet")
			if is_guest
			else _("This site has no Bible yet"),
			"is_guest": is_guest,
			"can_add": frappe.has_permission("Bit Work", "create"),
		}

	place = get_place()
	chosen = bibles.get(place["bible"]) or bibles.get(place.get("work"))
	for_new_readers = bibles.get(frappe.db.get_single_value("Bit Settings", "starting_bible"))
	if not (path or chosen or for_new_readers) and len(bibles) > 1:
		return get_question(bibles.values())
	of_guests = for_new_readers or next(iter(bibles.values()))
	own = chosen or of_guests

	first, _slash, rest = path.partition("/")
	if first == "plan":
		page = get_plan_page(own, rest)
	elif first == "join":
		page = get_invitation_page(own, rest)
	elif first in bibles:
		page = get_passage_page(bibles[first], rest) if rest else get_books_page(bibles[first])
	elif rest:
		page = get_missing_bible_page(own, first, rest)
	elif path:
		page = get_passage_page(own, path, is_named=False)
	else:
		page = get_start_page(own)

	# A search engine comes as a guest.
	if page["view"] == "chapter" and page["bible"] == of_guests and not page.get("message"):
		page["is_listed"] = frappe.db.get_single_value("Bit Settings", "list_in_search_engines")
	return page


def get_question(bibles) -> dict:
	bibles = sorted(bibles, key=lambda bible: bible["title"])
	return {"view": "question", "title": _("Which Bible do you read?"), "bibles": bibles}


def get_books_page(bible: dict) -> dict:
	return {"view": "books", "title": bible["title"], "bible": bible}


def get_plan_page(bible: dict, name: str) -> dict:
	"""The readings of a plan, with the names that *bible* has for them. Whoever has the address may see it."""
	plan = frappe.db.get_value("Bit Plan", name, ["title", "about", "pace", "readings"], as_dict=True)
	if not plan:
		return {"view": "no_plan", "title": _("This plan is no longer here"), "http_status_code": 404}

	label = _("Week {0}") if plan.pace == "Week" else _("Day {0}")
	steps = [
		{
			"label": label.format(number),
			"passages": [(text, get_reference(bible, read_passage(text))) for text in line.split()],
		}
		for number, line in enumerate(plan.readings.splitlines(), 1)
	]
	title, about = plan.title, cstr(plan.about)
	if name in SHIPPED:
		title, about = _(title), _(about)
	return {"view": "plan", "title": title, "about": about, "steps": steps}


def get_invitation_page(bible: dict, key: str) -> dict:
	"""What a group reads and learns, for whoever has its link."""
	try:
		invitation = get_invitation(key)
	except frappe.DoesNotExistError as error:
		frappe.clear_last_message()
		return {"view": "message", "title": str(error), "http_status_code": 404}

	verse = invitation["verse"]
	passages = [*invitation["reading"].split(), *([verse["passage"]] if verse else [])]
	links = [(text, get_reference(bible, read_passage(text))) for text in passages]
	return {
		"view": "invitation",
		"title": invitation["title"],
		"leaders": invitation["leaders"],
		"links": links,
	}


def get_start_page(bible: dict, message: str | None = None, link: dict | None = None) -> dict:
	"""John 1, or the first chapter of a Bible without John. With a message, the address had a fault."""
	books = {book["code"]: book for book in bible["books"]}
	book = books.get("JHN") or bible["books"][0]
	page = get_chapter_page(bible, read_passage(f"{book['code']}.{next(iter(book['last_verses']))}"))
	if message:
		page |= {"message": message, "link": link, "http_status_code": 404}
	return page


def get_missing_bible_page(own: dict, code: str, rest: str) -> dict:
	if code in OUR_WORDS or not re.fullmatch(r"[a-z0-9_-]{1,40}", code) or not read_passage(rest):
		return get_start_page(own, _("We could not read this address."))

	message = _("This link is for the {0}, which is not on this site.")
	if frappe.session.user == "Guest":
		message = _(
			"This link is for the {0}. This site does not have it, or you need to sign in to read it."
		)
	label = _("Open it in the {0}").format(own["short_title"])
	return get_start_page(
		own, message.format(code.upper()), {"href": f"/read/{own['name']}/{rest}", "label": label}
	)


def get_passage_page(bible: dict, text: str, is_named: bool = True) -> dict:
	"""The page of a passage. *is_named*: the address names the Bible."""
	first_chapters = {book["code"]: next(iter(book["last_verses"])) for book in bible["books"]}
	passage = read_passage(f"{text}.{first_chapters[text]}" if text in first_chapters else text)
	if not passage:
		found = find_passage(text, bible, frappe.local.lang)
		if not found:
			return get_start_page(bible, _("We could not read this address."))
		frappe.local.flags.redirect_location = (
			f"/read/{bible['name']}/{found}" if is_named else f"/read/{found}"
		)
		raise frappe.Redirect(302)

	return get_chapter_page(bible, passage) or get_start_page(
		bible, _("The {0} has no such passage.").format(bible["short_title"])
	)


def get_chapter_page(bible: dict, passage: Passage) -> dict | None:
	"""The chapter where the passage starts, with its verses marked. None when the Bible does not have them."""
	chapters = [(book, int(number)) for book in bible["books"] for number in book["last_verses"]]
	place = next(
		(
			place
			for place, (book, number) in enumerate(chapters)
			if (book["code"], number) == (passage.book, passage.chapter)
		),
		None,
	)
	if place is None:
		return None

	book, number = chapters[place]
	last_verse = book["last_verses"][str(number)]
	if passage.verse and passage.verse > last_verse:
		return None

	name = f"{passage.book}.{number}"
	content = frappe.db.get_value("Bit Part", f"{bible['name']}/{name}", "content")
	verses = get_verses(content)
	message, marked = None, {}
	if passage.verse:
		last = passage.last_verse if passage.last_chapter == number else last_verse
		content, marked = mark_verses(content, passage.verse, last), pick_verses(verses, passage.verse, last)
		if not marked:
			# Some Bibles leave out a verse that older copies lack, such as John 5:4.
			message = _("The {0} has no such passage.").format(bible["short_title"])

	return {
		"view": "chapter",
		"title": get_chapter_title(bible, book, number),
		"reference": get_reference(bible, passage),
		"bible": bible,
		"chapter": name,
		"content": content,
		"message": message,
		"has_mark": bool(marked),
		# The sign of a new paragraph belongs to the printed page.
		"preview": " ".join((marked or verses).values()).replace("\u00b6 ", "")[:200],
		"address": frappe.utils.get_url(f"/read/{bible['name']}/{name}"),
		"previous": get_link(bible, chapters, place - 1),
		"next": get_link(bible, chapters, place + 1),
	}


def get_link(bible: dict, chapters: list, place: int) -> dict | None:
	if not 0 <= place < len(chapters):
		return None
	book, number = chapters[place]
	return {
		"href": f"/read/{quote(bible['name'])}/{book['code']}.{number}",
		"label": get_chapter_title(bible, book, number),
	}


def is_in(verse: str, first: int, last: int) -> bool:
	"""Whether a verse such as "3", or a joined one such as "29-30", is a part of the passage."""
	start, _hyphen, end = verse.partition("-")
	return int(start) <= last and int(end or start) >= first


def pick_verses(verses: dict[str, str], first: int, last: int) -> dict[str, str]:
	return {verse: words for verse, words in verses.items() if is_in(verse, first, last)}


def mark_verses(content: str, first: int, last: int) -> str:
	"""Give the verses of the passage a class, and the first of them the anchor that the page links to."""
	anchor = ' id="passage"'

	def mark(match: re.Match) -> str:
		nonlocal anchor
		if not is_in(match[1], first, last):
			return match[0]
		start, anchor = f'<span class="is-passage"{anchor}', ""
		return match[0].replace("<span", start)

	return VERSE.sub(mark, content)
