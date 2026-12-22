# Gem Hunt: 8. Sound and music in the game

Add `import songs as s` under `import maps as m`, and these after `_ = level.load("gems.rmap")`:

```rio
# the song and its sounds (Songs says)
songRoom: Blob[2000]
tune := s.Song{buffer = songRoom[], voice = 1}
_ = tune.loop("gems.rsong")
# its sounds, by the names Sound gave them
Sounds :: enum
  footstep
  gem
  door
  organ
end
```

If Songs asked for more than 2000, use its number. `tune.loop` plays the song over and over, on voices 1
and up, while the game runs. `Sounds` is an enum of the sounds' names, in order, so each is its sound's
number: `Sounds.gem` is 1. (Snippet writes this code for you: in Songs, with `gems.rsong` saved, Ctrl+Shift+P
and "Open a code snippet" opens it in Edit, to copy.) `tune.sound(0, Sounds.gem)` plays the gem sound of
`gems.rsound` once, on voice 0. Add them where things happen:

- in `step`, after `at = to`: `tune.sound(0, Sounds.footstep)`;
- in `step`, after `gems -= 1`: `tune.sound(0, Sounds.gem)`;
- in `update`, after `opened = true`: `tune.sound(0, Sounds.door)`.

Run it: footsteps, gems, the door and the tune.


Back: [7. A tune, in Songs](7-tune.md)

[Gem Hunt](README.md)

Next: [9. Smooth steps, a walk, and sparkles](9-extras.md)
