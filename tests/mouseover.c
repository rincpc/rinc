/* the desktop's mouse past Rinc's screen (the margins of a window or full screen it doesn't fill): Rinc's
   pointer hidden there, so the system's shows and goes on (rinc_mouseOver: never held at the edge), back
   over the screen it's Rinc's again, and a drag past the edge keeps it, at the edge */
#include <stdio.h>
#include "rinc.h"

static int failed;
static void check(int ok, const char *what) { printf("%s%s\n", ok ? "ok   " : "FAIL ", what); failed += !ok; }

int main(void) {
  check(rinc_mouseOver(100, 50) && rinc_pointerOnScreen && rinc_pointerAtX == 100, "over the screen: Rinc's pointer");
  check(!rinc_mouseOver(-3, 50) && !rinc_pointerOnScreen, "past its left: the system's, Rinc's hidden");
  check(!rinc_mouseOver(100, 245) && !rinc_pointerOnScreen, "past its bottom too");
  check(rinc_mouseOver(319, 239) && rinc_pointerOnScreen && rinc_pointerAtX == 319, "back, at its last pixel: Rinc's");
  rinc_mouseButtons(1);
  check(rinc_mouseOver(400, 100) && rinc_pointerOnScreen && rinc_pointerAtX == 319, "a drag past the edge: kept, at the edge");
  rinc_mouseButtons(0);
  check(!rinc_mouseOver(400, 100) && !rinc_pointerOnScreen, "let go there: the system's");
  if (!failed) printf("the mouse goes past the screen\n");
  return failed != 0;
}
