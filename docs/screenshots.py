# This source code is freely given for the sake of the gospel (Matthew 10:8)
# and is licensed under MIT No Attribution (MIT-0).

# /// script
# requires-python = ">=3.10"
# dependencies = ["playwright==1.63.0", "pillow"]
# ///
"""Take the pictures of the manual and of ibtools.org.

Each ManualShot is one picture in manual/. Every picture is taken in both themes, and the reader sees the one that
matches theirs. Run it on a site that holds only the KJV, the BSB, the cross-references and the sample data, after you
give the people in USERS one password. Add the KJV first, because Today shows the first Bible to whoever chose none:

    bench --site <site> execute bibleit.setup.sample_data.create_sample_data
    bench --site <site> set-config host_name https://church.example.org
    bench --site <site> set-password <user> <password>              # once for each user
    uvx --from playwright==1.63.0 playwright install chromium       # once

    uv run docs/screenshots.py --url http://<site>:8000 --password <password>
    uv run docs/screenshots.py reading --url ... --password ...         # the pictures of one folder
    uv run docs/screenshots.py reading/plans --url ... --password ...   # one picture

    uv run docs/screenshots.py website --url ... --password ...         # the pictures of ibtools.org

reading/topics, reading/study, reading/study-beside, reading/words and reading/word need the topics, the study notes, the
dictionary and the three works with Hebrew and Greek words too. Add them after you took the others, which show a site
without them, and take these five on their own.

The pictures go to bibleit/public/manual/<folder>/<name>-<light|dark>.webp. A picture keeps its file name when it is
taken again: the wiki notices that its content changed.

Each WebsiteShot is a whole screen, on a computer and on a phone, for the page about the app on ibtools.org and for
README.md. They go to docs/assets/screenshots/<name>-<desktop|mobile>-<light|dark>.webp.
"""

import argparse
import io
import itertools
import os
from collections.abc import Callable
from dataclasses import dataclass

APP_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PICTURES = os.path.join(APP_ROOT, "bibleit", "public", "manual")
WEBSITE_PICTURES = os.path.join(APP_ROOT, "docs", "assets", "screenshots")

GUEST = ""
READER = "bit-sample-grace@example.com"
MANAGER = "Administrator"
USERS = (GUEST, READER, MANAGER)

THEMES = ("light", "dark")
WIDTH = 1280
PHONE_WIDTH = 390
# Shown in place of the address of the site that the pictures are taken on.
ADDRESS = "https://church.example.org"
DEVICES = {
	"desktop": {"viewport": {"width": WIDTH, "height": 800}},
	"mobile": {"viewport": {"width": PHONE_WIDTH, "height": 844}, "is_mobile": True, "has_touch": True},
}

# The desk opens its Getting Started panel for a new login, and a form has a side panel that the text does not talk
# about. Below a form stand its comments.
DESK_STYLE = """
	.onb-panel, .layout-side-section, .sidebar-edge, .form-footer, .list-paging-area { display: none !important; }
"""
DESK_PAGE = ".main-section"


@dataclass
class Shot:
	name: str
	path: str
	prepare: Callable | None = None
	user: str = READER


@dataclass
class ManualShot(Shot):
	"""A picture for a manual page, <folder>/<name>: the screen of a phone, or a part of a wide window."""

	height: int = 700
	frame: str = ""

	def get_image_path(self, theme: str) -> str:
		return os.path.join(PICTURES, f"{self.name}-{theme}.webp")


class WebsiteShot(Shot):
	"""A whole screen for ibtools.org."""

	def get_image_path(self, device: str, theme: str) -> str:
		return os.path.join(WEBSITE_PICTURES, f"{self.name}-{device}-{theme}.webp")


def tap(page, *names: str) -> None:
	"""Tap one button after the other."""
	for name in names:
		page.get_by_role("button", name=name, exact=True).first.click()
		page.wait_for_timeout(700)


def tap_verse(page, verse: int) -> None:
	words = page.locator(f".scripture [data-v='{verse}']").first
	words.evaluate("words => scrollBy(0, words.getClientRects()[0].top - 160)")
	page.wait_for_timeout(300)
	box = words.evaluate(
		"""words => {
			const line = [...words.getClientRects()].sort((one, other) => other.width - one.width)[0];
			return { x: line.x + line.width * 0.7, y: line.y + line.height / 2 };
		}"""
	)
	page.mouse.click(box["x"], box["y"])
	page.wait_for_timeout(700)


