# The UI library: apps that are easy to learn, alike, and light

The user (2026-11-24, 2026-11-28): a UI library every app can use, so the system and studio apps look and
work alike and are far more approachable ("I can barely figure out how to use some of the apps"), while
staying quick from the keyboard, fine on a controller, and light in RAM on a 320x240 screen. Nothing
here is decided; the user picks from it. See also plans/consistency.md (the shared keys and the hint
bar) and DONE.md (the earlier notes, Next, in order (2026-11-23): immediate mode, rows and columns, a flat look, hello world in a
line or three).

## What it should feel like

- **Hello world is a line.** `if ui.button("Hello") do log("hi")`, with nothing set up first.
- **A settings screen is a list of lines**, one per thing, with no ids, no layout code, no sizes:

      import ui
      name: Blob[..24]
      volume := 5
      music := true
      draw* :: proc()
        ui.begin()
        ui.title("Options")
        ui.field("&Name", name)
        ui.number("&Volume", &volume, 0, 10)
        ui.check("&Songs", &music)
        ui.choice("&Speed", &speed, ["Slow", "Normal", "Fast"])
        if ui.button("&Save") do save()
        ui.end()
      end

  The keyboard (Tab and the arrows, Enter, Esc, Alt+N for Name), a controller (the d-pad, A, B) and the
  pointer (click) all work on it without a line more, and the bar at the bottom says, in plain words,
  what the keys do on the thing that's focused.
- **The app keeps its own values** (a Bool, an Int, a Blob[..] for text) and the library only changes
  them; nothing is copied into widgets or read back out.

## How it works

**Immediate mode.** Each frame, each call draws its widget and says what happened to it (pressed,
changed). The library keeps only what must last between frames: which widget is focused, which one the
pointer is over and holds, each list's scroll, and the one text field being edited (its cursor and
selection, a pc.Field over the app's own Blob). That's well under 1 KB, whatever the screen holds: no
tree of widgets, nothing allocated. It suits Rio (no closures), apps that already redraw each frame,
and the board.

A widget is known from frame to frame by its label and its place in the order of calls; two with the
same label in one screen add a hidden part, `"Delete##2"`, shown as "Delete" (only then). Focus moves in
the order of the calls, so the order on screen is the order of the keys.

**In draw\*, not update\*.** A widget is drawn and answered in one call, so the UI goes in `draw*` (a
game's world still moves in `update*`). (Or: the library keeps the frame's widgets' places from draw
and answers in the next update: more RAM and a frame late. Recommended: draw.)

**Only what's used is there.** Rio leaves out the procs an app never calls, so an app with three
buttons carries buttons and layout, not lists, dialogs or rich text.

## Layout

- **Top to bottom by default**, each widget as tall as its font says and as wide as the space (a
  margin from the theme), so most screens need no layout calls at all.
- **A row**: `ui.row()` ... `ui.end()` puts what's between side by side, each as wide as its text, or
  sharing what's left (`ui.row({0, 0, 60})`: two even, one 60 pixels).
- **A form** (the table that matters most): `ui.form()` lines a label column up beside the controls,
  the column as wide as its widest label, so a settings screen lines up on its own. Fonts of other
  sizes just change the measures (pc.textSize).
- **A box that scrolls**: `ui.scroll(height)` ... `ui.end()`: what's in it scrolls to keep the focused
  widget in view, and with the wheel or a stick.
- **Panels side by side** (a list and its details): a row of two columns, each a column of widgets.

## The widgets (a small set first)

