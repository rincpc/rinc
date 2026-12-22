# Star Run: 8. Winning, losing, and again

Reach the level's end and you've made it; lose your last life and it's over. Either way, Ⓐ plays again: a button, drawn so by `pc.print`
(V on the keyboard, A on a controller), which Edit types with Ctrl+Shift+A.

Before `camera := 0.0`, the game's state:

```rio
State :: enum
  playing
  won
  over
end
state := State.playing
```

The line `safe := 60 ...` becomes (`start` sets it now):

```rio
safe := 0           # frames unhurt, after a hit
```

After `frame := 0`, a proc to start a game, and a first start:

```rio

# a new game: everything as at the start
start :: proc()
  state = .playing
  camera = 0.0
  you = {20.0, 56.0}
  lives = 3
  score = 0
  safe = 60
  for i in 0..<SHOTS do shots[i].live = false
  for i in 0..<ENEMIES do enemies[i].live = false
  for j in 0..<THINGS do made[j] = false
end
start()
```

In `hurt`, after `safe = 90`:

```rio
  if lives == 0 do state = .over
```

In `update`, after the sparks' loop (sparks keep flying after the game's over), the end's wait:

```rio
  if state != .playing
    if pc.btnp(.a) == 1 do start()
    return
  end
```

At the end of `update`, after the enemies' loop:

```rio
  if camera >= LAST.toFloat() do state = .won
```

In `draw`, the ship's `if safe / 4 % 2 == 0` becomes:

```rio
  if state != .over and safe / 4 % 2 == 0
```

At the end of `draw`, after printing the score:

```rio
  if state == .won
    pc.rect({40, 50}, {80, 20}, 0)
    pc.print("You made it!", {44, 52}, 10)
    pc.print("Ⓐ again", {57, 61}, 6)
  case state == .over
    pc.rect({40, 50}, {80, 20}, 0)
    pc.print("Game over", {52, 52}, 8)
    pc.print("Ⓐ again", {57, 61}, 6)
  end
```

Run it, and play it through: the level's 12 screens take about a minute.

What's new:

- **`State`**, an enum: playing, won or over. `update` does nothing else while it isn't playing but
  wait for Ⓐ; `return` leaves the proc early.
- **`start`** puts everything back as at the start: what `update` changes, `start` sets. It's called
  once, at the start, and again for each new game. The shots and enemies are all made not live, and
  `made` forgotten, so the map's things come again.
- **`if` ... `case` ... `end`** in `draw`: the first that's true is done. (`case` is Rio's "else if".)


Back: [7. Sound and music](7-sound.md)

[Star Run](README.md)

Next: [9. Extras](9-extras.md)
