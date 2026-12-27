# A routing tool an AI can steer

Written 2026-12-26 for the board work (see pcb.md, The board). The question: does a router exist that
an AI can drive from scripts, in batches (plan some, let it work, look, plan again), stronger than
Freerouting on dense spots, working on KiCad files? If not, what should we build?

**Short answer.** Since mid 2026 several open, scriptable KiCad routers have appeared, and two or
three are worth trying on this board before building anything (a day's work, milestone 0 below).
None of them is built around what the user asked for: an AI that steers with a compact plan, asks
the engine why something fails and what a change would free, and gets small reports back. So the
recommendation is a thin, fast **steering layer** (a board world model, queries, intents, reports)
over a strong engine, reusing an MIT engine's core where it fits rather than writing a router from
scratch.

## What exists (checked 2026-12-26)

### Open source

| Tool | What it is | Scriptable | Fit for us |
|---|---|---|---|
| **Trouting** 0.5.1 (MIT, Python + C A*) | Negotiated congestion (PathFinder), all nets each round, 12 parallel setups, GND stitching with a zone-fill model, runs KiCad DRC after; **suggests part moves** (0.5-2 mm, one part, each checked by routing) | CLI `trouting.py board.kicad_pcb` (in place), `--png` | Strongest reported results: all 119 PCBWorld boards clean; 34 of 37 real 4-layer boards. No diff pairs or length matching; fine-pitch escapes can leave a few pins. Try it first on our board. |
| **KiCadRoutingTools** (MIT, Python + Rust A*) | Octilinear grid A*, rip-up with N+1 retries, net ordering, diff pairs (pose A*), length matching (trombones), **QFN/BGA fan-out**, planes and stitching; **Claude Code skills** (`/plan-pcb-routing`, `/plan-pcb-placement`, failure diagnosis) | CLI per task (`route.py`, `route_diff.py`, `bga_fanout.py`, `check_drc.py`), `--dry-run` | The closest to AI in the loop today, and has the pieces we lack (fan-out, pairs). Reported weaker on dense boards (8 of 37 4-layer boards fully routed) than Trouting. |
| **GridLess** (MIT, Rust) | TopoR-style: constrained Delaunay triangulation per layer, A* over it, negotiation, rip-up; then rubber-band geometry with arcs, gap equalising; diff pairs, length matching with reserved room; terrain map steering off dense pads | CLI `gridless route/info/render/stitch`, `--json-out`, `--png`, `--kicad-check` (DRC, reroute loop) | The best **base** for our own work: small, fast, gridless, deterministic, Rust, already has the topological model a steering layer wants. Early stage; 0.4 mm QFN escapes unsolved (ours is 0.4 mm pitch). |
| **Freerouting** 2.x (GPL-3, Java 25) | Specctra DSN/SES router and optimiser; CLI and a beta REST API (self-hostable), MCP server | Yes (we use it) | Our runs: 1-4+ h, 2-4 GB heap, stalled at one line by the QFN. One maintainer at ~4 h/week. Keep as a baseline. |
| **OrthoRoute** 1.0 (MIT, CUDA) | PathFinder on a Manhattan lattice for huge regular backplanes | Headless via its own ORP/ORS files | Not for us: needs a GPU, Manhattan only, 2% clean on PCBWorld's real boards (by its own README). |
| **kicad-tools / kct** (MIT, Python + C++) | Agent-oriented toolkit: A* router, `route-auto`, trace optimiser, DRC fixing, LLM reasoning loop | CLI with JSON output | Its own README says KiCadRoutingTools beats it on sparse/medium boards. A source of ideas for the agent interface. |
| **KiCad AI Router** (GPL-3) | "Gate-verified" finisher: grid A* finisher, plane healer, pour stitcher; each step kept only if KiCad DRC passes | Plugin + backend (Docker) | Says congestion-bound leftovers stay unsolved: exactly our case. |
| **Open PCB & IC Engineer** 0.2 beta (GPL-3) | Router that also checks crosstalk, return paths and pair delays against a budget, reroutes failures | Linux only, source on sign-up | Interesting checks; not usable here (Windows, closed download). |
| **KiCad's own router (PNS)** | The push-and-shove router, the best interactive one in open source | **No.** Not in the SWIG API; the IPC API (KiCad 9/10, GUI only; headless via `kicad-cli api-server` comes in KiCad 11, about February 2027) has reads, item edits, `check_item_collisions`, `refill_zones`, `interactive_move`, but no routing call | Could only be had by building KiCad's C++ router outside KiCad (its source has a QA log-replay harness for it, qa/tools/pns): GPL, a big build, tied to internals. Not recommended. |
| **tscircuit capacity-autorouter** (MIT, TypeScript) | Capacity mesh (adaptive cells with capacity), global then detailed | Node library | Not KiCad-native; the capacity-mesh idea is worth borrowing. |

Research worth knowing:

- **PCBWorld** (LG AI Research, arXiv 2607.05915): a KiCad routing benchmark (synthetic generators and
  679 real open boards) scored by KiCad's DRC. Interactive LLM agents beat open-loop ones.
- **PCBRouteAgent** (arXiv 2611.08175): an LLM global planner (topology, order, corridors, layer
  changes) over KiCad's engine for the detail, with structured failure feedback; 95-100% clean on
  three splits, 40% on the hardest. The split is the one this plan uses.
- **"Two months of testing LLMs on PCB autorouting"** (KiCad forum, archive in pcbflow on GitHub):
  models read failures well from structured text (recall 0.82) and badly from an SVG of the same
  thing (0.03); multi-round probing found the best answer in 4 of 5 small cases where one-shot
  guesses found none; placement-side hints cut conflicts 89%; drawing copper directly failed; agents'
  own reports of success were wrong (only an outside checker counts). This is the strongest evidence
  for how an AI should steer: **it chooses and diagnoses, an engine searches, a checker judges.**

### Commercial and cloud

| Tool | What it does | From scripts | Cost | Notes |
|---|---|---|---|---|
| **DeepPCB** (InstaDeep) | Cloud RL placement and routing; open-source KiCad plugin (May 2026) | Yes, an API (same price as the web app) | $30/hour of routing, cheaper in bulk; free trial 30 min, 4 layers, 150 airwires | Batch job, not steerable mid-run. Our board likely exceeds the trial's 150 airwires. |
| **Quilter** | Cloud "physics-driven" full layout from constraints; takes KiCad | Upload/download, no steering API found | Per project by pins; free for teams under 10 people and $50K revenue (we likely qualify) | Generates many candidates; we pick. Worth one free try as a comparison. |
| **Flux.ai** | Browser EDA with an AI that places and routes | Its own editor only | Subscription | KiCad import makes a new Flux project; not a loop with our files. |
| **TopoR** (Eremex) | The original topological router; DSN in, SES out | Not really (GUI) | Licence; buying reported as hard | GridLess copies its method openly. |
| **Altium / Cadence Allegro X AI / Siemens Xpedition / Zuken** | Big-EDA autorouters; Allegro X AI does cloud placement, planes and critical nets for small-to-medium boards | Inside their tools | Thousands per seat per year | Their own file formats; not for us. |

Privacy: the board is CC0 open hardware, so uploading it to a cloud router gives nothing away;
the cloud tools' terms on keeping or training on uploads were not found on their pricing pages.

### Verdict

Tools exist that may route this board outright (Trouting most likely, GridLess or KiCadRoutingTools
next). None gives the AI a world model to question, cheap what-ifs, corridor and lane intents, or
push-and-shove from a script. So: try them first, then build the steering layer.

## Why steer this way (and not by drawing copper or one-shot autorouting)

Three ways an AI can drive a layout:

1. **The AI draws copper** (what route.py does for HDMI, and gridroute.py net by net). Precise for a
   few nets, but every coordinate costs tokens, and the evidence above says models fail at it beyond
   small cases.
2. **One-shot autorouter** (Freerouting, DeepPCB). No tokens, but when it stalls it says nothing
   useful, and the AI can only change the input and wait an hour.
3. **The AI sets the problem, the engine solves it** (recommended). The AI speaks at the level of
   *global routing*: which channel or side a net takes, which nets get priority, what to reserve,
   what to avoid, which part to move. The engine expands that into geometry with strong, bounded
   algorithms, checks it exactly, and answers in a few lines of numbers and names.

The third wins on every axis we care about. Tokens: a plan is a few lines; a report names regions
and nets, not coordinates; pictures only when asked, cropped. Strength: the AI does what it is good
at (seeing that a channel is short and that moving a cap frees it, which is how our real fix was
found) and the engine does exhaustive local search, which it does better. Speed and memory: the AI's
plan scopes each job to a corridor and a net set, so the engine searches a small window instead of
the whole board. Trust: nothing counts until KiCad's DRC and connectivity agree.

## The plan

### Goals

- Route this board's hard spots (the QFN's fan-out, the DAC lines, USBH_D+) cleanly, then whole
  boards, in minutes, not hours, from scripts, with KiCad files in and out.
