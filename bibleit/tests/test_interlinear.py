# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The rows are from the files of STEPBible.org (CC BY 4.0), some of them shortened."""

# ruff: noqa: RUF001 (Greek letters that look like Latin ones)

import json
from hashlib import sha256
from unittest.mock import Mock, patch

import frappe
import requests
from frappe.tests import UnitTestCase

from bibleit.api.boot import get_boot
from bibleit.api.library import find_articles, get_chapters, get_helps, get_passages, search
from bibleit.library import importer, interlinear
from bibleit.library.catalog import get_catalog
from bibleit.library.interlinear import convert
from bibleit.tests.test_read import ReadTestCase

ALL = "NA28+NA27+Tyn+SBL+WH+Treg+TR+Byz"
CODES = """
V-AAI-3S\tFunction=Verb; Tense=Aorist; Voice=Active; Mood=Indicative; Person=3rd; Number=Singular
\tVerb Aorist Active Indicative 3rd Singular\x20
\tan ACTION that happened - by a person or thing being discussed\x20
\t"_he/she/it taught _"
$
HVqp3ms\tFunction=Verb ; Stem=Qal (hence Action=Simple; Voice=Active)
\t"Verb : Qal (Simple, Active) Perfect (Past/present Indicative) Third Singular Masculine"
\tperforming an ACTION OR ACTIVITY that is done by a male person or thing being discussed
$
""" + "".join(
	f"{code}\tFunction=x\n\t{code} \n\ta REFERENCE\n$\n"
	for code in "ADV CONJ PREP N-NSM N-GSM-P N-DPM T-NSM T-DPM P-GSM V-PAI-1S V-AAI-3P HR HTd HC HTo HNcfsa HNcmpa HNcmsa HNpm HSp3ms HNgmsa ATd ANcmsa".split()
)  # fmt: skip


def write_row(*columns: str) -> str:
	return "\t".join([*columns, *[""] * (17 - len(columns))])


def read(*rows: tuple[str, ...], numbers: tuple[str, ...] = ()) -> dict[str, dict]:
	parts, forms, _counts = convert(CODES, ["\n".join(write_row(*row) for row in rows)], numbers)
	names = [name for name, _explanation in forms]

	def spell(word: list) -> tuple:
		return (*word[:4], *(names[place] for place in word[4:]))

	return {
		chapter: {
			text: {verse: list(map(spell, words)) for verse, words in verses.items()}
			for text, verses in json.loads(part).items()
		}
		for chapter, part in parts.items()
	}


def get_texts(verses: dict[str, list], verse: str) -> str:
	return " ".join(word[0] for word in verses[verse])


