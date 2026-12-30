# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""What a site can get: Bibles, the cross-references, study notes and a dictionary. Each has its file in `texts/`,
unchanged, as its publisher made it."""

import json
from pathlib import Path

HERE = Path(__file__).parent


def get_catalog() -> list[dict]:
	"""A row for each of them: its code, and the values of its Bit Work."""
	return json.loads((HERE / "catalog.json").read_text(encoding="utf-8"))


def get_file(source_id: str) -> Path:
	names = [f"{source_id}.zip", f"{source_id}_usfm.zip"]
	return next(path for name in names if (path := HERE / "texts" / name).exists())