def show_bibles(page):
	tap(page, "King James Version, 1769 text. Bibles")


def compare(page):
	tap_verse(page, 16)
	tap(page, "Compare")


def show_first_letters(page):
	page.locator(".segments").get_by_text("First letters").click()


def show_group(page):
	page.get_by_text("The Miller family").first.click()
	page.wait_for_url("**/read/group/*")


def show_note(page):
	tap_verse(page, 1)


def show_related(page):
	tap_verse(page, 16)
	tap(page, "Related")


def show_topic(page):
	page.locator("header button").first.click()
	page.get_by_label("A passage or words").fill("anger")
	page.locator("[data-article=anger]").click()


def share_verse(page):
	tap_verse(page, 16)
	tap(page, "Share")
	page.evaluate(
		"""address => {
			const words = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
			while (words.nextNode()) words.currentNode.data = words.currentNode.data.replace(location.origin, address);
		}""",
		ADDRESS,
	)


def show_study(page):
	tap_verse(page, 16)
	tap(page, "Study")
	page.locator(".study").first.wait_for()


def show_words(page):
	show_study(page)
	tap(page, "The Greek words")
	page.locator(".originals").wait_for()


def show_word(page):
	show_words(page)
	page.locator(".originals button", has_text="loved").click()
	page.locator(".study:visible").first.wait_for()


def show_text(page):
	tap(page, "Text settings")


def show_phone(page):
	tap(page, "You", "On this phone")


def sign_in(page):
	tap(page, "You", "Sign in")


def show_player(page):
	# A chapter that somebody has stopped in, so the picture needs no sound. The next picture has no player.
	page.evaluate(
		"""() => localStorage.setItem(
			"bibleit-listen",
			JSON.stringify({ work: "kjv", chapter: "JHN.3", second: 84, length: 282, isTold: true })
		)"""
	)
	page.reload()
	page.locator(".player").get_by_role("button", name="John 3").click()
	page.wait_for_timeout(700)
	page.evaluate("localStorage.removeItem('bibleit-listen')")


def search(page):
	page.locator("header button").first.click()
	page.get_by_label("A passage or words").fill("living water")
	page.wait_for_timeout(700)
	page.keyboard.press("Enter")


MANUAL_SHOTS = [
	ManualShot("reading/passages", "/read/kjv/JHN.3", user=GUEST),
	ManualShot("reading/bibles", "/read/kjv/JHN.3", show_bibles, GUEST),
	ManualShot("reading/compare", "/read/kjv/JHN.3", compare, GUEST),
	ManualShot("reading/two-bibles", "/read/kjv/JHN.3?with=bsb", None, GUEST, 640, "main > div"),
	ManualShot("reading/plans", "/read/today"),
	ManualShot("reading/learn", "/read/learn", show_first_letters),
	ManualShot("reading/search", "/read/kjv/JHN.4", search, GUEST),
	ManualShot("reading/topics", "/read/kjv/JHN.3", show_topic, GUEST),
	ManualShot("reading/share", "/read/kjv/JHN.3", share_verse, GUEST),
	ManualShot("reading/notes", "/read/kjv/PSA.23", show_note),
	ManualShot("reading/related", "/read/kjv/JHN.3", show_related, GUEST),
	ManualShot("reading/study", "/read/kjv/JHN.3", show_study, GUEST),
	ManualShot("reading/study-beside", "/read/kjv/JHN.3.16?with=study", None, GUEST, 640, "body"),
	ManualShot("reading/words", "/read/kjv/JHN.3", show_words, GUEST),
	ManualShot("reading/word", "/read/kjv/JHN.3", show_word, GUEST),
	ManualShot("reading/text", "/read/kjv/JHN.3", show_text, GUEST),
	ManualShot("reading/offline", "/read/kjv/JHN.3", show_phone),
	ManualShot("reading/account", "/read/kjv/JHN.3", sign_in, GUEST),
	ManualShot("reading/groups", "/read/today", show_group, height=844),
	ManualShot("reading/listen", "/read/kjv/JHN.3", show_player, GUEST),
	ManualShot("site/bibles", "/desk/bit-work", None, MANAGER, 350, DESK_PAGE),
	ManualShot("site/plans", "/desk/bit-plan/gospels-30", None, MANAGER, 640, DESK_PAGE),
	ManualShot("site/accounts", "/desk/bit-settings", None, MANAGER, 640, DESK_PAGE),
]