class TestGreek(UnitTestCase):
	def test_a_word_has_its_letters_its_meaning_and_its_form(self):
		row = ("Jhn.3.16#03=NKO", "ἠγάπησεν (ēgapēsen)", "loved", "G0025=V-AAI-3S", "ἀγαπάω=to love", ALL)
		form = "Verb Aorist Active Indicative 3rd Singular"
		self.assertEqual(
			read(row, numbers=("G25",)),
			{"JHN.3": {"verses": {"16": [("ἠγάπησεν", "ēgapēsen", "loved", "G25", form)]}, "kjv": {}}},
		)

		# Without an entry of the dictionary there is nothing behind the number.
		self.assertEqual(read(row)["JHN.3"]["verses"]["16"][0][3], "")

	def test_the_word_for_i_know_has_its_entry(self):
		"""The file gives it the number G6063, which no dictionary of Strong has."""
		row = ("Jhn.9.25#10=NKO", "οἶδα· (oida)", "I know;", "G6063=V-PAI-1S", "εἴδω=to perceive", ALL)
		[[_text, _say, meaning, number, _form]] = read(row, numbers=("G1492",))["JHN.9"]["verses"]["25"]
		self.assertEqual((meaning, number), ("I know", "G1492"))

	def test_an_explanation_has_no_capitals(self):
		_parts, forms, counts = convert(CODES, [], ())
		self.assertEqual(
			forms[:2],
			[
				(
					"Verb Aorist Active Indicative 3rd Singular",
					"An action that happened, by a person or thing being discussed",
				),
				(
					"Verb Qal (Simple, Active) Perfect (Past/present Indicative) Third Singular Masculine",
					"Performing an action or activity that is done by a male person or thing being discussed",
				),
			],
		)
		self.assertEqual(counts, {})

	def test_the_kjv_has_the_words_of_its_own_text(self):
		"""A word that only one text has, one that differs, and one where the KJV follows another copy than the usual
		text of its time."""
		modern = "NA28+NA27+Tyn+SBL+WH+Treg"
		chapters = read(
			("Jhn.3.16#10=NKO", "υἱὸν (huion)", "Son", "G5207=N-NSM", "", ALL),
			("Jhn.3.16#11=ko", "αὐτοῦ (autou)", "of him", "G0846=P-GSM", "", "Treg+TR+Byz"),
			("Jhn.3.17#01=no", "δὲ (de)", "now", "G1161=CONJ", "", modern),
			("Jhn.3.17#02=NKO", "Θεὸς (theos)", "God", "G2316=N-NSM", "", ALL),
			("Jhn.3.18#01=N(k)O", "Ἀμώς· (Amōs)", "Amos;", "G0301H=N-GSM-P", "", modern, "Ἀμών (t=Amōn) Amon - G0300=N-NSM in: TR+Byz"),
			("Jhn.3.19#01=NK(o)", "εἶδον (eidon)", "they saw", "G1492H=V-AAI-3P", "", f"{modern}+Byz+KJV", "εὗρον (o=heuron) they found - G2147=V-AAI-3P in: TR"),
		)  # fmt: skip
		verses, kjv = chapters["JHN.3"]["verses"], chapters["JHN.3"]["kjv"]
		self.assertEqual({verse: get_texts(verses, verse) for verse in verses}, {"16": "υἱὸν", "17": "δὲ Θεὸς", "18": "Ἀμώς·", "19": "εἶδον"})  # fmt: skip
		self.assertEqual({verse: get_texts(kjv, verse) for verse in kjv}, {"16": "υἱὸν αὐτοῦ", "17": "Θεὸς", "18": "Ἀμών"})  # fmt: skip
		self.assertEqual(verses["18"][0][1:3], ("Amōs", "Amos"))
		self.assertEqual(kjv["18"][0][1:3], ("Amōn", "Amon"))

	def test_a_word_stands_where_its_text_has_it(self):
		"""Places count the rows, also those that the text does not have."""
		start = [
			(f"Mat.2.3#0{number}=NKO", f"{word} (x)", "x", "G1=ADV", "", ALL)
			for number, word in enumerate(("Ἀκούσας", "δὲ", "ὁ", "βασιλεὺς"), start=1)
		]
		moved = ("Mat.2.3#05=NKO", "Ἡρῴδης (Hērōdēs)", "Herod", "G2264=N-NSM", "", "NA28+NA27+TR«3+Byz«3")
		chapter = read(*start, moved)["MAT.2"]
		self.assertEqual(get_texts(chapter["verses"], "3"), "Ἀκούσας δὲ ὁ βασιλεὺς Ἡρῴδης")
		self.assertEqual(get_texts(chapter["kjv"], "3"), "Ἀκούσας δὲ Ἡρῴδης ὁ βασιλεὺς")

		later = ("Mat.2.3#00=NKO", "Ἡρῴδης (Hērōdēs)", "Herod", "G2264=N-NSM", "", "NA28+NA27+TR»2")
		chapter = read(later, *start)["MAT.2"]
		self.assertEqual(get_texts(chapter["kjv"], "3"), "Ἀκούσας δὲ Ἡρῴδης ὁ βασιλεὺς")

	def test_a_verse_has_the_number_of_the_kjv(self):
		chapters = read(
			("Mat.17.14#01=NKO", "καὶ (kai)", "and", "G2532=CONJ", "", ALL),
			("Mat.17.15[17.14]#03=NKO", "κύριε, (kurie)", "[15] Lord,", "G2962=N-NSM", "", ALL),
			("Mat.15.6{15.5}#12=NKO", "καὶ (kai)", "{6} And", "G2532=CONJ", "", ALL),
		)
		self.assertEqual(list(chapters), ["MAT.15", "MAT.17"])
		self.assertEqual(list(chapters["MAT.15"]["verses"]), ["6"])
		self.assertEqual(chapters["MAT.15"]["verses"]["6"][0][2], "And")
		self.assertEqual([word[2] for word in chapters["MAT.17"]["verses"]["14"]], ["and", "Lord"])

	def test_a_verse_that_only_the_kjv_has(self):
		chapter = read(("Act.8.37#01=K", "εἶπε (eipe)", "said", "G2036=V-AAI-3S", "", "TR"))["ACT.8"]
		self.assertEqual((chapter["verses"], list(chapter["kjv"])), ({}, ["37"]))

	def test_the_short_ending_of_mark_is_left_out(self):
		chapters = read(
			("Mrk.16.8#19=NKO", "γάρ. (gar)", "for.", "G1063=CONJ", "", ALL),
			("Mrk.16.8#20=O", "[[Πάντα (Panta)", "(8b) all", "G3956=ADV", "", "NA28+NA27+WH"),
			("Mrk.16.18#01=O", "καὶ (kai)", "and", "G2532=CONJ", "", "NA28+NA27+WH"),
		)
		self.assertEqual({verse: len(words) for verse, words in chapters["MRK.16"]["verses"].items()}, {"8": 1, "18": 1})  # fmt: skip

	def test_words_that_another_text_has_for_one(self):
		"""The number is that of the noun, and the word has the forms of all."""
		variant = "ἐν τοῖς οὐρανοῖς (T=en tois ouranois) in the heavens - G1722=PREP + G3588=T-DPM + G3772=N-DPM in: TR+Byz"
		row = (
			"Mat.5.48#10=N(K)O",
			"οὐράνιος (ouranios)",
			"Heavenly",
			"G3770=N-NSM",
			"",
			"NA28+NA27",
			variant,
		)
		self.assertEqual(
			read(row, numbers=("G3772", "G1722"))["MAT.5"]["kjv"]["48"],
			[("ἐν τοῖς οὐρανοῖς", "en tois ouranois", "in the heavens", "G3772", "N-DPM", "PREP", "T-DPM")],
		)


