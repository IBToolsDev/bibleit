# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

"""The topics of openbible.info: what people ask the Bible about, and the passages that help, by the votes of readers.

The zip holds one text file with a line for each pair: topic, passage, score. A topic is an article that has passages
in place of HTML, the best first: `{"title": "Anger", "passages": "PRO.14.29 PSA.37.8"}`. `topics_left_out.json` names
the topics that a church would not offer, and says why.
"""

import json
from collections import Counter, defaultdict
from pathlib import Path

from bibleit.library.cross_references import read_pairs, read_target
from bibleit.library.search import fold

LEFT_OUT = Path(__file__).with_name("topics_left_out.json")

# The file has small letters only. In a title every word gets a capital, so no name of a person or of God is missed.
SMALL_WORDS = "a an and as at but by for from in into nor of on or than the to upon vs with".split()
OWN_CAPITALS = "ADHD AIDS DNA ESP EVP HIV IVF KJV OCD OK PMS STDs TV UFO UFOs USA WW3".split()
CAPITALS = {word.lower(): word for word in OWN_CAPITALS}


def convert(path: Path) -> tuple[dict[str, dict], Counter]:
	"""The topics by the name in their address, the most used first, and how many topics, passages and left out ones
	there are.

	The file does not say how often a topic is used. So the most used is the broadest one: it has the fewest words,
	and of two with as many words the more passages.
	"""
	found, counts = defaultdict(list), Counter()
	for name, target, score in read_pairs(path):
		passage = read_target(target)
		if passage:
			found[name].append((score, passage))
		else:
			counts["left out"] += 1

	topics, left_out = {}, read_left_out()
	for name, rows in sorted(found.items(), key=lambda topic: (fold(topic[0]).count(" "), -len(topic[1]))):
		# "self-control" has the words of "self control". The one with more passages comes first and stays.
		address = fold(name).replace(" ", "-")
		if name in left_out or not address or address in topics:
			counts["left out"] += 1
			continue

		# The sort keeps the order of the file for equal scores.
		rows.sort(key=lambda row: row[0], reverse=True)
		passages = " ".join(passage for _score, passage in rows)
		topics[address] = {"title": write_title(name), "passages": passages}
		counts["passages"] += len(rows)
	counts["topics"] = len(topics)
	return topics, counts


def read_left_out() -> set[str]:
	groups = json.loads(LEFT_OUT.read_text(encoding="utf-8"))["names"]
	return {name for names in groups.values() for name in names}


def write_title(name: str) -> str:
	""" "fruits of the spirit" is "Fruits of the Spirit"."""
	words = name.split()
	for place, word in enumerate(words):
		if word in SMALL_WORDS and 0 < place < len(words) - 1:
			continue
		parts = [CAPITALS.get(part, part[:1].upper() + part[1:]) for part in word.split("-")]
		words[place] = "-".join(parts)
	return " ".join(words)
