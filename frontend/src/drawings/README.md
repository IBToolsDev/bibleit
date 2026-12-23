# Small drawings

Line drawings for Bibleit's web app. A page that has nothing to show yet, or did not load, gets one, and so does something that worked. The app is not built yet, so nothing uses them so far.

| Drawing | File | Made for |
| --- | --- | --- |
| <img src="lamp.svg" width="96" alt=""> | `lamp.svg` | The app opens, or a page waits for its data. "Thy word is a lamp unto my feet, and a light unto my path." (Psalm 119:105) |
| <img src="bible.svg" width="96" alt=""> | `bible.svg` | This site has no Bible yet. |
| <img src="path.svg" width="96" alt=""> | `path.svg` | No reading plan has been started yet. |
| <img src="calendar.svg" width="96" alt=""> | `calendar.svg` | The plan starts on a later day, or has no reading today. |
| <img src="quill.svg" width="96" alt=""> | `quill.svg` | No note yet. |
| <img src="links.svg" width="96" alt=""> | `links.svg` | This verse has no cross-reference. |
| <img src="search.svg" width="96" alt=""> | `search.svg` | No verse was found, or no note has these words. |
| <img src="heart.svg" width="96" alt=""> | `heart.svg` | No verse to learn yet. "Thy word have I hid in mine heart" (Psalm 119:11) |
| <img src="bible-closed.svg" width="96" alt=""> | `bible-closed.svg` | Nothing to say today: every verse that was due is done. |
| <img src="people.svg" width="96" alt=""> | `people.svg` | Not in a group yet. |
| <img src="door.svg" width="96" alt=""> | `door.svg` | Not a member of this group. |
| <img src="envelope.svg" width="96" alt=""> | `envelope.svg` | This invitation no longer works. |
| <img src="signpost.svg" width="96" alt=""> | `signpost.svg` | This plan or page is no longer here. |
| <img src="cloud.svg" width="96" alt=""> | `cloud.svg` | This page did not load, or there is no connection. |
| <img src="done.svg" width="56" alt=""> | `done.svg` | Something worked: a day read, a verse learned, a note saved. |

## Rules

- A page shows at most one drawing, besides the check of something that worked. Its text says everything, because a screen reader skips the drawing (`aria-hidden`).
- No drawing stands beside an open chapter. The text never waits for one, and never moves because of one.
- A drawing is gray lines (`currentColor`) and one part in `var(--accent)`, which the app sets. It has no color of its own, so it follows the dark mode. The gray and the red in the files are for a page without the app's styles, such as this one.
- Each file has a `width`. A browser can keep an older stylesheet, and an SVG without a width fills the page.
- A motion plays once and is over in about a second. Only what waits for something repeats, and nothing moves for a visitor who asks for less motion.

## How to use them

`drawings.css` has the sizes and the motions.

| Where | How | What moves |
| --- | --- | --- |
| The opening screen, inside `<div id="app">` | `lamp.svg` in an element with the class `opening` | The lamp appears, then its flame, then its light. |
| A page that waits for its data | `lamp.svg` in an element with the classes `is-loading is-late` | The flame flickers. A fast answer shows none of it. |
| Something worked | `done.svg`, alone or first in a line of text with the class `done-line` | The ring and then the check draw themselves. |

Churchit shows its drawings in the same way. In the repository `meichthys/churchit`:

- `frontend/src/components/Drawing.vue` shows a file by its name.
- `frontend/src/layouts/PullToRefresh.vue` reads a page again when someone pulls it down on a phone.
- `churchit/tests/test_drawings.py` checks the rules above.

On a phone, scroll a short thank-you text into view when it takes the place of a long form.