class TestHebrew(UnitTestCase):
	def test_the_words_of_a_verse(self):
		chapters = read(
			("Gen.1.1#01=L", "בְּ/רֵאשִׁ֖ית", "be./re.Shit", "in/ beginning", "H9003/{H7225G}", "HR/Ncfsa"),
			("Gen.1.1#02=L", "בָּרָ֣א", "ba.Ra'", "he created", "{H1254A}", "HVqp3ms"),
			("Gen.1.1#04=L", "אֵ֥ת", "'et", "<obj.>", "{H0853}", "HTo"),
			("Gen.1.1#07=L", "הָ/אָֽרֶץ\\׃\\ \\פ", "ha./'A.retz", "the/ earth", "H9009/{H0776G}\\H9016", "HTd/Ncfsa"),
			numbers=("H7225", "H1254", "H776"),
		)  # fmt: skip
		verb = "Verb Qal (Simple, Active) Perfect (Past/present Indicative) Third Singular Masculine"
		self.assertEqual(
			chapters["GEN.1"]["verses"]["1"],
			[
				("בְּרֵאשִׁ֖ית", "be-re-Shit", "in beginning", "H7225", "HNcfsa", "HR"),
				("בָּרָ֣א", "ba-Ra'", "he created", "H1254", verb),
				("אֵ֥ת", "'et", "", "", "HTo"),
				("הָאָֽרֶץ׃", "ha-'A-retz", "the earth", "H776", "HNcfsa", "HTd"),
			],
		)
		self.assertEqual(chapters["GEN.1"]["kjv"], {})

	def test_the_title_of_a_psalm_is_verse_0(self):
		chapters = read(
			("Psa.3.0(3.1)#06=L", "בְּנֽ/וֹ\\׃", "be.N/o", "son/ his", "{H1121A}/H9023\\H9016", "HNcmsa/Sp3ms"),
			("Psa.3.1(3.2)#01=L", "דָוִ֑ד", "da.Vid", "David", "{H1732}", "HNpm"),
		)
		self.assertEqual(list(chapters["PSA.3"]["verses"]), ["0", "1"])
		self.assertEqual(
			chapters["PSA.3"]["verses"]["0"], [("בְּנֽוֹ׃", "be-No", "son his", "", "HNcmsa", "HSp3ms")]
		)

	def test_what_no_hebrew_text_has_is_left_out(self):
		"""Words put back from the old Greek translation, and a place where nothing is read aloud."""
		chapters = read(
			("Gen.4.8#05=L", "אָחִ֑י", "'a.Chi", "brother", "{H0251}", "HNcmsa"),
			("Gen.4.8#0501=X", "נֵלְכָה", "ne.le.Khah", "let us go", "{H3212}", "HVqp3ms"),
			("Gen.4.8#06=Q(K)", "", "[ ]", "[ ]", "", ""),
		)
		self.assertEqual(len(chapters["GEN.4"]["verses"]["8"]), 1)

	def test_two_words_in_one_and_an_aramaic_word(self):
		chapters = read(
			("1Ch.27.12#06=Q(K)", "לַ/בֵּ֣ן\\׀/ /יְמִינִ֑י", "la/.ben/ /ye.mi.ni", "of the/ Ben/ /jaminite[s]", "H9005/{H1121G}\\H9015/ /{H3227B}", "HTd/Ncmsa//Ngmsa"),
			("Dan.2.4#05=L", "מַלְכָּ/א֙", "mal.Ka/-'", "king/ O", "{H4430}/H9048", "ANcmsa/Td"),
		)  # fmt: skip
		self.assertEqual(
			chapters["1CH.27"]["verses"]["12"],
			[("לַבֵּ֣ן׀ יְמִינִ֑י", "la-ben ye-mi-ni", "of the Ben jaminites", "", "HNcmsa", "HTd", "HNgmsa")],
		)
		self.assertEqual(chapters["DAN.2"]["verses"]["4"][0][4:], ("ANcmsa", "ATd"))