| call | what it is | keys |
|---|---|---|
| `ui.title(s)`, `ui.text(s)` | a heading; words, wrapped | (not focused) |
| `ui.button(s) -> Bool` | pressed this frame | Enter, Space, A; its Alt letter |
| `ui.check(s, &b) -> Bool` | on or off | Space, A, Enter |
| `ui.choice(s, &i, names) -> Bool` | one of a few, shown in place: `< Normal >` | Left and Right (the d-pad's), or Enter for the next |
| `ui.number(s, &n, lo, hi) -> Bool` | a number: the "field with up and down on it" | Left and Right, or Up and Down while editing; typing a number; +, - |
| `ui.slider(s, &n, lo, hi) -> Bool` | the same, shown as a bar | Left and Right |
| `ui.field(s, text) -> Bool` | a line of text (pc.Field: the editing keys every app has) | typing; Enter done; on a controller, A opens the on-screen keyboard |
| `ui.list(items, &i) -> Bool` | rows to pick from, scrolling, typing jumps to a row | Up and Down, Page Up and Down, Home, End, Enter |
| `ui.tabs(names, &i) -> Bool` | pages along the top | Ctrl+Tab, LB and RB |
| `ui.ask(s, buttons) -> Int` | a question over the screen (Save changes? Yes / No / Cancel) | each button's letter, Esc cancels |
| `ui.toast(s)` | a few words, then gone (what the notice library does now) | (none) |

Each returns true in the frame it changes, so an app reacts there and nowhere else.

## Focus and keys

- **One set of keys everywhere** (plans/consistency.md): Tab and Shift+Tab, or Up and Down, go from
  widget to widget; Left and Right change the focused one's value; Enter (A) does it; Esc (B) backs out
  of a dialog, then a page. The pointer clicks. Nothing else to learn.
- **Alt letters, as Windows has them.** `"&Save"` makes S its letter: Alt+S presses it (a field: focuses
  it). The letter's underlined only while Alt is held, so the screen stays quiet and the letters are
  there for whoever looks. Kept out of a controller's way (it has no Alt).
- **The focused widget is clear**: a highlight that slides to it (a few frames, eased), the one
  animation that makes a screen feel modern and tells the eye where it went.
- **The hint bar** (`ui.hints()`, one line at the bottom): the focused widget's keys, in plain words,
  "Left Right change  Enter save  Esc back", for the keyboard or the controller, whichever was used last.

## Linking widgets to commands

An app's commands written once, as the command list already has them (pc.Command: a label, its keys,
what it types):

    commands := [2]pc.Command{{label = "&Save", keys = "Ctrl+S", key = 's' | pc.CTRL}, ...}
    commandList* :: proc() -> []pc.Command do return commands[..]
    ...
    if ui.command(commands[0]) do save() # a button: its label and its keys shown, pressed by a click,
                                          # Enter, or its key typed anywhere on the screen

So the button, its shortcut, the command list and the hint bar can't disagree, and using the buttons
teaches the shortcuts.

## Looks

- The theme's colors (the theme roles every app has) and Rinc's font; flat, simple borders.
- An app may change any of it, rarely (a game's own menu): `ui.style`, a struct of the colors, the font,
  the margin and spacing, set once (or `ui.style = ui.Style{...}`).

## Text to read (later)

`ui.text` wraps plain words. Richer text (headings, emphasis, code, links, lists) is what Help already
draws from Markdown; that renderer, made a library both use, gives apps `ui.markdown(s)` for a first-run
tip, an about box or a game's story, without a second renderer. Small animations (a toast sliding in, a
dialog fading) come with the same easing as the focus highlight. Later, not in the first chunk.

## What it can't do

