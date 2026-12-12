# Compatibility: what to lock before sharing

The user (2026-12-12): before Rinc and Rio are shared (by Christmas), lock what would break apps,
libraries or files later. No version numbers in formats where it can be helped (each costs code): files
grow only by additions an older file simply lacks. Nothing here is decided yet; each item is a
recommendation for the user to settle. Highest risk first.

## Checked (2026-12-12)

- Built-in names can be shadowed (`abs := 5`, a proc named `min`): adding `pi`, `tau` or any later
  builtin breaks no program.
- Code can't add methods to another module's types (`m.Map.mine*` is an error): a library adding a
  method breaks no app.
- `pc.key()` already gives Unicode code points for what's typed, after the layout and Shift (keys that
  type nothing from 0x110000): text input in any language fits it as it is.
- Text files are versioned today: `rinc music 1` to `3` are all read, `rinc sound 1`, `rinc map 4`
  (Maps stopped reading 1 to 3 on 2026-12-09).

## High risk

1. **Enums growing.** Decided and done (the user, 2026-12-12): a switch on another module's enum needs an
   `else` ("a switch on another module's enum needs an else (it may gain values)"), so pc and the
   libraries can add values. An enum declared exhaustive, for a library that wants to promise its values,
   can come later (a context word).
2. **The board's RAM.** SRAM has 44 bytes spare beside the 256 KB app space. Any firmware feature that
   needs RAM later would take it from apps, and Paint has 1,456 bytes free running. Decided (the user, 2026-12-12): apps get 256 KB, all
   of it SRAM (a Waveshare RP2350 board without PSRAM ordered, to check). Recommend: decide
   the app space now and keep a firmware reserve (some KB, from what's there: the sd.c files kept open,
   the FFI slots at 16 bytes each in two VMs), and promise the app space and the compiler's room as
   numbers in the spec.
3. **Library names and their public parts.** Done (2026-12-12): libraries named as their apps, where the
   app is the library's editor: `tilemap` is `maps`, `song` is `songs` (Paint and Sound stay lower level);
   code imports them with a short name (`import maps as m`, `import songs as s`). The songs library's
   room layout sizes (PATTERN_BYTES, USE_BYTES, PLACE_BYTES) aren't exported, and sound.md says
   pc.songPlay's room is the library's to lay out. Still open: a struct's fields are all public when the
   struct is (Rio has no private fields), so a Sheet's flag bookkeeping (flagsAt to flagValues) is
   visible; Rio could let a field be private (its name without `*`, as a top-level name is), which would
   break code reading fields now unless fields stay public by default. The layer API (a layer value) too.
4. **Formats that must change for features already planned.** Songs' rhythm (meters, a pattern's beats
   shown, triplets, holds of any length, notes started within a step) and sprite flags shared by value
   both change what's stored or returned. Recommend: do them now, so the formats shared are these; and
   from then on files only grow by lines and fields an older file lacks (read as their default), so no
   version is read but the one there is. The old `rinc music 1` to `3` readers could go then too
   (converting Studio's and Rinc's songs once), if the user wants the code back.
5. **Native code fitting.** Only the board counts machine code, so a program can run on the desktop and
   not on the board. Once the desktop counts it too, programs that ran there could stop. Recommend: the
   Thumb-2 size count on the desktop before sharing.

## Plans for review (2026-12-12)

- **Libraries and their names, done:** `maps` and `songs` (the app is Songs now), imported in games as
  `import maps as m` and `import songs as s`; the editors keep `ma` and `sg` (their own `m` and `s` are
  the map and a sound). Songs' clipboard kind is "songs".
