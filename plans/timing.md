# Timing: one clock for sound and input

For the user's review (2026-12-12); nothing decided. Asked for by the rhythm game: when did a press come,
against where the song is? And other sub-frame timing later.

## Now

- `pc.appTime()`: seconds since the app started, a Float (32 bits: about a millisecond's precision after
  three hours, worse later).
- `pc.songAt()`: the song's use, its time round, and thousandths of its pattern: exact to a thousandth of
  the pattern playing (a quarter of a tick for a typical pattern, up to about 30 ms for a long slow one).
- Input: `pc.btn`, `pc.btnp`, `pc.key` once a frame: a press is known to within a frame, 16.7 ms.
- A song's tick is 1/120 s (8.3 ms); the sound is made 48,000 samples a second (rinc_RATE).

## Revised (the user, 2026-12-12): one call, a ring of presses

The sound's clock always runs (the mixer makes silence when nothing plays) and comes from the same crystal
as the timer behind `pc.appTime()`, so the two can't drift: `pc.appTime()` is the clock, in seconds (a Float,
about a quarter of a millisecond's precision after an hour in an app). So no audioTime, and no songTime:
the songs library notes the app time a song starts (and its pauses), and a placement's time in ticks is
1/120 s each. What's new is only when a press came, which a frame can't tell:

- A ring of the latest presses, 16 of them: each its app time (4 bytes), its button (1, keys in button mode
  among them) and player (1): 96 bytes, for any button and every player.
- `pc.pressTime(b: Button, player?: Int) -> Float`: the app time of that button's latest press in the ring
  (a scan of 16: nothing), or -1. One host proc.
- Stamped where presses arrive: the board's USB reports (every 1 to 8 ms), the desktop's and the web's
  events (their own times, on the same clock).

A rhythm game: `hit := pc.pressTime(.a) - (songStart + noteTicks / 120.0)`, in seconds, whatever the frame
rate. A latency setting (one for every game) is a constant to subtract.

## The first idea (kept for reference): audio samples as the clock

One count, the samples the sound has made since Rinc started (48,000 a second), as an `Int`: 32 bits last
about 12 hours (then it wraps; differences still work across a wrap, as with any wrapping counter). Precise
to a fiftieth of a millisecond, and the same clock the music plays by, so a song's time and a press's
compare directly, with no drift between a frame clock and the sound's.

- `pc.audioTime() -> Int`: the samples made so far (the mixer's count, read as it is now; on the board the
  second core makes the sound, so this is a read of one word it keeps).
- `pc.songTime() -> Int`: the playing song's position in samples from its start (0: none playing), counted
  by the player as it goes, so exact (it can't drift from what's heard). Replaces the planned songTicks.
- `pc.pressTime(b: Button, player?: Int) -> Int` and `pc.keyTime() -> Int`: the audio time when that button
  was last pressed, and when the key key() last gave was pressed. The board's USB reports come every 1 to 8
  ms and are stamped as they arrive; the desktop's and the web's events carry their own times, put on the
  same clock.

A rhythm game then judges a hit as `pc.pressTime(.a) - (songStart + noteTime)`, in samples (1 ms = 48),
whatever the frame rate. And the songs library's `placeTime` would give samples too (or ticks, with a
helper for samples).

## What it costs

- RAM: a word for the count (there already), a word for the song's position, a word a button a player for
  press times (12 buttons, 4 players: 192 bytes), one for the last key: about 200 bytes of the board's 680
  spare. Fewer if only the d-pad and A B X Y are stamped (8 a player: 128 bytes).
- Four host procs (FFI slots, 16 bytes each in each of two VMs: 128 bytes), unless they're merged: one
  `pc.times() -> Times` struct (audio, song) and press times as an optional result of btnp.
- Code: small on each platform.

## Questions

- Samples, or microseconds? 32 bits of microseconds wrap after 71 minutes, of samples after about 12
  hours, and samples match the sound: I'd say samples.
- Which presses are stamped: every button, or the d-pad and A B X Y only (and keys)?
- Latency: the screen shows a frame late and the sound has its own buffer; a game may want a setting
  for calibration (as rhythm games have). The clock makes that a constant to subtract; Rinc could keep one
  setting for all games, measured once.
- Merge into fewer procs (a struct), as above, before pc is frozen?
- For the tutorial, until then: once a frame, `pc.songAt` and `pc.btnp`, windows of 100 ms (a hit) and
  40 ms (perfect): fine for a first game.
