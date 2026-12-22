# Star Run: the whole game

All of `starrun.rio`, with every extra of step 9:

```rio
# Star Run: fly right through the rocks, shoot
# what comes at you, and reach the end.
import maps as m
import songs as s

# the level's cells and things (Maps says how
# much), and the sheet's pixels (Paint says)
room: Blob[9000]
pixels: Blob[..1200]
level := m.Map{room = room[], pixels = pixels}
_ = level.load("starrun.rmap")
# the song and its sounds (Songs says)
songRoom: Blob[2000]
tune := s.Song{buffer = songRoom[], voice = 2}
_ = tune.loop("starrun.rsong")
# its sounds, by the names Sound gave them
Sounds :: enum
  shot
  boom
  hit
end
# 160 by 120 pixels: 20 by 15 cells of 8
pc.screen(.half)

ROCKS :: 0 # the rocks' layer: the first
solid := level.flag(ROCKS, "solid")
enemyLayer := level.layerNamed("enemies")
# the sheet's sprites, {column, row}
ship := {0, 1}
shipFlame := {1, 1}
shotSprite := {2, 1}
droneSprite := {3, 1}
droneFlap := {4, 1}
diverSprite := {5, 1}
turretSprite := {6, 1}
bulletSprite := {7, 1}
# the camera's last place: the level's end
LAST :: 240 * 8 - 160

# the stars behind: each its place and how
# fast it seems to go by (far ones slower)
STARS :: 30
starAt: [STARS][2]Float
starSpeed: [STARS]Float
dice := Random{}
for i in 0..<STARS
  x := dice.float() * 160.0
  starAt[i] = {x, dice.float() * 120.0}
  starSpeed[i] = 0.1 + dice.float() * 0.4
end

# your shots: each where it is, and whether
# it's flying
Shot :: struct
  at: [2]Float
  live: Bool
end
SHOTS :: 8
shots: [SHOTS]Shot
# their shots: each flying its own way
Bullet :: struct
  at: [2]Float
  go: [2]Float
  live: Bool
end
BULLETS :: 24
bullets: [BULLETS]Bullet

# sparks: bits of explosions and your engine's
# trail, each fading white, yellow, orange, red
Spark :: struct
  at: [2]Float
  go: [2]Float
  life: Int
end
SPARKS :: 160
sparks: [SPARKS]Spark
nextSpark := 0
shake := 0 # frames the screen shakes, after a hit
spark :: proc(p: [2]Float, go: [2]Float, life: Int)
  sparks[nextSpark] = Spark{at = p, go = go, life = life}
  nextSpark = (nextSpark + 1) % SPARKS
end
# n sparks flying out every way from a sprite
explode :: proc(p: [2]Float, n: Int)
  for k in 0..<n
    a := dice.float() * 6.283
    speed := 0.3 + dice.float() * 2.0
    go := {cos(a) * speed, sin(a) * speed}
    life := 14 + dice.within(0..<24)
    spark(p + {4.0, 4.0}, go, life)
  end
end

# enemies: each from a thing in the map, made
# when the camera comes near it
Kind :: enum
  drone
  diver
  turret
end
Enemy :: struct
  kind: Kind
  at: [2]Float
  baseY: Float
  age: Int
  live: Bool
end
ENEMIES :: 24
enemies: [ENEMIES]Enemy
# which of the map's things are made already
THINGS :: 64
made: [THINGS]Bool
# a swarm: drones in a line, one at a time
swarmLeft := 0
swarmY := 0.0

# the crystals' glow: color 14 drawn as one
# color after another, through a color table
glowTable: Blob[256]
glow := [6]Int{14, 30, 7, 30, 14, 2}

State :: enum
  playing
  won
  over
end
state := State.playing
camera := 0.0       # the level's x at the left
you := {20.0, 56.0} # where you are on the screen
lives := 3
score := 0
safe := 0           # frames unhurt, after a hit
frame := 0

# a new game: everything as at the start
start :: proc()
  state = .playing
  camera = 0.0
  you = {20.0, 56.0}
  lives = 3
  score = 0
  safe = 60
  swarmLeft = 0
  for i in 0..<SHOTS do shots[i].live = false
  for i in 0..<BULLETS do bullets[i].live = false
  for i in 0..<ENEMIES do enemies[i].live = false
  for j in 0..<THINGS do made[j] = false
end
start()

# a rock at a point in the level's pixels?
rockAt :: proc(p: [2]Float) -> Bool
  cell := p.toInt() / 8
  return level.flagsAt(ROCKS, cell) & solid != 0
end
# your ship's corners: a little inside it
corners := [4][2]Float{{1.0, 2.0}, {6.0, 2.0},
  {1.0, 5.0}, {6.0, 5.0}}
hitsRock :: proc() -> Bool
  for c in corners
    p := you + c + {camera, 0.0}
    if rockAt(p) do return true
  end
  return false
end
# two 8 by 8 sprites touching (a little inside)
touching :: proc(a: [2]Float, b: [2]Float) -> Bool
  d := a - b
  return abs(d.x) < 6.0 and abs(d.y) < 6.0
end
hurt :: proc()
  explode(you, 40)
  shake = 12
  tune.sound(0, Sounds.hit)
  lives -= 1
  safe = 90
  if lives == 0 do state = .over
end
# a shot from your ship's nose, if one's free
fire :: proc()
  for i in 0..<SHOTS
    if not shots[i].live
      at := you + {6.0, 0.0}
      shots[i] = Shot{at = at, live = true}
      tune.sound(0, Sounds.shot)
      return
    end
  end
end

# a turret's shot: at you, a little over a
# pixel a frame
aim :: proc(from: [2]Float)
  d := you - from
  far := sqrt(d.x * d.x + d.y * d.y)
  if far < 1.0 do return
  for i in 0..<BULLETS
    if not bullets[i].live
      go := d * (1.2 / far)
      bullets[i] = Bullet{at = from, go = go, live = true}
      return
    end
  end
end
# a new enemy, in the first free place
add :: proc(kind: Kind, at: [2]Float)
  for i in 0..<ENEMIES
    if not enemies[i].live
      enemies[i] = Enemy{kind = kind, at = at,
        baseY = at.y, live = true}
      return
    end
  end
end
# the map's things the camera's come near: each
# made an enemy, by its name
spawn :: proc()
  count := min(level.things(enemyLayer), THINGS)
  for j in 0..<count
    if made[j] do continue
    t := level.thing(enemyLayer, j)
    x := t.at.x.toFloat() - camera
    if x > 168.0 do continue
    made[j] = true
    at := {x, t.at.y.toFloat()}
    name := t.name.asString()
    if name == "diver" do add(.diver, at)
    if name == "drone" do add(.drone, at)
    if name == "turret" do add(.turret, at)
    if name == "swarm"
      swarmLeft = 6
      swarmY = at.y
    end
  end
  # a swarm's next drone: every 12 frames
  if swarmLeft > 0 and frame % 12 == 0
    add(.drone, {160.0, swarmY})
    swarmLeft -= 1
  end
end

moveEnemy :: proc(e: &Enemy)
  e.age += 1
  # the level goes by under them too
  e.at.x -= 0.5
  switch e.kind
  case .drone
    e.at.x -= 0.6
    wave := sin(e.age.toFloat() * 0.08)
    e.at.y = e.baseY + wave * 10.0
  case .diver
    e.at.x -= 0.9
    e.at.y += clamp(you.y - e.at.y, -0.6, 0.6)
  case .turret
    if e.age % 70 == 35 do aim(e.at + {3.0, 0.0})
  end
  if e.at.x < -8.0 do e.live = false
end

update* :: proc()
  frame += 1
  shake = max(shake - 1, 0)
  for i in 0..<SPARKS
    if sparks[i].life > 0
      sparks[i].at += sparks[i].go
      sparks[i].go *= 0.96
      sparks[i].life -= 1
    end
  end
  if state != .playing
    if pc.btnp(.a) == 1 do start()
    return
  end
  # the level goes by: the camera moves on
  camera = min(camera + 0.5, LAST.toFloat())
  for i in 0..<STARS
    starAt[i].x -= starSpeed[i]
    if starAt[i].x < 0.0 do starAt[i].x += 160.0
  end
  # you: the arrows, kept on the screen
  you += pc.dpad().toFloat() * 1.5
  you.x = clamp(you.x, 0.0, 150.0)
  you.y = clamp(you.y, 8.0, 110.0)
  # your engine's trail
  back := {-dice.float(), dice.float() * 0.4 - 0.2}
  spark(you + {0.0, 4.0}, back, 8)
  if pc.btnp(.a) == 1 do fire()
  if safe > 0
    safe -= 1
  case hitsRock()
    hurt()
  end
  # shots fly right, till off the screen or
  # into rock
  for i in 0..<SHOTS
    if not shots[i].live do continue
    shots[i].at.x += 3.0
    p := shots[i].at + {camera + 4.0, 3.0}
    gone := shots[i].at.x > 160.0
    if gone or rockAt(p) do shots[i].live = false
  end
  for i in 0..<BULLETS
    b := &bullets[i]
    if not b.live do continue
    b.at += b.go - {0.5, 0.0}
    out := b.at.y < 0.0 or b.at.y > 120.0
    if b.at.x < -4.0 or out do b.live = false
    if safe == 0 and touching(you, b.at - {3.0, 3.0})
      b.live = false
      hurt()
    end
  end
  spawn()
  for i in 0..<ENEMIES
    e := &enemies[i]
    if not e.live do continue
    moveEnemy(&enemies[i])
    for k in 0..<SHOTS
      if shots[k].live and touching(shots[k].at, e.at)
        shots[k].live = false
        e.live = false
        explode(e.at, 28)
        tune.sound(0, Sounds.boom)
        score += 10
      end
    end
    if e.live and safe == 0 and touching(you, e.at)
      e.live = false
      hurt()
    end
  end
  if camera >= LAST.toFloat() do state = .won
end

draw* :: proc()
  pc.cls(0)
  # after a hit: the view jolts about a while
  jolt := {0, 0}
  if shake > 0
    jolt = {dice.within(0..<5) - 2, dice.within(0..<5) - 2}
  end
  for i in 0..<STARS
    c := 5
    if starSpeed[i] > 0.3 do c = 6
    pc.pset(starAt[i].toInt(), c)
  end
  # the rocks, the camera at the screen's left
  # the crystals glow: color 14, through a table
  # of one color, the glow's color this frame
  glowing := glow[frame / 6 % 6]
  for k in 0..<256 do glowTable[k] = glowing
  pc.shade(glowTable, 14)
  level.draw(ROCKS, {camera.toInt(), 0} - jolt)
  pc.shade()
  for i in 0..<ENEMIES
    e := enemies[i]
    if not e.live do continue
    sprite := diverSprite
    if e.kind == .turret do sprite = turretSprite
    if e.kind == .drone
      sprite = droneSprite
      if e.age / 8 % 2 == 1 do sprite = droneFlap
    end
    level.sprite(ROCKS, sprite, e.at.toInt() + jolt)
  end
  for i in 0..<SHOTS
    if shots[i].live
      p := shots[i].at.toInt() + jolt
      level.sprite(ROCKS, shotSprite, p)
    end
  end
  for i in 0..<BULLETS
    if bullets[i].live
      p := bullets[i].at.toInt() - {4, 4} + jolt
      level.sprite(ROCKS, bulletSprite, p)
    end
  end
  for i in 0..<SPARKS
    life := sparks[i].life
    if life > 0
      c := 8
      if life > 8 do c = 9
      if life > 18 do c = 10
      if life > 30 do c = 7
      pc.pset(sparks[i].at.toInt() + jolt, c)
    end
  end
  # after a hit: blinking, unhurt a while
  if state != .over and safe / 4 % 2 == 0
    sprite := ship
    if frame / 3 % 2 == 1 do sprite = shipFlame
    level.sprite(ROCKS, sprite, you.toInt() + jolt)
  end
  line: Blob[..30]
  _ = line.print("Score ", score, "  Lives ", lives)
  pc.rect({0, 0}, {160, 8}, 0)
  pc.print(line.asString(), {2, 0}, 7)
  if state == .won
    pc.rect({40, 50}, {80, 20}, 0)
    pc.print("You made it!", {44, 52}, 10)
    pc.print("Ⓐ again", {57, 61}, 6)
  case state == .over
    pc.rect({40, 50}, {80, 20}, 0)
    pc.print("Game over", {52, 52}, 8)
    pc.print("Ⓐ again", {57, 61}, 6)
  end
end
```

![Star Run: the ship among drones, a turret's shots, and sparks](game.png)


Back: [9. Extras](9-extras.md)

[Star Run](README.md)
