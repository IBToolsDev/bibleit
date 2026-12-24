# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The Bibles that a site can get. Each has its file in `texts/`, unchanged, as its publisher made it."""

import json
from pathlib import Path

HERE = Path(__file__).parent


def get_catalog() -> list[dict]:
	"""A row for each Bible: its code, and the values of its Bit Work."""
	return json.loads((HERE / "catalog.json").read_text(encoding="utf-8"))


def get_file(source_id: str) -> Path:
	return HERE / "texts" / f"{source_id}_usfm.zip"