WEBSITE_SHOTS = [
	WebsiteShot("read", "/read/kjv/JHN.3"),
	WebsiteShot("plans", "/read/today"),
	WebsiteShot("notes", "/read/notes"),
	WebsiteShot("learn", "/read/learn"),
	WebsiteShot("group", "/read/today", show_group),
]


def capture(base_url: str, password: str, shots: list[ManualShot], website_shots: list[WebsiteShot]) -> None:
	from playwright.sync_api import sync_playwright

	with sync_playwright() as playwright:
		browser = playwright.chromium.launch()
		for theme, user in itertools.product(THEMES, USERS):
			for device, screen in DEVICES.items():
				context = browser.new_context(
					base_url=base_url, color_scheme=theme, device_scale_factor=2, **screen
				)
				log_in(context, user, password)
				for shot in website_shots:
					if shot.user == user:
						take(context, shot, theme, shot.get_image_path(device, theme))
				for shot in shots:
					if shot.user == user and device == ("desktop" if shot.frame else "mobile"):
						take(context, shot, theme, shot.get_image_path(theme))
				context.close()
		browser.close()


def log_in(context, user: str, password: str) -> None:
	if user == GUEST:
		return
	response = context.request.post("/api/method/login", form={"usr": user, "pwd": password})
	if not response.ok:
		raise SystemExit(f"Could not log in as {user} ({response.status}). Is the sample data there?")


def take(context, shot: Shot, theme: str, path: str) -> None:
	page = context.new_page()
	if isinstance(shot, ManualShot):
		page.set_viewport_size({**page.viewport_size, "height": shot.height})
	page.goto(shot.path)
	page.wait_for_load_state("networkidle")
	page.wait_for_timeout(800)
	if shot.prepare:
		shot.prepare(page)
		page.wait_for_load_state("networkidle")
	if shot.path.startswith("/desk"):
		page.add_style_tag(content=DESK_STYLE)
		set_desk_theme(page, theme)
	page.evaluate("document.activeElement?.blur()")
	page.evaluate("document.fonts.ready")
	page.wait_for_timeout(600)

	clip = page.locator(shot.frame).first.bounding_box() if getattr(shot, "frame", "") else None
	if clip:
		clip["height"] = min(clip["height"], shot.height - clip["y"])
	save(page.screenshot(clip=clip, animations="disabled", caret="hide"), path)
	page.close()


def set_desk_theme(page, theme: str) -> None:
	"""Flip the desk the way its own switch does, without saving the choice to the user. The app
	follows the color scheme of the browser."""
	page.evaluate(
		"""theme => {
			document.documentElement.setAttribute("data-theme-mode", theme);
			document.documentElement.setAttribute("data-theme", theme);
		}""",
		theme,
	)


def save(png: bytes, path: str) -> None:
	from PIL import Image

	os.makedirs(os.path.dirname(path), exist_ok=True)
	Image.open(io.BytesIO(png)).save(path, quality=85, method=6)
	print(f"Saved {os.path.relpath(path, APP_ROOT)}")


def main() -> None:
	parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
	parser.add_argument("names", nargs="*", help="folders or pictures to take, or website (default: all)")
	parser.add_argument("--url", required=True, help="the site with the sample data")
	parser.add_argument("--password", required=True, help="the password of the users in USERS")
	args = parser.parse_args()

	names = set(args.names)
	known = {shot.name for shot in MANUAL_SHOTS} | {shot.name.split("/")[0] for shot in MANUAL_SHOTS}
	if unknown := names - known - {"website"}:
		parser.error(f"unknown pictures: {', '.join(sorted(unknown))}")

	shots = [shot for shot in MANUAL_SHOTS if not names or {shot.name, shot.name.split("/")[0]} & names]
	capture(args.url, args.password, shots, WEBSITE_SHOTS if not names or "website" in names else [])


if __name__ == "__main__":
	main()
