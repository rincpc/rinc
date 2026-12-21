/* Made by rio_hostHeader (rio -H) from the Rio module that declares these host procs: don't edit.
   A struct parameter comes as 2 words: rio_getStruct(vm, a + i, &s, sizeof s) copies it into s.
   Register the module's source with its procs (_SOURCE, below: rio_addSource), and each proc with
   its _SIG (_HOST_PROCS lists them all). */
#include <stdint.h>
#include "rio.h"

typedef struct {
  int32_t step;
  int32_t done;
  int32_t of;
} desktop_Setup;
typedef char desktop_Setup_size[sizeof(desktop_Setup) == 12 ? 1 : -1]; /* (Rio's size) */
#define desktop_Setup_LAYOUT "{step:Enum{idle,looking,boot,firmware,restarting,files,done,failed},done:Int,of:Int}"

#define desktop_setup_SIG "Enum{look,all,firmware,files,cancel,cards}sB>" desktop_Setup_LAYOUT

#define desktop_HOST_PROCS(X) \
  X(setup, desktop_setup_SIG)

#define desktop_HASH 0x8ae5d6bfu /* (rio_hashText of the source) */
#define desktop_SOURCE \
  "# desktop.rio: what only the desktop Rinc has, the desktop module (import desktop). A board's and the\n" \
  "# web's Rinc haven't it, so an app that imports it compiles only on the desktop (and its folder has a\n" \
  "# desktop.txt, so it's listed only there). Built into rinc (src/desktop/desktop_host.h, which rinc -H\n" \
  "# makes from this), as pc is. One host proc, for now: every Rinc's room for host procs is pc's, but one.\n" \
  "\n" \
  "# setting up a Fruit Jam from here, as rinc -setup-board does (docs/guide/fruit-jam.md): what to do\n" \
  "SetupAsk* :: enum\n" \
  "  look      # nothing: how it's going\n" \
  "  all       # start: the firmware onto the board, then the card's files (the system apps, library, docs)\n" \
  "  firmware  # start: the firmware alone\n" \
  "  files     # start: the card's files alone (over USB to a board running Rinc, or into card's folder)\n" \
  "  cancel    # stop, where it can (not partway through writing the firmware)\n" \
  "  cards     # the drives here a card could be in (removable ones), a line each into said: nothing started\n" \
  "end\n" \
  "\n" \
  "# where setting it up is\n" \
  "SetupStep* :: enum\n" \
  "  idle        # not started (or cancelled)\n" \
  "  looking     # finding the board: Rinc on USB, or its bootloader's drive\n" \
  "  boot        # none found: the first time, hold BOOT, tap RESET, let go of BOOT (waiting for its drive)\n" \
  "  firmware    # writing the firmware onto the board's drive\n" \
  "  restarting  # the board restarting into Rinc, then Rinc answering on USB\n" \
  "  files       # the card's files going on (done of of)\n" \
  "  done        # set up: Rinc's at home on the board's screen (or the card's ready)\n" \
  "  failed      # said says why\n" \
  "end\n" \
  "\n" \
  "Setup* :: struct\n" \
  "  step: SetupStep\n" \
  "  done: Int  # the card's files put so far\n" \
  "  of: Int    # of how many\n" \
  "end\n" \
  "\n" \
  "# ask it (card: a card in a reader here, its folder, for files; \"\": the board over USB); said gets what\n" \
  "# it said last, a line (cards: the drives, a line each). Setting up goes on in the background, so the\n" \
  "# app keeps drawing: ask .look each frame\n" \
  "setup* :: host proc(ask: SetupAsk, card: String, said: Blob[..]) -> Setup\n"
