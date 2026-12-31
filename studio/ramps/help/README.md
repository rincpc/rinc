# Ramps

Ramps (`studio/ramps/ramps.rio`) keeps rows of colors, each named: gradients for Paint's gradient
tool, and colors at hand to draw with. A file holds up to 16 ramps of up to 16 colors each.

## The ramps

The ramps are a list down the page, all 16 at once, each its name and its colors.

| keys | |
|---|---|
| Up, Down | the ramp before, after |
| Left, Right | the color before, after, in the ramp |
| C | the color picked from all 256, in Colors (Enter there picks it, Esc doesn't) |
| [ and ] | the color: the palette's one before, after |
| Space | a color after this one (the same: then change it) |
| Delete | this color out (Shift+Delete: the whole ramp) |
| A | a ramp after this one |
| F | filled between its ends: the palette's colors nearest to the ones between them (as Paint's gradient picks them) |
| Enter | rename it (Enter keeps the name, Esc doesn't) |
| Alt and the arrows | the color moved left or right, or the ramp up or down |

## Files

| keys | |
|---|---|
| Ctrl+S | save (the first time, Files picks where: `/save/ramp` to start) |
| Ctrl+Shift+S | save as |
| Ctrl+O | open |
| Ctrl+N | a new file (not saved yet: it asks first, Enter for the new one, Esc to keep this; Ctrl+Tab gets back to the one before) |
| Ctrl+Z, Ctrl+Y | undo, redo |
| Ctrl+Tab | the file before |

Paint's Ctrl+E opens its ramp file here, at the ramp it has picked; Esc then saves it and goes back
to Paint, which reads it again.

Ctrl+Shift+P (or the system key with P) lists every command.

A file is text: `rinc ramp 1`, then a line for each ramp, its name, a colon, and its colors, palette
numbers from 0 to 255:

```
rinc ramp 1
sunset: 1 2 8 9 10
water: 1 12 7
```

A name can have spaces; a colon typed in one becomes a dash.
