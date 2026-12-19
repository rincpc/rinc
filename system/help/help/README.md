# Help

Help (`system/help/help.rio`, a system app) reads the help texts a Rinc has:
Rinc's docs and Rio's, these pages among them, and any app's own. It starts where it was last, or with
the contents: a list of the sets of texts, each by its own table of contents.

## Moving about

| keys | |
|---|---|
| up, down, Page Up, Page Down, Home, End | scroll |
| Tab, Shift+Tab | pick the next link, or the one before |
| letters, digits | pick the next link that starts with what's typed (case aside): `3` the step 3's, `wh` "Where next"; the same letter again, the next with it; a pause, and typing starts afresh; Backspace takes one back |
| Enter | follow the picked link: to another text, or a heading in one |
| Alt+Left | back (Backspace and Esc don't go back, so typing to a link or in a search can't by mistake) |
| Esc | out of the bookmarks, or a search's results: back to where you were |
| Alt+Right | forward |
| Alt+Up | up a level: to the contents of the folder a text's in (its SUMMARY, else its README), then the folder above's, then all the contents |
| Alt+Home, Ctrl+O | all the contents |
| Ctrl+F | find in the text: type, and it goes to the first place it's in (case aside), from where you are; Enter (or F3) the next, round to the start; Esc done |
| Ctrl+Shift+F | search all of Help: type, Enter ("Searching all of Help..." while it looks), and a page lists the texts it's in (up to 40), each with the line it's on; Enter on one opens it, found there |
| Ctrl+D | a bookmark: the text, and the heading you're under (Ctrl+D there again: taken out). Kept in Help's own saves, so Sys+Shift+R (Help from scratch) keeps them |
| Ctrl+B | the bookmarks: Enter goes to one, Delete takes the picked one out |

With a mouse, a click follows a link, the wheel scrolls, and the right button goes back. With a
controller, the d-pad scrolls, LB and RB (or left and right) pick links, A follows the picked link and
B goes back; or the left stick moves the pointer, A clicks the link it's on, and the right stick
scrolls. Links to web pages show where they go but don't open.

Help remembers the last 32 places it's been, back and forward, and where it was in each, through a
restart; and its contents page, made again when an app comes or goes. That's its stash, which the system
key with Shift and R drops, to start over, finding any help texts changed since.

## Help texts

A help text is Markdown: headings, paragraphs, lists, tables, code (in blocks and `inline`),
**strong** and *emphasized* text, links, and pictures. A block of code tagged `rio` (```` ```rio ````)
is colored as Edit colors Rio; others (untagged, ```` ```c ````, ```` ```text ````) aren't.
A picture is a line of its own, `![what it shows](name.png)`: a PNG beside the text, shown at its own
size (up to 20 KB to read: `(width + 1) * height` bytes, 160 by 120, say), or, not there, what it
shows. A tutorial's pages (a text under `tutorials/`) have taller lines, the font whole; their code
stays compact. Rinc finds them in two kinds of place:

- **An app's own**, in its `help` folder: `/apps/chord/help/keys.md` is the text `chord/keys`.
  They come and go with the app, and are edited with it.
- **Those that are no app's**, in `/help`: `/help/rinc/spec/apps.md` is `rinc/spec/apps`.
  Rinc's docs are the set `rinc`, and Rio's `rio`.

A Rinc's bundle can carry help texts the same way (the Fruit Jam's carries Rinc's and Rio's docs), and
a text in storage takes the place of a bundled one of the same name. A set with a `SUMMARY` text is
listed in the contents by that, as these docs are.

## For apps

An app opens help at a text, and a heading in it, by calling it: `pc.call("help", "rio/spec/statements#if")`. The rest of
what help uses is there for any app: see "Help texts", in "Apps and storage", in Rinc's docs.
