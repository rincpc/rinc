# Gem Hunt: 3. The maze, in Maps

Open Maps. Press Ctrl+N for a new map: one layer of 32 by 16 cells.

1. **Its sheet:** press Ctrl+T, and pick `gems.png` in Files: Backspace goes up a folder, so go up to
   `/`, then into `projects`, then `gems`, and press Enter on `gems.png`. The layer now draws with your
   sprites.
2. **Its size:** the screen holds 20 by 15 cells. Press Alt+Left 12 times (32 cells across to 20) and
   Alt+Up once (16 down to 15).
3. **The floor everywhere:** Tab shows the sheet; the arrows pick the floor sprite, and Enter makes it
   the brush. Press F: the empty map fills with floor.
4. **Walls:** `]` steps the brush to the next sprite: the wall. Space puts it at the cursor; hold Space
   as you move to draw a line of them. Wall the edges in all round, then make a maze inside: corridors
   one cell wide, a few dead ends, and a room or two. Leave the cell at the top left's corner, one in
   from each edge (`{1, 1}`), as floor: that's where you start.
5. **Gems:** `]` again for the gem. Put six to ten about the maze: some easy, some down dead ends.
6. **The door:** `]` for the shut door. Put one in the outer wall, far from the start.

![Maps: a maze of walls, floor, gems and the door, 20 by 15](maps.png)

A maze like it, part of Maps' screen: the walls round the edge, corridors a cell wide, the gems about.

Delete empties a cell, `[` steps the brush back, and Ctrl+Z undoes.

Save it: Ctrl+S, type `/projects/gems/gems.rmap`, Enter. Maps' top bar shows the room the map needs
(about 600 bytes for 20 by 15: two bytes a cell, and a little more).


Back: [2. The sprites, in Paint](2-sprites.md)

[Gem Hunt](README.md)

Next: [4. Walking the maze](4-walls.md)