class TestMeaning(UnitTestCase):
	def test_signs_go_and_words_stay(self):
		for meaning, expected in {
			"<the>": "the",
			"<the> own": "own",
			"to/ <the>/ him": "to him",
			"and/ <obj.>": "and",
			"<to>/ [the] collection of": "the collection of",
			"¿/ from": "from",
			"Gentiles \u2014": "Gentiles",
			"(39) in": "in",
			"{14.24} To Him": "To Him",
			"Israel.’": "Israel",
			"what?": "what?",
			"there-": "there",
			"you will die/ !": "you will die!",
			"do you/ know/ ?": "do you know?",
		}.items():
			with self.subTest(meaning):
				row = ("Gen.1.1#01=L", "א", "a", meaning, "{H1}", "HR")
				if "(" in meaning or "{" in meaning:
					row = ("Mat.1.1#01=NKO", "α (a)", meaning, "G1=ADV", "", ALL)
				[chapter] = read(row).values()
				self.assertEqual(chapter["verses"]["1"][0][2], expected)


class TestDownload(UnitTestCase):
	def download(self, content: bytes, checksum: str = "") -> str:
		checksum = checksum or sha256(content).hexdigest()
		with patch.object(requests, "get", return_value=Mock(content=content)) as self.get:
			return importer.download("https://example.com/a%20file.txt", checksum)

	def test_only_the_known_file_is_taken(self):
		self.assertEqual(self.download("\ufeffλόγος".encode()), "λόγος")
		self.get.assert_called_once_with("https://example.com/a%20file.txt", timeout=60)

		with self.assertRaisesRegex(importer.FileError, "did not come from example.com"):
			self.download(b"<title>Sign in to this network</title>", sha256(b"the text").hexdigest())

	def test_no_internet_is_said_in_plain_words(self):
		with patch.object(requests, "get", side_effect=requests.ConnectionError):
			with self.assertRaisesRegex(importer.FileError, "did not come from example.com"):
				importer.download("https://example.com/file.txt", "")