- **The command list** is drawn by Rinc itself, in C, over any app (it's how a controller reaches Home),
  so it can't be made of the Rio library; it can share its look (the theme, the spacing, the highlight)
  and its keys, so they feel the same.
- **Edit's code view and Paint's or Maps' canvases** stay their own: the library is for the forms, lists,
  menus and dialogs around them.

## In steps

1. The core: `begin`, `end`, top to bottom, rows, forms; `title`, `text`, `button`, `check`, `choice`,
   `number`, `field`; focus, keys, the pointer, Alt letters, the hint bar; a kitchen-sink demo app; its
   code and RAM measured on the board, and kept small.
2. `list` with scrolling, `tabs`, `ask`, `toast` (the notice library folded in), `command`.
3. One real app moved onto it, to learn from (Themes or Colors: forms and lists; or Home), then the
   others as plans/consistency.md ranks them, a chunk each.
4. Rich text from Help's renderer; the small animations.

## The on-screen keyboard (its own item)

For a controller (and, later, a touch screen): a keyboard drawn over the bottom of the screen when a
text field wants typing and no keyboard is being used: the d-pad moves, A types the key, B is
Backspace, X Space, Y Shift, LB and RB move the cursor, Start is Enter. Recommended: Rinc's own, as the
command list is, so it works in every app (Edit, the console, a game's name entry), not only the UI
library's fields; what it types goes into the queue key() reads, so apps need nothing new. An app (or
ui.field) asks for it with one call; it gives way the moment a real key is pressed. Its keys follow the
keyboard's layout once layouts come.

## Chosen (the user, 2026-11-28)

The recommendations: the UI in draw*; Alt letters underlined only while Alt is held; ui.command; the
on-screen keyboard Rinc's own; rich text and animation in step 4; the first app to move onto it, left
open (Themes or Colors recommended). And: lightweight on the screen too, little fanfare.

## Done

Step 1 (2026-11-28): library/ui.rio: begin and done (end is Rio's), title, text, button, check, choice
(its names apart by |: "Slow|Normal|Fast"), number, field, row(n), hints, back, key, style; focus by the
order of the calls, the keyboard, Alt letters (Alt with a letter now reaches apps on every Rinc as
's' | pc.ALT, as Ctrl's does), a controller and the pointer; the focus highlight sliding. apps/uidemo.rio;
tests/ui.py (and rinc -click, for a test's clicks). Its cost, against an empty app: about 8 KB of code and
1.3 KB of data (the demo's own values in it); on the board, the demo draws in 1.3 ms a frame.

Rinc's font whole by default (the user, 2026-11-28: full height, less between rows): rows 12 high, a pixel
apart, the same room as before, accents fitting. (pc.Field takes ASCII alone, typed: a text field past it
is to do.)

Step 2 (2026-11-28): tabs, list and item (chosen), ask (the widgets under it answering to nothing),
toast, command (its key typed anywhere, its keys in the hints). The demo has them; tests/ui.py drives
them. Then (2026-11-28): Alt letters on the pages; || an | in a list of names (as && an &); Left and Right
reaching a field (its cursor: the editing keys pc.Field has, Shift selecting, Ctrl by words); a list's
scroll shown, a thin bar at its right; the command list showing an app's labels without their & (&&: &).
Step 3 (2026-11-29): Themes moved onto it: its list (each theme's ramp drawn in its row: ui.item's
indent, ui.last), its preview (ui.space), buttons for what were keys (each letter still works alone),
Delete asking first (ui.ask), names typed in a field (ui.entered), messages as toasts; its colors its own
theme's (ui.style), so a theme used shows at once. Its code 14 KB to 24 KB (the library's), data +1.3 KB;
on the board it draws in 3.2 ms a frame. And from it, in the library: a plain letter is its widget's,
with no field focused (as a Windows dialog has it); keys in order, a focus change at a time (keys after
one wait a frame, so a paste or quick typing lands where focus is as each comes); keys typed as a screen
changes kept for the next; a letter two widgets share said in the log, once.
Home (2026-11-29): its search and list on the ui (ui.find: a search steering the list after it).
Files, Colors and Log (2026-11-29, a batch): Files' menu, Open with, questions (rename, copy, new, delete)
and text viewed on the ui (ui.menu, ui.askText, ui.view), its list its own still (its many picked, the
anchor, cut and paste: ui.list's many-picking, later, would take it on); Colors' 256 on ui.grid (the app
drawing each cell, ui.cellBox), its bands' gaps now lines; Log as a choice of the apps and its log viewed,
wrapped, each line's color (ui.view's wrap and colors: its 8 KB of rows gone). In the ui from them:
ui.placeAt, ui.hint, ui.pending, Tab with nowhere to go the app's, keys after a menu's or question's
answer kept for the next screen, a frame's keys read only as far as there's room (the rest wait in
Rinc's queue).
Files' list (2026-11-29): ui.list picks many now (marks, the app's, a Bool a row; Shift, Ctrl, Ctrl+Space,
Ctrl+A, a controller's X), and Files' list is it, with its find (appKeys: Space and Delete always Files'),
its scroll bar, its hints. In the ui from it: ui.modal, ui.rowAt, the select color; a frame's keys read
from Rinc's queue only up to the first that may change something (the rest left there, so the command
list, opened on one, gets what follows), and Rinc's queue asked each frame (so it isn't dropped); a
menu or a question takes the first of its letters typed, the rest the next screen's; after an answer,
the widgets under it answer at once. An Alt letter (or a letter alone) presses a button only: a check, a
choice, a value, focused (the user, 2026-11-29).
The library in a folder (2026-11-29): library/ui/ui.rio (its words, style and what it keeps) and its
parts (frame, layout, fields, lists, dialogs, view, grid, hints), included in order; Rinc's library
built in and installed with its folders (tests/folderlib.py: one from the card). The same code; an app
about 350 bytes shorter of room (each file's record, kept for its errors).
Testing and refining (2026-11-29): tools/uifuzz.py drives every app on the ui at random, with a probe in
the test card's copy of the library (tools/uiprobe.rio: nothing under a dialog changes, values in their
bounds, Esc a dialog's alone, the focus box on the screen; browsing changes no files; a layout that
won't settle), 18 runs in ctest; tests/uiprops.py the same of a test app. Found and fixed, each with a
test: Esc closing a menu was the app's back too; a plain move picked the row (so Ctrl+Space took it
away); rowAt answered rows past a list's last; a view focused showed nothing; lists ended in different
places (ui.rowsLeft); "Nothing matches" Home's alone; words cut mid-word (ui.fitted, the comma left off);
going up a folder selected it; a terminal's Esc (kitty's, xterm's) dropped.
Fonts, flex and plain (2026-11-29, the user: layouts for any font, fixed or proportional; flex on any
widget along the way they go, laid out by last frame's sizes and a frame held rather than one shown
wrong; a plain background asked for, not a rule): ui.style.font and pad, every width measured
(a table of a font's ASCII widths, a byte each, four fonts kept: no host call a character); ui.next({plain,
font, flex}) the next widget's own way (ui.fonts for fonts by number: a struct holding a font is too big
to pass); pc.holdFrame (the core, a frame not shown, never two in a row); Home and Log's lists flex,
plain. tests/uifonts.py, tests/uiflex.py, tests/holdframe.py.
Next: Help (its own text view, Markdown: step 4), the console, Edit, and Studio's apps on the ui where it
fits; nested layouts (a column in a row: Themes' list beside its preview, by hand now); and the later
ideas below.

Later (the user, 2026-11-28; to weigh):
- Little icons on labels, and an app's own drawing beside a widget: maybe ui.last(), the box the last
  widget took, for the app to draw in or beside.
- A list's colors: its background, a row's own color.
- Text past ASCII in a field (UTF-8: the cursor by characters), and the field's keys as an editor's.

## What was to choose

1. The UI in `draw*` (recommended), or kept between update and draw.
2. Alt letters underlined only while Alt is held (recommended), or always.
3. `ui.command`, linking a button to its command (recommended), or buttons and commands kept apart.
4. The first app to move onto it: Themes or Colors (forms and lists), or Home (seen most).
5. The on-screen keyboard as Rinc's own, for every app (recommended), or the library's alone.
6. Whether rich text and animation wait for step 4, as here.
