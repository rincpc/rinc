# Gem Hunt: Where next

- **More levels:** save more maps (`level2.rmap`, ...) with the same sheet, and when you win, `level.load` the
  next one into the same Blobs.
- **Something that wanders:** a creature that steps one cell at a time in a random direction (`dice`),
  blocked by walls as you are, and catches you if it lands on your cell.
- **A timer:** count frames in `update` (60 a second), and show the time it took.
- **Bigger pictures:** leave out `pc.screen(.half)` for the full 320 by 240, and draw 16 by 16 sprites
  (Paint's Z steps the sprite size), with `* 16` in place of `* 8`, and a map of 20 by 15 cells of 16.


Back: [The whole game](whole-game.md)

[Gem Hunt](README.md)