- **The firmware's RAM reserve.** SRAM: 256 KB the app space, 150 KB the two screen buffers (kept: one is
  shown while the other's drawn, no racing the beam), the rest the firmware's, 44 bytes spare. Plan: free
  about 8 KB as a reserve, then a build check that fails if what's spare drops under it, so a feature
  later pays for its RAM in the same change. Where from (sizes from the board's build): the log, 4 KB to
  2 KB; the console's log (rinc_nestLog), 2 KB to 1 KB; the app names (2.2 KB) and help folders (1.5 KB)
  read when wanted, not kept; the source paths (1.4 KB) and a 1 KB text buffer shared with something
  that's never at the same time; the FFI slots (16 bytes each, 122 in each of two VMs: 3.9 KB) cut with
  plans/host-procs.md's merges. Not the screen buffers, the compile stack (6 KB) or USB's pool.
- **Thumb-2 size counted on the desktop.** jit.c's code generator is plain C: on the desktop it runs into
  a counting buffer (written, never run), so the survey and the layout know each native proc's machine
  code there too, and a program that won't fit the board fails on every platform, saying how much more.
  The JIT's code and its emulated tests (qemu) already check it's the same code; a test compiles the
  corpus' native procs both ways and compares sizes.
- **Classes for what's internal (the user, 2026-12-12: preferred to the plan below).** `Box* :: class`, as
  C++'s: a value type like a struct (copied, by value, no references), but its fields private unless
  marked `*`, and only its own module making one with its fields (a literal); outside, code gets one from
  the module's procs, copies it, and calls its exported methods. Structs stay as they are: data, fields
  public. Questions: a class's zero value (`b: lib.Box`, a field or an array of them) allowed outside, so
  it can be held (yes, I'd say: zero values, copies and passing, but no literal); `class` read by people
  from Java, C# or Swift as a reference type (the docs say value, as C++'s); a word taken as a name today?
  (contextual after `::`, as `enum` and `union` are, so no). Then Sheet and Song could be classes, their
  working fields private.
- **Private fields, by their type (the user's first idea).** Fields stay public: a struct's data is usually
  meant to be read. A field whose type isn't exported (a private struct, or a private alias as a marker:
  `Pos :: [2]Int` without `*`) is private too: outside its module, it can't be named, read or set, and a
  literal leaves it at its zero. Today that compiles (`b.hidden.n` and `b.key` read from outside), so it's
  a change before 1.0; it breaks only code naming such fields from outside, rare now. A Sheet's flag
  bookkeeping would then be `flagsAt: Offset` with `Offset :: Int` private.
- **i18n of an app's title and description.** Now its main file's first comment line (`# Title: what it
  does`), one language. Plan: the first line stays the default; lines after it, `#es: Título: qué hace`,
  one per language (a code and a colon), the launcher and Files picking the one for the language set. An
  app without them shows the default, so it's an addition; decided before sharing so apps can carry them.
- **Music's rhythm:** studio/plans/songs-rhythm.md (a meter line, a start within a step: both optional).

## Medium risk

6. **`pc.imageSpriteFlags`' layout.** If flags are shared by value (4 above), what it returns changes:
   do it with the rhythm work, before the freeze.
7. **Physical keys.** `keyHeld` and `key` are by character, so WASD on an AZERTY keyboard is ZQSD. A
   call for keys by position can come later (an addition), but games written now will use letters:
   say so in the input spec, and recommend the d-pad and buttons for movement.
8. **Alt+Tab.** If the system takes Alt+Tab (as Sys+Tab), apps that use it lose it. Decide before
   sharing.
9. **Libraries' own words.** The UI library and others show English (dialogs, notices). If translating
   them later means new parameters, that breaks; a table of strings they read, English by default,
   keeps it an addition. An app's title and description in other languages can be optional fields.
10. **Sounds changing.** A wave that sounds different (a smoother noise) changes every song using it:
    new sounds as new choices, never the old ones changed.
11. **Rio's keywords.** A new keyword breaks a program using it as a name; Rio's plan already makes as
    many contextual as it can before 1.0. Same for `pc` names: none can be removed after the freeze.

## Low risk (additions)

- Glyph changes (rinc12's brackets), the new logo, gradient lists for colour 0 (black by default), new
  `pc` calls and optional parameters, new library procs and struct fields (at the end), new apps.
