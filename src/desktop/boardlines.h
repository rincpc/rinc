/* what the board says over serial, line by line: the console's lines each end in \r\n (rinc.c's
   rinc_replSay), and a line is only taken once its end has come. (A read can stop mid-line: "saved"
   of "saved 1234 bytes", taken whole, made a good file look like a failed one.) */
#ifndef RINC_BOARDLINES_H
#define RINC_BOARDLINES_H
#include <stdio.h>
#include <string.h>

/* the first whole line in got[0..n) (the console's prompt, "> ", taken off its start) that starts with one
   of ends: into *line, 1; else 0 */
static int rinc_lineIn(const char *got, int n, const char *const *ends, char *line, size_t cap) {
  int at = 0, i, e;
  for (i = 0; i < n; i++) {
    if (got[i] != '\n' && got[i] != '\r') continue;
    { const char *s = got + at; int len = i - at;
      while (len > 0 && (*s == '>' || *s == ' ')) { s++; len--; }
      for (e = 0; ends[e]; e++)
        if (len >= (int)strlen(ends[e]) && !strncmp(s, ends[e], strlen(ends[e]))) {
          snprintf(line, cap, "%.*s", len, s);
          return 1;
        } }
    at = i + 1;
  }
  return 0;
}
#endif
