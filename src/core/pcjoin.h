/* pcjoin.h - a module's file with its include "x" lines (each a line of its own) replaced by those files'
   text, from the same folder: how src/core/pc.rio and its parts (src/core/pc/) become one source, for
   rinc -H (pc_host.h's pc_SOURCE) and tests/pc.c. Returns the length, or -1 (a file not read, or no room) */
#include <stdio.h>
#include <string.h>

static long rinc_readInto(const char *path, char *out, size_t cap) {
  FILE *f = fopen(path, "rb");
  size_t n;
  if (!f) return -1;
  n = fread(out, 1, cap, f);
  fclose(f);
  return n >= cap ? -1 : (long)n;
}

static long rinc_joinIncludes(const char *path, char *out, size_t cap) {
  static char top[16 << 10];
  char part[512];
  const char *base = path + strlen(path), *p, *e;
  long len = rinc_readInto(path, top, sizeof top), n = 0, k;
  if (len < 0) return -1;
  while (base > path && base[-1] != '/' && base[-1] != '\\') base--;
  for (p = top; p < top + len; p = e) {
    for (e = p; e < top + len && *e != '\n'; e++) {}
    if (e < top + len) e++;
    if (e - p > 11 && !memcmp(p, "include \"", 9)) { /* include "pc/screen.rio": its text, here */
      const char *q = memchr(p + 9, '"', (size_t)(e - p - 9));
      if (!q || (size_t)(base - path) + (size_t)(q - p - 9) >= sizeof part) return -1;
      memcpy(part, path, (size_t)(base - path));
      memcpy(part + (base - path), p + 9, (size_t)(q - p - 9));
      part[(base - path) + (q - p - 9)] = 0;
      if ((k = rinc_readInto(part, out + n, cap - (size_t)n)) < 0) return -1;
      n += k;
    } else {
      if ((size_t)(n + (e - p)) >= cap) return -1;
      memcpy(out + n, p, (size_t)(e - p));
      n += (long)(e - p);
    }
  }
  return n;
}
