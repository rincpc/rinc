/* the board's lines over serial (src/desktop/boardlines.h): taken only once whole. Setup once failed on a
   good file: "saved 1234 bytes" came in two reads, and the first, "saved", was taken as the line. */
#include <stdio.h>
#include <string.h>
#include "boardlines.h"

static int failed;
static void check(int ok, const char *what) { printf("%s%s\n", ok ? "ok   " : "FAIL ", what); failed += !ok; }

int main(void) {
  static const char *const end[] = {"saved", "couldn't", "gave up", 0};
  char line[200] = "";
  const char *part = "> saved", *whole = "> saved 1234 bytes\r\n";
  check(!rinc_lineIn(part, (int)strlen(part), end, line, sizeof line), "half a line come: not taken yet");
  check(rinc_lineIn(whole, (int)strlen(whole), end, line, sizeof line) && !strcmp(line, "saved 1234 bytes"), "the whole line: taken, its prompt off");
  { const char *two = "putting x\r\n> couldn't write\r\n";
    check(rinc_lineIn(two, (int)strlen(two), end, line, sizeof line) && !strcmp(line, "couldn't write"), "a line after others: found"); }
  { const char *none = "putting x\r\nsomething else\r\n";
    check(!rinc_lineIn(none, (int)strlen(none), end, line, sizeof line), "no line of those: none"); }
  if (failed) { printf("%d failed\n", failed); return 1; }
  printf("board lines: all whole\n");
  return 0;
}
