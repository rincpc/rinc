# Gem Hunt: 2. The sprites, in Paint

Open Paint. If it shows a picture already, press Ctrl+N for a new one (if it asks, Enter). Its sprites are 8 by 8:
the big square at the left is the sprite you're drawing, and the sheet at the right is all of them.

You'll draw seven sprites, in a row along the sheet's top, in this order:

| sprite | what |
|---|---|
| 0 | the floor |
| 1 | a wall |
| 2 | a gem |
| 3 | the door, shut |
| 4 | the door, open |
| 5 | you |
| 6 | you again, mid-step (for the walking animation, at the end) |

![Paint: the tools down the left, the gem in the big sprite](paint.png)

Paint with a sheet like the one you'll draw: the tools down the left (the pencil picked), and the big
sprite (here, the gem: a diamond on the floor, outlined dark, with a white shine).

How to draw in Paint:

- The arrows move the cursor in the big sprite; Space draws a pixel with the pencil.
- The colors are under the sheet. Alt+C goes to them: the arrows pick one, and Enter comes back to the
  sprite. `[` and `]` step to the color before or after from anywhere. X picks up the color under the
  cursor. A click works too.
- The tools are down the left, each with a key: P pencil, E eraser, F fill (an area of one color), L
  line, R rectangle (R again: filled), O oval (O again: filled). With a shape, Space at one corner, then
  Space at the other.
- `-` and `=` go to the sprite before or after. Ctrl+Z undoes.
- Color 0 (shown checkered) is see-through: where a sprite is 0, what's under it shows. Leave the space
  around you 0, so the floor shows behind you.

Some ideas, so the sprites aren't flat squares. Pixel art reads best with a dark outline or edge, a
lighter side where the light comes from (say the top left), and a darker side away from it:

- **Floor:** fill it with a dark green, then dot it with a lighter green, a few pixels here and there,
  uneven, like grass. A single pixel of another color makes a flower. Keep it quiet: it's everywhere.
- **Wall:** gray stone bricks. Fill it gray; draw the mortar lines in a darker gray (a line across the
  middle and along the bottom, and short upright lines, staggered between the rows, as bricks are laid);
  then a lighter gray along each brick's top edge, its lit side.
- **Gem:** on the floor (draw the floor first, then copy it: Ctrl+C in the sprite, `=` to the next,
  Ctrl+V, Space to stamp it, Esc), a diamond shape, 4 to 6 pixels wide, in a bright color with a darker
  outline. A lighter pixel or two at its top left, and a white one, make it shine.
- **Door, shut:** wooden planks: brown, with darker lines between the planks and a yellow pixel for its
  handle. Give it a darker frame round the edge.
- **Door, open:** the same frame, with black (or a very dark color) inside: a doorway.
- **You:** anything with a face reads well: a round head, two dark pixels for eyes, a body in a bright
  color, and two feet. Leave the background 0.
- **You, mid-step:** copy sprite 5 to sprite 6 (as above) and move the feet: one forward, one back.

### Flags: what each sprite means

The game needs to know which sprites are walls, which are gems and which is the door. Paint keeps eight
flags for each sprite; you'll name three.

1. Go to sprite 1 (the wall). Press Alt+A: the flags under the sprite, 1 to 8. Flag 1 is picked.
2. Press Enter, type `solid`, and press Enter. Then Space: the wall's flag 1 is set (its box filled).
3. Press Right for flag 2, Enter, type `gem`, Enter. Right again for flag 3, Enter, `door`, Enter.
4. Now set them on the sprites: go to sprite 2 (the gem: Enter back to the sprite, then `=`) and press 2
   (the number keys set or clear a flag on the sprite you're on). Go to sprite 3 (the shut door) and
   press 3.

![Paint's flags: 1 to 8, the second set on the gem, the first flag's name under them](flags.png)

The flags under the big sprite: a box for each, filled where it's set on the sprite shown (here the gem,
flag 2), and the picked flag's name under them.

So: the wall has `solid`, the gem has `gem`, and the shut door has `door`. The open door has none.

### Save it

Press Ctrl+S. Files asks where: type `/projects/gems/gems.png` and press Enter. At the top right, Paint
now shows the sheet's size and the room a game needs to read it: `56x8 Blob[..467]` (its pixels, a byte
for each sprite to find its flags, and 4 bytes for each of the 3 with flags). Remember the Blob's
number; the code needs it.


Back: [1. A project, and something that walks](1-walking.md)

[Gem Hunt](README.md)

Next: [3. The maze, in Maps](3-maze.md)
