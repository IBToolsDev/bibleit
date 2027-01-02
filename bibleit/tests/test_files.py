# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""Rules for the files of the repository that nobody hears about when one is broken."""

import json
import re
import subprocess
from datetime import datetime
from pathlib import Path

import frappe
from frappe.tests import IntegrationTestCase
from frappe.utils import get_datetime

APP_ROOT = Path(frappe.get_app_source_path("bibleit")).resolve()
NOTICE = (
	"This source code is freely given for the sake of the gospel (Matthew 10:8)",
	"and is licensed under MIT No Attribution (MIT-0).",
)
NOTICE_SUFFIXES = {".css", ".js", ".py", ".ts", ".vue"}


def get_files(*suffixes: str) -> list[Path]:
	"""The files that git keeps, and the new ones that it does not ignore."""
	command = ["git", "-C", str(APP_ROOT), "ls-files", "-z", "--cached", "--others", "--exclude-standard"]
	names = subprocess.run(command, check=True, capture_output=True, text=True).stdout.split("\0")
	files = [APP_ROOT / name for name in names if name and (APP_ROOT / name).is_file()]
	return [path for path in files if not suffixes or path.suffix in suffixes]


def read_records() -> list[tuple[Path, dict]]:
	"""The records that migrate imports from the app's folder."""
	paths = [path for path in get_files(".json") if path.is_relative_to(APP_ROOT / "bibleit")]
	records = [(path, json.loads(path.read_text(encoding="utf-8"))) for path in paths]
	return [(path, record) for path, record in records if "doctype" in record]


class TestFiles(IntegrationTestCase):
	def test_no_file_has_an_em_dash_or_an_en_dash(self):
		dashes = re.compile("\N{EM DASH}|\N{EN DASH}|&[mn]dash;".encode())
		# The texts of others stay as they are, and the packed bytes of a picture can look like a dash.
		texts = APP_ROOT / "bibleit" / "library" / "texts"
		files = [path for path in get_files() if path.parent != texts or path.suffix == ".md"]
		files = [path for path in files if path.suffix != ".webp"]
		self.assertEqual([path for path in files if dashes.search(path.read_bytes())], [])

	def test_every_source_file_starts_with_the_notice(self):
		sources = [path for path in get_files(*NOTICE_SUFFIXES) if path.stat().st_size]
		self.assertTrue(sources)
		for path in sources:
			with self.subTest(path=path):
				lines = path.read_text(encoding="utf-8").splitlines()
				self.assertEqual(tuple(line.strip("#/*<!-> ") for line in lines[:2]), NOTICE)

	def test_no_record_has_a_time_in_the_future(self):
		"""Migrate would skip each later change of the file until that time comes. By the clock of the computer,
		which wrote the time: a site can have another time zone."""
		records = read_records()
		self.assertTrue(records)
		late = [path for path, record in records if get_datetime(record["modified"]) > datetime.now()]
		self.assertEqual(late, [])

	def test_every_permission_row_says_what_it_does_not_give(self):
		"""Frappe gives these rights to a row that does not name them."""
		fields = frappe.get_meta("DocPerm").fields
		rights = {field.fieldname for field in fields if field.fieldtype == "Check" and field.default == "1"}
		self.assertIn("delete", rights)
		for path, record in read_records():
			for row in record.get("permissions", []):
				with self.subTest(path=path, role=row["role"]):
					self.assertEqual(rights - set(row), set())
