# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""What a site can get: Bibles, the cross-references, topics, study notes, a dictionary, the Hebrew and Greek words of the
KJV, and the Hebrew and Greek text word by word. The files are in `texts/`, unchanged, as their publishers made them, but
for those of the last ones (interlinear.py)."""

import json
from pathlib import Path

HERE = Path(__file__).parent


def get_catalog() -> list[dict]:
	"""A row for each of them: its code, the values of its Bit Work, and the recordings of a Bible. A recording leaves
	out a chapter when the publisher's file for it holds another one."""
	works = json.loads((HERE / "catalog.json").read_text(encoding="utf-8"))
	return [{**work, "who_can_read": "Everyone"} for work in works]


def get_file(source_id: str) -> Path:
	names = [f"{source_id}.zip", f"{source_id}_usfm.zip"]
	return next(path for name in names if (path := HERE / "texts" / name).exists())
