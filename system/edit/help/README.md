# Editor

The editor (`system/edit/edit.rio`, a system app) edits a file at a time, by
path (an app's source, its other files, its help, its saves), up to 32 KB, with the keys of most
editors. Ctrl+O opens one through Files, and Ctrl+Shift+S saves as another, through Files too, which
asks where. F5 saves it and runs the app or project it's in (a new file: a new project, its name asked
first), and the system key with Tab comes back
to the editor. If the app stopped with an error, a compile error or a runtime one, the editor comes
back at it: in the file it was in (one of the app's parts, say), the cursor on it, and what was wrong
at the bottom. Ctrl+Shift+P (or the system key with P) lists every command, with its keys.

Projects are where apps are worked on: `chord+` is app `chord` in work, in `/projects`, with saves
of its own (a copy of the app's), so trying things can't spoil the app's. An installed app's files are
read only, for reading; saving one saves it in the app's project, made from the app first, and F5
on it, unchanged, runs the app. Files (or the console's `install chord`) installs project `chord+` as
the app.

The app or project of the file it has open is the active one, the whole Rinc's setting, and it starts
with what's active (another app can pick one for it), else the file it had last, where it was.

## Keys

| keys | |
|---|---|
| arrows, Home, End, Page Up, Page Down | move: with Ctrl, by words and to either end; with Shift, select |
| Ctrl+O, Ctrl+S, Ctrl+Shift+S | open a file (Files picks it), save it, save it as another (Files picks where) |
| Ctrl+Tab, Ctrl+Shift+Tab | the files had lately (the last 8), listed while Ctrl's held: Tab moves down it (Shift+Tab up), letting go of Ctrl opens the one picked where it was, and Esc closes it. A quick Ctrl+Tab goes back and forth between two |
| Ctrl+W | close this file: out of the files had lately, the one before it opened where it was (none left: a new file). Not saved: Ctrl+W again drops the changes |
| F5, Ctrl+N | save and run its app or project, start a new file (not saved yet: it asks first, Enter for the new one, Esc to keep this; Ctrl+Tab gets back to the one before) |
| Ctrl+Shift+P | every command, to type to narrow and pick one (the system's list: the system key with P too) |
| Ctrl+Z, Ctrl+Y (or Ctrl+Shift+Z) | undo, redo |
| Ctrl+X, Ctrl+C, Ctrl+V | cut, copy, paste (the whole line, with nothing selected), on the clipboard every app shares: text another app copied pastes here too |
| Ctrl+A, Ctrl+L | select all, select the line (and the next, again) |
| Tab, Shift+Tab | indent, outdent (the selected lines) |
| Ctrl+Up, Ctrl+Down | scroll a line, the cursor kept in view |
| Alt+Up, Alt+Down, Ctrl+Shift+K | move the lines up or down, delete them |
| Ctrl+Shift+J | join the next line onto this one (or the selected lines) |
| Ctrl+Space | complete the word |
| Ctrl+/ | comment the lines (the selected ones, or the cursor's), or uncomment them; on a blank line, start a comment |
| Ctrl+Backspace, Ctrl+Delete | delete a word |
| Ctrl+Shift+A, B, X, Y | type a button, Ⓐ Ⓑ Ⓧ Ⓨ, which `pc.print` draws as a button's badge (for a hint that names one: "Ⓐ jump") |
| Ctrl+F, Ctrl+G | find (Enter finds the next), go to a line |
| Ctrl+H | replace: what to find, Enter, then what to put there; Enter replaces the one found and finds the next, Down skips it, Ctrl+Enter replaces them all |
| F12, Shift+F12, F2 | go to where the name at the cursor is declared; list every place it's named; rename it, everywhere it's that name |
| Esc | let go of the selection, or close the bar at the bottom |

With a mouse, a click puts the cursor there and dragging selects (past the top or bottom, scrolling),
and the wheel scrolls (sideways too, tilted, or on a trackpad, as far as the longest line in view). In
the list of apps that Ctrl+O shows, a click opens one, and a click outside the list closes it. A
controller's left stick moves the pointer, A clicks, and the right stick scrolls, up and down or
sideways.

## Writing Rio

Enter keeps the line's indent, and goes a step further in after a line that opens a block (`if`, `for`,
a proc and so on); `end`, `else` and `case` step back out as they're typed. In a comment line, Enter
goes on with the comment (its `#` again), and on an empty one, ends it. Tab and Backspace move by
whole steps of two spaces in the indent. Rio's keywords, strings, numbers and comments each have a
color of their own.

Ctrl+Space offers what could finish the word at the cursor, as Rio sees it there: the names in
scope (the proc's own parameters and locals first), with what each is (a variable's type, a proc's
parameters), and Rio's words that fit (a statement's, an expression's, `and`, `or` and `is` after a
value); then the file's own words. Names starting with what's typed come first, then ones with its
letters in order (`patC` finds `patternCount`). With just one, it's put in. After a dot, it's what's before the
dot has: a value's fields and methods (`len` and `push` too, where its kind has them), a type's
values and static procs (`pc.Rect.`), a module's names (`pc.`). The list opens only for Ctrl+Space,
never by itself, so typing is never held up: Rio's view of the file comes from checking it, up to the
cursor's line, and on the board a big app's check takes about half a second. Typing narrows the list;
Up and Down (and Page Up and Down) pick, Tab or Enter puts the pick in, a click puts one in, and Esc
or any other key closes it.

A pause (after typing, or opening a file) checks the whole file: its first error is underlined, with a
mark beside its line, and what it says shows at the bottom while the cursor's on that line. A key, the
mouse or a controller stops a check at once (the last one's marks stay), and it's checked again at the
next pause, so a check never holds up what's typed. Line numbers are off at first
(a mark beside the cursor's line stands in for them, and the top bar has its number): ^Shift+P,
Line numbers, shows them, and the editor remembers.

Saving a `.rio` file lays it out the one way, as `rio fmt` does: only spaces and line breaks change
(and a trailing comma may be added), and the cursor stays on the same code, where it was on the
screen. A list in brackets goes on one line, unless it ends with a trailing comma (then an item a
line) or has a line break after its opening bracket (then its items on a line of their own); add the
comma to put it over lines, and take it off, with Ctrl+Shift+J on the opening bracket's line, to
bring it back. Code between `# nofmt` and `# /nofmt` comment lines is left as it is. Ctrl+Z undoes
the layout.

F2 renames the name at the cursor everywhere it means the same thing, as Rio sees the whole app (one
check of all its files), so a local or a field of the same name elsewhere, and words in strings and
comments, are left alone. Type the new name and Enter; it looks (a moment, or about as long as a
check on the board; a key makes it wait, then it looks again), then says how many it found, in how
many files, and Enter renames them (Esc doesn't). Ctrl+Z undoes the whole rename, the other files
too, and Ctrl+Y redoes it. Only the project's own files change (its folder, and the folders in it):
a name declared outside it, a library's, pc's or another app's, isn't renamed ("Declared in
/lib/...: rename it there"), and nothing outside it is ever changed.

Shift+F12 lists every place the name at the cursor is named, in the list completion uses: each its
file and line, then what's on that line (a place outside the project by its whole path, /lib/...,
the bottom bar saying how many are outside). Up and Down pick, Enter (or a click) goes there, in its
file, and Esc or any other key closes it.

Undo groups typing by words, and goes back as far as the file was opened: it's kept on the card (the
editor's stash), so it's there after another app has run, or Rinc has started again. When
there's an app with unsaved changes, opening another or starting a new one asks first.
