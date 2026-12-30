# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The texts of the app in other languages, in bibleit/locale/. AGENTS.md "Words" says how the files are made."""

import re
from collections import Counter
from io import BytesIO
from pathlib import Path

import frappe
from babel.messages.pofile import read_po
from frappe.tests import IntegrationTestCase

from bibleit.gettext_extractors import extract_plan, extract_vue
from bibleit.library.names import find_passage
from bibleit.tests.test_names import KJV

APP_ROOT = Path(frappe.get_app_source_path("bibleit"))
LOCALE = APP_ROOT / "bibleit" / "locale"
# A language that is ready. Another one may still have gaps, which show in English.
COMPLETE = ("es",)

CALL = re.compile(r"""\b_{1,2}\(\s*(["'`])((?:\\.|(?!\1).)+?)\1""", re.S)
KEPT = re.compile(r"\{\w*\}|</?[A-Za-z]\w*|\n")


def read_texts(name: str) -> dict[str, str]:
	with (LOCALE / name).open("rb") as file:
		return {message.id: message.string for message in read_po(file) if message.id}


def get_source_files() -> list[Path]:
	files = [*(APP_ROOT / "frontend" / "src").rglob("*"), *(APP_ROOT / "bibleit").rglob("*")]
	return [
		file
		for file in files
		if file.suffix in (".ts", ".vue", ".py", ".js", ".html")
		and not file.name.endswith(".test.ts")
		and not {"public", "tests", "gettext_extractors.py"}.intersection(file.parts)
		and file.parent.name != "www"
	]


class TestTranslations(IntegrationTestCase):
	def test_every_text_of_the_code_is_in_the_list(self):
		"""Frappe skips a text with no word about it, such as each one after a template string inside another."""
		listed = read_texts("main.pot")
		missing = {
			f"{file.relative_to(APP_ROOT)}: {text}"
			for file in get_source_files()
			for _quote, text in CALL.findall(file.read_text(encoding="utf-8"))
			if "${" not in text and re.sub(r"\\(.)", r"\1", text) not in listed
		}
		self.assertEqual(missing, set(), "Run bench generate-pot-file and update-po-files.")

	def test_a_complete_language_has_every_text(self):
		listed = set(read_texts("main.pot"))
		for language in COMPLETE:
			with self.subTest(language=language):
				texts = read_texts(f"{language}.po")
				self.assertEqual({text for text in listed if not texts.get(text)}, set())

	def test_a_translation_keeps_what_the_code_fills_in(self):
		for file in LOCALE.glob("*.po"):
			for text, translation in read_texts(file.name).items():
				if translation:
					with self.subTest(language=file.stem, text=text):
						self.assertEqual(Counter(KEPT.findall(text)), Counter(KEPT.findall(translation)))

	def test_an_example_can_be_typed_as_it_stands(self):
		"""A person copies the example in an empty field, and the app has to read it."""
		for language in COMPLETE:
			texts = read_texts(f"{language}.po")
			for text, passages in {
				"John 3:16": ["JHN.3.16"],
				"Mark 4-6; Psalm 4": ["MRK.4-6", "PSA.4"],
			}.items():
				with self.subTest(language=language, text=text):
					typed = texts[text].split(";")
					self.assertEqual([find_passage(one, KJV, language) for one in typed], passages)
			first, last = texts["Romans to Philemon"].split(f" {texts['to']} ")
			with self.subTest(language=language, text="Romans to Philemon"):
				self.assertEqual([find_passage(one, KJV, language) for one in (first, last)], ["ROM", "PHM"])

	def test_extractors(self):
		vue = """<Button :label="__('I can\\'t')" /> {{ __("{0} of
			{1}", [
				one, two]) }} __(`Hello ${name}`)"""
		found = [text for _line, _name, text, _notes in extract_vue(BytesIO(vue.encode()), [], [], {})]
		self.assertEqual(found, ["I can't", "{0} of\n\t\t\t{1}"])

		plan = b'{"title": "John", "about": "A chapter a day", "readings": ["JHN.1"]}'
		found = [text for _line, _name, text, _notes in extract_plan(BytesIO(plan), [], [], {})]
		self.assertEqual(found, ["John", "A chapter a day"])
