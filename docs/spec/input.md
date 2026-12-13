# Input

A Rinc reads its keyboard and controller before each frame, and an app sees the same values for the whole
frame. A Rinc may have no controller, or (in principle) no keyboard; the procs then give 0 or -1.

## Buttons

`pc.btn(b)` is 1 while button `b` (a `pc.Button`) is held, and 0 otherwise:

| `b` | button | keyboard | controller |
|---|---|---|---|
| `.left`, `.right`, `.up`, `.down` | the arrows | arrows | d-pad, or the left stick pushed past half way (but not in pointer mode: see below) |
| `.a` | A | V | A |
| `.b` | B | C | B |
| `.x` | X | X | X |
| `.y` | Y | Z | Y |
| `.lb`, `.rb` | LB, RB | | shoulder buttons (pressing one also types Shift+Tab or Tab: see below) |
| `.ls`, `.rs` | LS, RS | | sticks pressed in |
| `.start` | Start | | Start: the app's own, for its pause and its menus |
| `.back` | Back | | Back, or a SNES pad's Select: an app never sees it held (it opens the command list: see below) |

`pc.btnp(b)` is 1 in the frame `b` is pressed, and again while it's held: after 15 frames, then each
4th, as PICO-8's `btnp` (a menu's step, held). `pc.dpad()` is the arrows held, a `[2]Int` of -1, 0 or 1
each way (`{1, 0}`: right); `pc.dpadp()` is the arrows as `btnp` has them, one way at a time (left or
right before up or down), for moving a step on a grid. `pc.keyButton(k)` is the button an arrow key
from `pc.key()` is (`pc.LEFT` to `pc.DOWN`), so `pc.btn(pc.keyButton(k)) == 0` says it was typed (over serial,
say), not held.

The face buttons are named as on an Xbox controller, in order of importance, so an app that needs one
button uses A; on a controller with letters of its own (a SNES pad), each is the button with its
letter.

## Players

Each of these takes a player last, 0 to 3: `pc.btn(.a, 1)`, `pc.btnp(.start, 2)`, `pc.sticks(3)`. Left out, it's player 0: the keyboard and the first controller, a button held if
either holds it. Each controller is a player's as it's plugged in, the lowest number free, and keeps it
while it's there, so unplugging one doesn't renumber the rest. `pc.controllers()` says which players have
one: bit k is player k's (`pc.controllers() & 2`: player 1 has one), for a game to show who's there, or
ask for another. A player with no controller, or one past 3, holds nothing.