- Give the AI a world model to ask (why, how much room, what if) with short answers.
- Let the AI plan in batches: give intents, let the engine run, read the report, adjust.
- Small and fast: every operation within the budgets below on a laptop; no multi-GB heaps.
- Exact: KiCad's own shapes and DRC are the source of truth.

### Non-goals

- A GUI. Pictures are rendered for the AI (and the user) to look at, nothing to click.
- Matching big-EDA features: RF, impedance solving (the fab's stackup gives widths), blind or buried
  vias, more than 4-6 layers for now.
- Signal integrity simulation. Length and pair rules only.
- A full autoplacer. Placement stays place.py's rules plus nudges the router proposes and checks.

### Architecture

```
place.py / route.py (pcbnew, KiCad's Python)
        |  .kicad_pcb in and out, KiCad DRC (kicad-cli) at each checkpoint
   steer (Python CLI, the AI's interface: intents in, reports out)
        |  JSON lines over a pipe; the board loaded once and kept warm
   core (Rust): world model, global router, detailed router, shove, escapes, pairs, what-ifs
```

**The world model** (kept in memory between commands, updated incrementally):

- Geometry: pads, tracks, vias, zones, keep-outs and the outline, per layer, as polygons in an
  R-tree (one per layer). Rules from the .kicad_pro and .kicad_dru: widths and clearances per net
  class, via sizes.
- A **channel graph** per layer: a constrained Delaunay triangulation of the obstacles (as GridLess
  does). Each triangle edge between two obstacles is a channel with a capacity: how many tracks of
  that class fit (gap minus clearance, over pitch). Vias are edges between layers, each spot's via
  capacity likewise. Planes (In1 GND, In2 +3V3) are layers only vias reach, plus costly short hops
  where a split is allowed (as gridroute.py's `--inner` did).
- **Names**, made automatically, so reports and plans use words: parts and their sides (`U1.N`,
  `U1.E`), pins (`U1.23`), channels named by their two neighbours (`C12|R5`), regions (`under:U7`,
  `ring:U1`), lanes the AI reserves.
- Usage: which nets use each channel, its overflow, its history cost (from negotiation).

**Queries** (answers in a few lines):

| Query | Answer |
|---|---|
| `summary` | layers, nets routed/unrouted, regions with their border capacity and overflow, worst 5 channels, DRC count |
| `drill REGION` / `drill CHANNEL` | the next level down (see Hierarchy): a region's channels, a channel's nets and widths |
| `why NET` | the cut that blocks it: the channels round its pad or along its best path that are full, with their capacity, the nets using them, and the cheapest of those to move |
| `capacity A..B [layer]` | tracks that fit across a line between two named places, used and free |
| `hot [region]` | the most congested channels, ranked |
| `whatif move P dx,dy` / `rotate P a` | channel capacities before and after, nets newly routable globally, collisions; no copper drawn |
| `escape U1.S` | pins on that side, slots available, the best pin-to-slot assignment's cost |
| `length NET...` | lengths and skew for pairs and groups |
| `show region [layers]` | a small PNG crop with the nets named (only when asked) |

**Intents** (the AI's plan for a batch; a few lines of text):

```
fix   HDMI_*                      # keep as drawn
order USB*, I2S_* first
route I2S_* via U1.W, C12|R5, U9.E  layer F,B  maxvias 1
reserve lane U1.E..J5 width 4 for GPIO*
avoid under:U7 layer B
escape U1.S pattern alternate     # in-out stubs, vias outside the ring
pair  USBH_D+ USBH_D-  skew 1.0
shove allow under:U1 depth 3      # may push others' tracks, at most 3 deep
run   scope ring:U1 + C12|R5 rounds 30
```

`run` executes the batch inside its scope (everything outside is fixed), then reports: what routed,
what didn't and why (the `why` answer for each failure), vias and length added, channels now over,
and what it ripped up. With `--check` it writes a scratch board and runs KiCad's DRC; `commit` saves
only a checked result.

### Algorithms (each chosen for small memory and bounded time)

- **Global routing**: negotiated congestion (PathFinder) on the channel graph, not on a grid: a few
  tens of thousands of edges for this board, so each net's search takes well under a millisecond.
  Multi-pad nets as Steiner trees grown on the graph (path-growing, Prim-Dijkstra style: join the
  nearest unjoined pad to the tree each step), which covers what route_many.py lacked. Rip-up by
  present and history cost, as now.
- **Detailed routing** inside each net's global corridor only: topological (which side of each
  obstacle), then rubber-band geometry, octilinear or with arcs, widths and clearances exact. In a
  topological router, shoving is mostly free: moving a track only changes the geometry the rubber
  bands are rebuilt from, and the topology stays legal while capacities hold. Where they don't, a
  **local push-and-shove** (walk around, then shove neighbours by springback, bounded depth, as
  KiCad's router does) works in a window of a few mm.
- **Fallback detailed router**: A* on a fine grid (0.05 mm) clipped to the corridor, with exact
  shape checks before accepting (gridroute.py's method, but bounded to a window and compiled).
- **Escape routing** for the QFN: pins to escape slots (between pads, past the ring, via spots) as a
  min-cost flow or assignment problem per side (the textbook method for BGA/QFN escapes), with
  templates: straight out, alternate in/out stubs, via outside the ring, under-pad on the top layer.
- **Differential pairs**: routed as one wide object in global and topological steps, split into two
  at geometry; skew fixed by meanders in room reserved during routing (GridLess's approach).
- **Placement loop**: `whatif move` recomputes only the triangles near the part and re-runs global
  routing on the nets crossing them; candidates (as Trouting: small moves and turns of one part) are
  ranked by overflow removed. The AI picks; place.py records the move as a rule, so it survives a
  re-place.
- **Search bounds everywhere**: A* with admissible heuristics, a node budget per job, and the scope;
  a job that hits its budget reports where it stopped (the frontier nearest the goal, as
  gridroute.py does) instead of running on.
- **Caching**: what-if results keyed by (part, move, board version); the channel graph patched, not
  rebuilt, after each commit.

### Hierarchy (where it pays, where it doesn't)

The design is coarse to fine at every level; each level is small enough to search fully, and the
AI only drills down where a level above reports trouble.

| Level | Coarse | Fine | Pays because |
|---|---|---|---|
| Routing | Regions (blocks, the space between them) with capacities across their borders; then the channel graph inside each region | Geometry in each net's corridor | The top graph has tens of nodes, so the AI can reason about it whole; each fine job is a small window. This is the classic global/detailed split, one level more. |
| Placement | Blocks as units: the RP2354A reference block (already moved as one, turned 180 degrees), HDMI, USB hub, DAC, power | Parts inside a block, by place.py's rules | Moving a block is one what-if, not 30; blocks' insides stay as proven. |
| World model for the AI | `summary` of the board: regions, their border capacities and overflow | `drill REGION` gives its channels; `drill CHANNEL` its nets and widths | The AI reads ten lines, not ten thousand; tokens spent only where something is wrong. |
| Reuse | Proven sub-layouts kept as units with their copper locked: the MCU core and its decoupling, the HDMI fan-out, the QFN's escape | Re-routed only if asked | A solved hard spot stays solved across re-places and re-routes (as the locked HDMI lines are now). |

Where it doesn't pay: a block's border can be drawn wrong, so a net forced across a full border
fails though a path round the block exists. Borders are therefore soft (costed, not walls), and when
a fine job fails the report says whether the coarse level's choice was the cause, so the AI can widen
the scope or move the border. On a board this small there are only two levels above geometry
(regions, channels); more would cost more than it saves. Locked sub-layouts also give up the chance
to improve them later; unlocking one is an explicit intent.

### Budgets for this board (137.5 x 40 mm, 4 layers, ~300 parts)

| Operation | Memory | Time (Rust core) | How |
|---|---|---|---|
| Load board, build R-trees and channel graph | < 50 MB | < 2 s (pcbnew load included) | ~2,000 pads and ~3,000 segments make tens of thousands of triangles |
| `summary`, `why`, `capacity`, `hot` | none extra | < 50 ms | graph lookups |
| `whatif move` | < 1 MB | < 200 ms | local re-triangulation, global re-route of affected nets |
| Global routing, all ~250 nets, 30 rounds | < 20 MB | < 5 s | ~7,500 graph searches |
| Detailed route of one net in its corridor | < 5 MB | < 20 ms | window ~5 x 20 mm |
| Scoped batch (ring:U1, ~40 nets) | < 50 MB | < 30 s | |
| Whole board, detailed | < 200 MB | < 5 min | |
| KiCad DRC (kicad-cli) at a checkpoint | KiCad's | ~10-30 s | only on `--check` and `commit` |

Against now: Freerouting at 1-4+ hours and 2-4 GB; a whole-board 0.1 mm grid in Python
(1375 x 400 x 4 = 2.2 million cells, each a Python object or more) was slow before it began. The
budgets are met by the graph (thousands of edges instead of millions of cells), scoping, incremental
updates and a compiled core. A Python prototype of the world model and queries is fine (graph sizes
are small); detailed routing and shove need Rust.

### Exact checks

- Inside the core: exact polygon clearance (pads and tracks as shapes, not grid cells) before a
  track is accepted.
- At checkpoints: write the board with pcbnew in KiCad's Python, refill zones, run `kicad-cli pcb
  drc` on the real board path (scratch copy), parse its JSON, and map each violation back to names.
  The core's checks are only a filter; KiCad's DRC decides. Known traps kept in the adapter: via
  `GetWidth()` with a layer, no re-reads after Remove in the same process, no keep-out zones near
  Freerouting.

### Implementation

- **Base**: start from GridLess's Rust core (MIT: triangulation, topological A*, rubber-band
  geometry, pairs, meanders, a KiCad parser) if milestone 0 shows its geometry is sound; add the
  channel capacities, names, queries, scopes, intents, shove and escapes, and send fixes upstream.
  If its code doesn't fit, our own core with the crates it uses (triangulation, R-tree, polygon
  booleans). Freerouting and KiCad's router are GPL and tied to their programs: used only as outside
  baselines, never linked.
- **Interface**: `steer.py` (Python, the CLI the AI calls) keeps a core process warm over a pipe,
  so a query costs milliseconds, not a reload.
- **Integration**: route.py keeps drawing HDMI (or hands it to the pair router once that matches by
  hand), then calls `steer` instead of Freerouting; `--finish` stays (plane vias, prune). place.py
  takes accepted moves as rules.

### Milestones

0. **Bake-off (1-2 days).** On the placed board with HDMI locked (and the hard spot alone, from a
   saved snapshot): Freerouting 2.6 (our best), Trouting 0.5.1, KiCadRoutingTools, GridLess; a free
   Quilter try if the user agrees. Measure unrouted, KiCad DRC errors, vias, length, time, memory.
   **Gate**: if one routes the board cleanly in under 10 minutes, adopt it in route.py now; the
   steering layer is still worth building, but on top of it, and the rest of this plan shrinks.
1. **World model and queries (about a week).** Read-only: `summary`, `why`, `capacity`, `hot`,
   `whatif move`, `show`. Test: on the snapshot from before the part move that fixed the DAC lines,
   `why I2S_DIN` names the short channel, and `whatif` ranks that move (or a better one) first.
2. **Global router with intents (1-2 weeks).** Multi-pad Steiner nets, scopes, corridors, lanes,
   avoid, order. Test: global routes for every net with no overflow; route_many.py's 8-net channel
   converges.
3. **Detailed routing and shove (2-4 weeks).** Topological plus rubber band in corridors, grid A*
   fallback, local shove; KiCad DRC at checkpoints. Test: the QFN's ring and the DAC lines routed
   clean in a scoped batch under 30 s; then the whole board clean, beating Freerouting's time by 50x.
4. **Escapes, pairs, length (about 2 weeks).** Test: the U1 fan-out by template; HDMI's pairs routed
   by the engine within the hand result's 1.4 mm pair and 5 mm lane matching; USBH_D+ and D- within
   a few mm of each other.
5. **Placement loop (1-2 weeks).** Ranked move suggestions checked by routing, recorded in place.py.
   Test: from a deliberately worse placement, the loop recovers to clean routing.

Benchmarks beyond our board: KiCad's demo boards, Raspberry Pi's RP2350 minimal design (our
placement's seed), the Fruit Jam's open files, and PCBWorld-Bench if its boards are published.
Each run kept as a row (board, tool, unrouted, DRC, vias, length, time, memory).

### Risks

| Risk | Answer |
|---|---|
| An existing tool already routes the board, and the work looks wasted | Milestone 0 first; the steering layer stays useful on top of any engine |
| 0.4 mm QFN escapes are hard for every open router | Escape templates plus assignment (milestone 4 pulled earlier if milestone 3 stalls there) |
| Topological to geometry conversion fails DRC in tight spots | Grid A* fallback in the window; KiCad DRC at every checkpoint |
| GridLess's code is early and may not take our changes | Fork, or reuse ideas with our own core |
| KiCad's SWIG API is being replaced by the IPC API | Keep pcbnew in one adapter; move to `kicad-cli api-server` (KiCad 11) when it lands |
| Scope creep into a full EDA | Non-goals above; each milestone has a test on this board |

Effort, all told: about 6-10 weeks of sessions for milestones 1-5, less if GridLess's core carries
the geometry.

## Decisions for the user

1. **Run the bake-off first** (recommended) before building anything?
2. **Base**: extend GridLess's Rust core (recommended, if milestone 0 shows it sound), our own Rust
   core, or stay in Python (simpler, slower; the budgets above need Rust for detailed routing)?
3. **Rust** in the toolchain for this (a new install, cargo builds)?
4. **Licence and home**: the tool CC0 like Rinc, or MIT like the tools it borrows from (MIT code
   reused must keep its notice); its own repository, or under rinc/tools?
5. **Cloud tries**: a free Quilter run and a DeepPCB trial as comparisons? (The board is CC0, so
   privacy isn't the concern; cost and lock-in are.)
6. **How far**: stop at milestone 3 (this board routed cleanly and fast) or go on to pairs and the
   placement loop?

## Recommended priorities

1. Milestone 0: the bake-off on this board, Trouting first.
2. Whatever wins goes into route.py in place of Freerouting, if it's clean.
3. Milestone 1: the world model and queries, since they help with any engine.
4. Then milestones 2-3 on the decided base.

## Decided (the user, 2026-12-26)

- Bake-off first: done (below). No cloud trials.
- Rust in the toolchain is fine. Our own code lives in C:\Users\Agent\projects\pcbtool, CC0; MIT code
  reused keeps its notice.
- Trouting replaces Freerouting in route.py (Freerouting kept behind a flag), with the +1V1 ring keep-out
  added and stripped round each run.
- The engine is Trouting, steered; not GridLess. Forking Trouting (MIT, Python and C) stays an option if
  it falls short.
- Memory: about 4 GB for routing runs (Trouting --jobs 4).

## Direction after the bake-off

Trouting is steerable enough to be the search engine: the nets it may touch (lock the rest), keep-outs
as guidance, net classes and clearances, and scoped runs (the hard spot's first clean route about
7 minutes, against an hour for the board). What it lacks is what makes the AI's steering smart and
cheap in tokens, and that's what pcbtool builds:

1. The world model and its questions: why a net can't escape, a channel's room, what moving a part
   would free. (Asking why found the DAC move; no router would have.)
2. The constraint system (below), compiled into what Trouting takes: locks, keep-outs, clearances,
   scopes.
3. Short reports after each batch: names and numbers, pictures only when asked for.
4. A small local router for one-net fixes that don't earn a Trouting run (as tmp/gridroute.py did).
5. Borrowed skills: pairs, length matching and QFN fan-out from KiCadRoutingTools (MIT).

A custom core router only if, after milestones 1-2, scoped Trouting runs are still too slow or poor
somewhere; decide then with numbers.

## Bake-off results (2026-12-26)

Milestone 0, run in C:\Users\Agent\projects\pcbtool\bakeoff (README there: how to rerun, versions, every
board, DRC report and picture). Judge: KiCad 10's DRC with the project's real rules and schematic parity;
caps 4 GB a process, 30 minutes a run (90 for the `90min` rows). Cases: **whole** = place.py's placement with
route.py's `--hdmi-only` (what Freerouting gets); **hard** = dac_final with the 14 nets round U1's left and
lower left ripped; **hard_old** = one_left2 (I2S_DIN left); **_ko** = with a keep-out over the +1V1 ring under
U1. Errors are beyond the 4 every case starts with (USB-C J1's own footprint).

| Case | Tool | Unrouted | New DRC errors | Vias | Length mm | Locked kept | Ring islands | Wall | Peak MB |
|---|---|---|---|---|---|---|---|---|---|
| whole | Freerouting 2.6 (route.py's way) | no result in 30 min (16 left after its routing passes, then the optimiser) | | | | | | 30 min | 1913 |
| whole | Trouting 0.5.2 | no result in 30 min | | | | | | 30 min | 1403 |
| whole | KiCadRoutingTools 0.25.0 | no result in 30 min | | | | | | 30 min | 929 |
| whole | GridLess 0.2.0 | no result in 30 min | | | | | | 30 min | 1434 |
| whole_ko | **Trouting, 90 min** | **0** | **0** | 401 | 3043 | yes | **1** | 71 min | 1420 |
| whole_ko | KiCadRoutingTools, 90 min | 3 (supply pours) | 9 starved thermals | 262 | 3259 | yes | 1 | 47 min | 3356 |
| hard | Freerouting | 4 | 0 | 275 | 3230 | yes | 1 | 18.5 min | 1876 |
| hard | Trouting | 0 | 0 | 303 | 3337 | yes | 2 | 27 min | 1420 |
| hard | KiCadRoutingTools | 1 | 0 | 269 | 3129 | yes | 2 | 9 min | 1438 |
| hard | GridLess | 9 | 56 (47 clearance, 2 shorts) | 383 | 3466 | yes | 2 | 18 min | 1427 |
| hard_ko | **Trouting** | **0** | **0** | 311 | 3311 | yes | **1** | 22 min (first clean route ~7) | 1421 |
| hard_ko | KiCadRoutingTools | 1 (GPIO29) | 0 | 265 | 3104 | yes | 1 | 7.5 min | 1434 |
| hard_old | Freerouting / Trouting / KiCadRoutingTools | 1 each (I2S_DIN, all else fixed) | 0 | ~257 | ~3650 | yes | 1 | 1 / 10 / 6 min | |
| hard_old | GridLess | crashed (triangulation assertion) | | | | | | | |

Findings: **no tool routes the whole board cleanly in under 10 minutes** here, so the gate isn't met. **Trouting
routes the whole board completely and DRC-clean** (HDMI and the block's copper untouched, ring whole, USBH_D+
33 mm against 140) in about an hour, the only one to; it needs the ring keep-out, because every engine cut
the +1V1 ring (none models a small pour of another net). KiCadRoutingTools is the fastest on the hard spot,
escapes all of U1's pins with its QFN fan-out, but leaves one line there and runs signals on the planes.
GridLess is not sound on this board yet (errors, shorts, a crash, slow triangulation).

**Recommendation**: replace Freerouting with Trouting in route.py now (after `hdmi()`: add the ring keep-out,
`trouting.py --plane-cost 1000 --plane-layers In1.Cu,In2.Cu --no-suggest`, strip the keep-out, refill, DRC;
details in the bake-off README); build the steering layer on Trouting as the engine (scoped runs make it fast:
the hard spot's first clean route took 7 minutes, the whole board 60), borrowing KiCadRoutingTools' fan-out and
pair routers. This replaces the plan's "extend GridLess" base (decision 2 above).

## Constraints and design intent

The headline, the user's goal: **get the whole job done well**, from pins to a clean, natural-looking board,
whether by third-party tools or our own (ours CC0). The user's thoughts, written while this plan was made:

- constraints for things like HDMI lines, USB lines, audio out lines;
- "if the constraint system is general and scoped and hierarchical, then maybe it will be powerful for general needs";
- "i've also heard someone who knows pcb say that they got a strange but good board out from ai once";
- "ideally the ai guidance can take advantage of what things should look like and how they should work to better
  guide pin choice and placement and layout and routing for a natural quality design."

**Split of work.** The AI states intent (what each block is for and what good looks like), the constraint
system turns it into checkable rules, engines search (pins, placement, routing), and checkers judge (KiCad's DRC,
the constraint checker, connectivity). A "strange but good" board is fine: the rules say what must hold, not
what it must look like, so an engine may find a layout no person would draw, and it counts if every check passes.

**Kinds of constraint** (each one line in a text file, readable by people, the AI and the engines):

| Kind | Examples on this board |
|---|---|
| Net class | widths, clearances, via sizes (what the .kicad_pro has now) |
| Pair | HDMI's four pairs: 100 ohm (width/gap from the fab's stackup), skew 0.15 mm in a pair, no vias, top layer; USB pairs 90 ohm, a few mm skew (full speed is lenient) |
| Match | HDMI's lanes within 5 mm of each other; I2S BCLK/WS/DIN loosely matched |
| Keep apart | audio out (DAC to jack) at least 1 mm from digital and 2 mm from fast lines (HSTX, USB, the switcher's node); no fast line crossing it on the adjacent layer; analog ground return not under the USB ports' current path |
| Return path | every fast line over an unbroken plane (In1 GND) along its whole length; a layer change gets a GND via within 1 mm |
| Region | a ring kept clear round U1 for its fan-out; the +1V1 ring under U1 one island; no copper in HDMI's corridor but its own |
| Placement intent | decoupling cap within 2 mm of its pin, its via toward the plane; ESD part beside its connector, the pair passing through it; crystal against the chip's XIN/XOUT; DAC near the jack (short analog run) |
| Limits | max vias per net, max length, layer allowed or preferred |

**Scopes, hierarchical.** board > region (`under:U1`, `corridor:HDMI`) > block (the RP2354A core, HDMI, USB hub,
DAC, power) > net group (`HDMI_*`, `I2S_*`, `AUDIO_*`) > net. A rule set at a scope applies to everything inside
it; a narrower scope overrides a wider one key by key (the HDMI group's clearance overrides the board's; one
net's override the group's), as CSS or KiCad's own rule priorities do. Blocks are reusable: a block's rules
travel with it, so the RP2354A block and its rules drop into the next board unchanged. Every rule names its
reason (one phrase), so a report can say which intent a failure breaks, and an override must say why.

```
block hdmi        { pair HSTX_*, TMDS_* impedance 100 skew 0.15  layer F  vias 0 ; match lanes 5 }
group audio_out   { nets HP_*, JACK_*  keep_apart fast 2.0  digital 1.0  no_cross_adjacent fast }
group usb         { pair *_D+/*_D- impedance 90 skew 3 ; esd_beside connector }
region under:U1   { keep +1V1 ring whole ; ring 2.5 own block only }
board             { return_path fast over In1 ; decap near pin 2.0 }
```

**How the AI uses design knowledge.** For each block kind the AI keeps a short note of what good looks like
(from datasheets' layout guides and reference designs such as Raspberry Pi's RP2350 minimal board, the Fruit
Jam, the DAC's evaluation board): where its parts sit relative to each other, which lines are critical, which
pins are free to swap. It uses that three ways, before any routing:

1. **Pin choice**: the RP2354A's GPIOs are mostly interchangeable (PIO can serve any pin; I2S on any three;
   HSTX only on GPIO 12-19), so the AI marks swappable groups and the engine assigns pins to cut crossings
   (as moving the DAC and swapping its lines did by hand here). Swaps go back to the schematic as changes.
2. **Placement**: blocks placed as units by their intent (DAC by the jack, ESD by its port), parts in a block
   by the block's note; placement intents become rules that the placement loop checks.
3. **Routing**: the rules above become the engine's costs and hard limits; the AI orders and scopes batches
   (critical pairs first, then the QFN's escape, then the rest) and reads the reports.

The checker reports by rule and reason ("audio_out keep_apart fast: HP_L 0.6 mm from USBH_D+ at x,y"), so the AI
can choose a fix (move, reroute, swap a pin) without drawing copper itself.

## Sources

- Trouting: https://github.com/TommyHolt/trouting ; forum thread with PCBWorld comparison:
  https://forum.kicad.info/t/trouting-a-new-autorouter-plugin-for-kicad-9-and-10-looking-for-testers/72457
- KiCadRoutingTools: https://github.com/drandyhaas/KiCadRoutingTools ;
  https://hackaday.io/project/204891-kicad-automated-routing-tools
- GridLess: https://github.com/bat654321/GridLess ;
  https://forum.kicad.info/t/gridless-a-gridless-topor-style-autorouter-for-kicad-10/72497
- Freerouting: https://github.com/freerouting/freerouting
- OrthoRoute: https://github.com/bbenchoff/OrthoRoute ; https://bbenchoff.github.io/pages/OrthoRoute.html
- kicad-tools: https://github.com/rjwalters/kicad-tools
- KiCad AI Router: https://forum.kicad.info/t/kicad-ai-router-a-gate-verified-routing-finisher-for-kicad-10-gpl-3-0/72529
- Open PCB & IC Engineer: https://forum.kicad.info/t/open-pcb-ic-engineer-0-2-beta-a-gpl-autorouter-for-kicad-boards-that-checks-noise-and-timing/72311
- KiCad IPC API: https://dev-docs.kicad.org/en/apis-and-binding/ipc-api/ ;
  https://dev-docs.kicad.org/en/apis-and-binding/ipc-api/for-addon-developers/ ;
  kicad-python Board: https://docs.kicad.org/kicad-python-main/board.html
- tscircuit capacity autorouter: https://github.com/tscircuit/tscircuit-autorouter/wiki
- PCBWorld: https://arxiv.org/abs/2607.05915 ; PCBRouteAgent: https://arxiv.org/abs/2611.08175
- LLMs on autorouting, two months of tests:
  https://forum.kicad.info/t/two-months-of-testing-llms-on-pcb-autorouting-what-worked-what-didnt-and-whats-left-to-try-open-archive/72250 ;
  https://github.com/chunhuachaolu-art/pcbflow
- DeepPCB: https://deeppcb.com/pricing/ ; https://deeppcb.ai/deeppcb-kicad-plugin-ai-pcb-routing/
- Quilter: https://www.quilter.ai/pricing ; https://quilter.ai/free-ai-pcb-design
- Flux: https://docs.flux.ai/Introduction/layout--kicad-to-flux-
- TopoR: https://en.wikipedia.org/wiki/TopoR
- Cadence Allegro X AI: https://www.businesswire.com/news/home/20230406005098/en