class TestSite(ReadTestCase):
	def add(self, language: str, *rows: tuple[str, ...]) -> str:
		"""The work of a language with these rows, all of them in the first of its files."""
		[row] = [
			row for row in get_catalog() if row["kind"] == "Word by word" and row["language"] == language
		]
		work = frappe.new_doc("Bit Work", **row).insert(set_name=row["code"])
		first, *others = (file for file, _checksum in interlinear.FILES[row["source_id"]])
		texts = [CODES, "\n".join(write_row(*row) for row in rows), *[""] * (len(others) - 1)]
		with patch.object(importer, "download", side_effect=texts) as download:
			importer.load_work(work.name)
		self.assertEqual(download.call_count, 1 + len(others))
		self.assertIn("Morphology%20codes", download.call_args_list[0].args[0], first)
		return work.name

	def setUp(self):
		super().setUp()
		self.enterContext(patch.object(frappe.db, "commit"))

	def test_everyone_gets_the_words_of_each_language(self):
		with self.set_user("Administrator"):
			self.assertEqual(get_boot()["interlinear"], [])
			greek = self.add(
				"grc", ("Jhn.3.16#03=NKO", "ἠγάπησεν (ēgapēsen)", "loved", "G0025=V-AAI-3S", "", ALL)
			)
			hebrew = self.add("he", ("Gen.1.1#02=L", "בָּרָ֣א", "ba.Ra'", "he created", "{H1254A}", "HVqp3ms"))
			state = frappe.db.get_value("Bit Work", greek, ["status", "report", "version"])
			self.assertEqual(state, ("Ready", "Verses: 1, words: 1", 1))

		with self.set_user("Guest"):
			works = [(work["name"], work["language"], work["version"]) for work in get_boot()["interlinear"]]
			self.assertEqual(works, [(greek, "grc", 1), (hebrew, "he", 1)])

			chapter = json.loads(get_chapters(greek, "JHN.3")["chapters"]["JHN.3"])
			[[word, say, meaning, number, form]] = chapter["verses"]["16"]
			self.assertEqual((word, say, meaning, number), ("ἠγάπησεν", "ēgapēsen", "loved", "G25"))
			forms = json.loads(get_chapters(greek, "article.forms")["chapters"]["article.forms"])
			self.assertEqual(forms[form][0], "Verb Aorist Active Indicative 3rd Singular")

			# They are no Bible, and no search finds them.
			self.assertEqual((get_passages(greek, "JHN.3.16"), find_articles("forms")), ({}, []))
			self.assertRaises(frappe.DoesNotExistError, search, greek, "loved")

			frappe.db.set_value("Bit Work", greek, "version", 0)
			self.assertEqual([work["name"] for work in get_boot()["interlinear"]], [hebrew])
			self.assertEqual(get_helps(greek, "JHN"), {})

	def test_no_internet_leaves_the_old_words(self):
		with self.set_user("Administrator"):
			work = self.add(
				"grc", ("Jhn.3.16#03=NKO", "ἠγάπησεν (ēgapēsen)", "loved", "G0025=V-AAI-3S", "", ALL)
			)
			with patch.object(requests, "get", side_effect=requests.ConnectionError):
				importer.load_work(work)
			status, reason, version = frappe.db.get_value("Bit Work", work, ["status", "reason", "version"])
			self.assertEqual((status, version), ("Failed", 1))
			self.assertIn("raw.githubusercontent.com", reason)
			self.assertTrue(get_chapters(work, "JHN.3")["chapters"])

	def test_the_credit_has_what_the_license_asks_for(self):
		"""Who made the text, its address, the one of the license, and that something changed. The app makes links of both
		addresses, so a period and a space stand behind each."""
		credits = [row["credit"] for row in get_catalog() if row["kind"] == "Word by word"]
		self.assertEqual(len(credits), 2)
		for credit in credits:
			self.assertIn("created by STEPBible.org, based on work at Tyndale House, Cambridge", credit)
			self.assertIn("from https://STEPBible.github.io/STEPBible-Data. Bibleit changed", credit)
			self.assertTrue(credit.endswith("CC BY 4.0, https://creativecommons.org/licenses/by/4.0/."))
