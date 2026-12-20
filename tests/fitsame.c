/* fitsame < program.rio: compiles the program as Rinc compiles an app (in a 256 KB vm, the compiler in its memory)
   and prints how near its limits it came, as rinc -m says it. Built for the desktop and for wasm32 (a 32-bit
   machine, as the board is) with Rinc's settings for Rio, the two must print the same: tests/fitsame.py */
#include <stdio.h>
#include "rio.h"

static _Alignas(16) uint8_t mem[256 * 1024]; /* (aligned as Rinc's app memory is: the compiler's room starts at the same place in it) */
static rio_Vm vm;
static char src[200000], text[2048];

int main(void) {
  rio_Usage usage = {0};
  size_t len = fread(src, 1, sizeof src - 1, stdin);
  int res;
  if (rio_init(&vm, mem, sizeof mem, 0, 0)) { printf("no vm\n"); return 1; }
  rio_trackUsage(&vm, &usage);
  res = rio_compile(&vm, src, (uint32_t)len);
  rio_usageText(&usage, text, sizeof text);
  printf("%s%s\n", text, res ? rio_error(&vm) : "compiled");
  return 0;
}