Back (a SNES pad's Select), any player's, opens the [command list](apps.md#its-commands), and again
closes it: a pause, with the system's commands (home first) there for a controller, the app and its
sound waiting under it, and any player's d-pad, A and B working it. So no app sees Back. Start is the
app's own, for its pause and its menus.

Over serial, where a terminal sends keys only as they're typed, a developer's tool can hold buttons
the way kitty's keyboard protocol says when keys go down and up: `ESC [ 1 ; 1 : 1 C` presses right,
`ESC [ 1 ; 1 : 3 C` lets it go (A, B, D: up, down, left), and `ESC [ 118 ; 1 : 1 u` and `: 3 u` V, the A
button (`99` C, `120` X, `122` Z). A press is typed too, a release isn't; a button still held when
another app starts is let go. So a test can play a game on a board.

## Sticks and triggers

`pc.sticks()` gives a `pc.Sticks`, a controller's sticks and triggers at once: `left` and `right`, each
a stick's position, x (+ right) and y (+ down), from -1 to 1, and `triggers`, left and right, from 0 to 1.
Within 0.15 of the middle a stick reads 0, and beyond that it's rescaled to reach 1 at the edge, so a
resting stick reads 0. Without a controller they're 0. Each takes a player too
(above). A controller with no sticks (a SNES pad, whose d-pad its maker gives as one) has none here:
its d-pad is the arrows.

## Typed text

`pc.key()` takes the next key typed from a queue, or gives -1 when it's empty, for text and for editing
it, all in the order they came. The queue keeps what's typed for an app that reads it: in a frame where
the app doesn't call `pc.key()`, what's waiting is dropped as the frame ends, so a game that reads no keys
(its V, C, X and Z, say, which type as well as press) doesn't collect them, and when it starts to (a name
to type) it gets what came since. An app reading keys each frame keeps all that's typed ahead:

| key | |
|---|---|
| a character | what's typed, a character at a time, as its code point (Unicode's number: `'a'` is 97, `'\u{E9}'` 233, `'\u{4E2D}'` 20013), after the keyboard's layout and Shift: `'A'` with Shift, `'@'` with AltGr where that types it |
| 8, 9, 13, 27 | Backspace, Tab, Enter, Esc |
| `pc.LEFT`, `pc.RIGHT`, `pc.UP`, `pc.DOWN` | the arrows |
| `pc.HOME`, `pc.END`, `pc.DELETE`, `pc.PAGE_UP`, `pc.PAGE_DOWN` | the editing keys |
| `pc.F1` + 0 to 11 | F1 to F12 (where the Rinc gets them: a browser keeps F5, F11 and F12 for itself too, and the desktop's F11 is its whole display) |
| `pc.COMMAND` + n | one of the app's own commands, picked from the command list (see [its commands](apps.md#its-commands)) |

The keys that type nothing start at `pc.LEFT`, 0x110000, past Unicode's last code point, so no character
can be one. Every key says which modifiers were held with it, as bits added on: `pc.SHIFT`, `pc.CTRL`,
`pc.ALT`, together `pc.MODS`. A key that isn't a character (all but what's typed, and Esc) takes all three:
Ctrl+Right is `pc.RIGHT | pc.CTRL`, Shift+Tab `pc.TAB | pc.SHIFT`. A character with Ctrl or Alt held is the
character as it's typed without them, with their bits: a letter small, with Shift's bit too (Ctrl+S is
`'s' | pc.CTRL`, Ctrl+Shift+Z `'z' | pc.CTRL | pc.SHIFT`, Alt+B `'b' | pc.ALT`); any other as Shift makes it,
without Shift's bit, since the character says it already (Ctrl+= is `'=' | pc.CTRL`, Ctrl+Shift+= `'+' |
pc.CTRL`, Ctrl+0 `'0' | pc.CTRL`, Alt+1 `'1' | pc.ALT`, Ctrl+Space `' ' | pc.CTRL`; the keypad's too). Such a
key isn't typed as well: what's typed comes with no Ctrl or Alt. Where Ctrl and Alt together are AltGr
(Windows'), and it types a character, the character is what comes, not the key with Ctrl and Alt. (A
terminal sends Ctrl+letter as one byte, 1 to 26, which Rinc reads so; but its Ctrl+H, Ctrl+I and Ctrl+M are
the bytes of Backspace, Tab and Enter, its Ctrl with a digit or a mark a byte of its own or none, and its Alt
an Esc before the key, which Rinc can't tell from Esc and then the key; so from a terminal they're those,
unless it sends keys with their modifiers, as xterm's and kitty's ways do: `ESC [ 27 ; 5 ; 61 ~` is Ctrl+=.)
Enter and Backspace don't take Shift, as it's easily still held from typing. So `c & ~pc.MODS` is the key
without its modifiers, and an app that doesn't care about them can use that; `pc.keyBase(c)` is the same,
but keeps Ctrl and Alt on a character (`'s' | pc.CTRL`, not `'s'`, which is typed; `'0' | pc.CTRL`, not
`'0'`), for an app's switch of its keys, so `case '0'` is never Ctrl+0; `pc.isText(c)` says whether it's a
character typed.

A zoom is the same in every app that has one: Ctrl+minus zooms out, Ctrl+plus (Ctrl+= or Ctrl+Shift+=) in,
Ctrl+0 back to as it starts; and `-` and `+` alone too, where the app has no other use for them.

The names are constants, so a key with its modifiers is one too, in a command list as anywhere:

```rio
log(pc.ENTER, pc.UP | pc.SHIFT == pc.UP + pc.SHIFT, 's' | pc.CTRL == pc.keyBase('s' | pc.CTRL | pc.SHIFT))
log(pc.keyBase(pc.UP | pc.SHIFT) == pc.UP, pc.keyBase('s'), pc.isText('\u{E9}'), pc.isText(pc.UP), pc.isText('s' | pc.CTRL))
log(pc.keyBase('0' | pc.CTRL) == '0', pc.keyBase('0' | pc.CTRL) == '0' | pc.CTRL, pc.keyBase('B' | pc.ALT) == 'b' | pc.ALT, pc.isText('=' | pc.CTRL))
```

```output
13 true true
true 115 true false false
false true true false
```

`pc.modsHeld() -> Int` says which modifiers are held now, with the same bits: `pc.CTRL` while Ctrl is down,
say, or locked (tapped twice). It's for what goes on while one's held, as the editor's Ctrl+Tab walks back through its files
until Ctrl is let go, or the arrows held with Shift selecting. Where Rinc can't tell (in a terminal),
it's -1. In a pointer app (`pc.Pointer.ui`, below), a controller's left trigger, held, counts as Shift
and its right one as Ctrl, so its d-pad selects as the arrows do (a game's triggers stay its own:
`pc.trigger`).

`pc.keyHeld(k) -> Int` is 1 while key `k` is held down, and 0 otherwise: `k` as `pc.key()` gives it, without
the modifiers (a letter in either case, 32 Space, 13 Enter, 8 Backspace, 134 Delete, 128 to 131 the arrows,
the rest as the table says), its key as the keyboard's layout has it. It's for what goes on while a key's
held in a pointer app, whose keys type rather than hold buttons: Maps and Paint draw while Space is held
and the arrows move. Where Rinc can't tell (in a terminal) it's -1, and while a system combination's held,
0. `rinc -hold` holds keys too, for tests: `space`, `enter`, `delete` and the other editing keys by name,
`keyq` for Q, and the arrows' names.

A controller's RB types Tab as it's pressed, and LB Shift+Tab, so anything moved through with Tab works
from a controller too. Caps Lock types letters as capitals (with Shift, small), on every Rinc; other keys (the system key and the like) add nothing. A Rinc drops what's typed beyond 63 keys waiting,
and one fed text faster than that (a serial port, a paste) waits for room. Keys also hold buttons down
while they're held (the arrows, V, C, X and Z), so an app reads them either way: in a game. In a pointer
app (`pc.Pointer.ui`, below) the keyboard types, and only its arrows are buttons too; there a
controller's A and B, with the pointer hidden, type Enter and Esc, so one works such an app through the
keys it reads.

## A line of text, edited

`pc.Field` edits a line of text as a text box does (in Windows, say): a name to give, something to
find. It holds the text, in room of the app's own, the cursor, and the selection's other end:

```rio fragment
room: Blob[..32]
name := pc.Field{text = room}
name.set("tune.png")       # its text, all of it selected
name.select(0, 4)          # just "tune": typing takes its place
c := pc.key()
if c >= 0 and not name.key(c) # (Enter and Esc aren't its: the app's)
  log("the app's key", c)
end
name.draw({10, 100}, 30, 7, 2, 10) # 30 characters across, scrolled to show the cursor: text, selection and cursor colors
```

| key | |
|---|---|
| typing | in place of what's selected, while there's room |
| Backspace, Delete | the character before or after, or what's selected; with Ctrl, a word |
| left, right | a character, or with Ctrl a word; with Shift, selecting; with nothing held, out of a selection to that side |
| Home, End | its start, its end (with Shift, selecting) |
| Ctrl+A | all of it |

`key(c)` says whether the key was the field's; the rest (Enter, Esc, Tab, up and down) are the app's.
`set(s)` gives it new text, all selected; `select(from, to)` selects from `from` to `to`, the cursor at
`to`; `selected()` says whether anything is. Its `text` is the app's own room, so the app reads it
there: `name.text.asString()`.

A terminal's escape sequences (`ESC [ A` for up, `ESC [ 3 ~` for Delete, and so on) become the key codes
above, so a Rinc fed by a serial terminal types the same keys. Modifiers come as xterm sends them:
`ESC [ 1 ; 5 C` is Ctrl+Right, `ESC [ Z` Shift+Tab, and `ESC [ 27 ; m ; k ~` key `k` with modifiers `m`.

## The pointer

A mouse moves a pointer, and Rinc draws it: a small arrow over the screen. Moving the mouse or pressing one of its buttons shows
it; typing hides it, as do the arrows (the d-pad's too), a controller's center buttons (Start, Back and
guide) and the system key, and so does the mouse leaving the window, unless a button's held. So it's
there only while it's in use, and a drag goes on outside the window till the button's let go.

Without a mouse, the system key moves it too: with the arrows (or a controller's guide button and
d-pad), a pixel a frame, faster the longer they're held, and V and C (A and B) are its primary and
secondary buttons. That's every Rinc's pointer, in any mode but `none`; the app sees just the pointer.

`pc.pointerState()` gives all of it, as it is this frame (asking again in the same frame gives the
same), as a `pc.PointerState`:

| field | |
|---|---|
| `at: [2]Int` | where it points, in screen pixels |
| `primary: Bool`, `secondary: Bool`, `middle: Bool` | its buttons held: the left one, the right one, the middle |
| `shown: Bool` | it's drawn now |
| `scrolled: [2]Int` | the whole steps scrolled this frame: across (+ right), and up and down (+ up, away from you, as on a wheel); a trackpad's fractions of a step wait for the frames after |

`pc.pointer(mode)` says what the pointer is for, until the app ends, with a `pc.Pointer`:

| mode | |
|---|---|
| `game` | each app's to start: the mouse's only; the left stick is still the arrows |
| `ui` | a pointer app's: a controller's too, its left stick moving the pointer (faster the further it's pushed), its right one scrolling, and A and B its primary and secondary buttons while it's shown (still `pc.btn` 4 and 5 too; hidden, they type Enter and Esc, and don't show it). The keyboard types: V, C, X and Z aren't buttons here |
| `none` | it's never shown |

The d-pad is the arrows in every mode, and everything a pointer does should have keys too, since not
every Rinc has a mouse or a controller. A list that a click picks from, and the arrows too:

```rio
items := [3]String{"Play", "Options", "Quit"}
picked := 0
clicked := 0
pc.pointer(pc.Pointer.ui)
update* :: proc()
  k := pc.key()
  for k >= 0
    switch
    case k == pc.UP
      picked = (picked + 2) % 3
    case k == pc.DOWN
      picked = (picked + 1) % 3
    end
    k = pc.key()
  end
  p := pc.pointerState()
  down := p.primary.toInt()
  y := p.at.y
  if down == 1 and clicked == 0 and y >= 100 and y < 100 + 3 * 10
    picked = (y - 100) / 10
  end
  clicked = down
end
draw* :: proc()
  pc.cls(1)
  for i in 0..<3
    c := 6
    if i == picked
      c = 7
    end
    pc.print(items[i], {140, 100 + i * 10}, c)
  end
end
```

## Time

`pc.appTime()` is the seconds since the app started (each start: an app called back to starts again),
as a `Float`, and `pc.appTime(true)` starts it from 0 again (after giving the time), so the microseconds a `Float` keeps are
there for as long as an app runs, not lost as a board stays on for days. On the desktop and the web, it's
the board's clock (board speed: what the app's work would have taken on the Fruit Jam), unless `-turbo`.

### When a press came

A frame sees a press only as it starts, so its time is a frame's (a 60th of a second, at best). Rinc keeps
when each press came, as it came: `pc.pressTime(b)` is the app time (as `pc.appTime()` counts it) of
button `b`'s latest press, or -1 if it isn't among the latest 16 presses kept (any button's, any player's;
a key that's a button counts), or came before `appTime`'s 0 (before the app started, or its last reset).
It takes a player last, as `btn` does. A board stamps each press as its USB report comes (every 1 to 8
ms), the desktop and the web as their key and controller events came (their own times, on the same
clock); a press none of them stamps (a stick pushed over, a key typed over serial) has the time of the
frame that found it held.

A rhythm game judges a hit by it, whatever the frame rate: the song's notes are times from its start,
in ticks of 1/120 s (the songs library's), and the game notes the app time the song started:

```rio
NOTE_TICKS :: 480        # (the note to hit: 4 seconds in)
LATENCY :: 0.0           # (seconds to take off: a setting, measured once)
songStart := pc.appTime() # (as the song starts)
said := ""
update* :: proc()
  if pc.btnp(.a) == 1
    hit := pc.pressTime(.a) - (songStart + NOTE_TICKS / 120.0) - LATENCY # (seconds late: - early)
    said = if abs(hit) < 0.04
      "perfect"
    case abs(hit) < 0.1
      "hit"
    else
      "miss"
    end
  end
end
```

And who pressed first, of two players, is whose time is lower: `pc.pressTime(.a, 0) < pc.pressTime(.a, 1)`
(each checked not -1 first), however close they came within a frame.
