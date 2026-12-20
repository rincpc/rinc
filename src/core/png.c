/* png.c - pictures as PNG files: written indexed, with the palette as their colors (color 0 see-through,
   in tRNS), so other programs show them as Rinc does, and they read back exactly; read from any 8-bit
   PNG (indexed at 1, 2, 4 or 8 bits too), each color the palette's nearest. Small enough for the Fruit
   Jam: 1.2 KB, the inflater's Huffman trees, a read buffer and a color map, which writing (its 512-byte
   buffer) shares, since a picture is read or written at a time.
   Reading inflates into the caller's own memory (out), as the end of the room it takes (PNG's rows as they
   come, each with its filter byte: (w + 1) * h bytes for one of the palette's), reverses PNG's filters
   there, a row at a time, and moves the pixels to its start, each onto bytes already read; writing compresses as it goes, matching runs (the pixel before) and
   rows (the pixel above), which is most of what pixel art repeats, in IDAT chunks of 1 KB.
   A sprite sheet's flags go in a chunk of Rinc's own (ancillary, private, safe to copy), before the pixels,
   a record for each sprite with any, by the sprite's top left pixel: rnFg, 5 bytes each, x and y (2 bytes
   each, high first, as PNG's are) and its flags (8 bits); or, when any flag past the eighth is set, rnF4,
   8 bytes each, its flags 32 bits. Read without inflating, so they need no room. */
#include <string.h>
#include "rinc.h"

/* a Huffman tree, as counts of codes of each length and the symbols in code order (literals and lengths:
   288 of them; distances 30, and the code lengths' code 19) */
typedef struct { uint16_t counts[16], symbols[288]; } rinc_Tree;
typedef struct { uint16_t counts[16], symbols[32]; } rinc_SmallTree;
static union {
  uint8_t out[512]; /* writing: an IDAT chunk's data, filling */
  struct { rinc_Tree lit; rinc_SmallTree dist; uint8_t in[256], map[256]; } r; /* reading */
} rinc_png;
#define rinc_pngOut rinc_png.out
#define rinc_pngIn rinc_png.r.in

/* ------------------------------------------------------------------ writing */

static uint32_t rinc_pngOutLen, rinc_pngBits, rinc_pngBitCount, rinc_pngAdlerA, rinc_pngAdlerB;
static int rinc_pngBad;

static uint32_t rinc_crc(uint32_t crc, const uint8_t *p, uint32_t n) {
  int k;
  crc = ~crc;
  while (n--) {
    crc ^= *p++;
    for (k = 0; k < 8; k++) crc = crc >> 1 ^ (0xEDB88320u & (0u - (crc & 1)));
  }
  return ~crc;
}
static void rinc_put32be(uint8_t *p, uint32_t v) { p[0] = (uint8_t)(v >> 24); p[1] = (uint8_t)(v >> 16); p[2] = (uint8_t)(v >> 8); p[3] = (uint8_t)v; }
/* a chunk: its length, type, data and CRC */
static void rinc_pngChunk(const char *type, const uint8_t *data, uint32_t n) {
  uint8_t head[8], tail[4];
  rinc_put32be(head, n);
  memcpy(head + 4, type, 4);
  rinc_put32be(tail, rinc_crc(rinc_crc(0, head + 4, 4), data, n));
  if (rinc_fs->write((const char *)head, 8) != 8 || (n && rinc_fs->write((const char *)data, (int)n) != (int)n) || rinc_fs->write((const char *)tail, 4) != 4)
    rinc_pngBad = 1;
}
static void rinc_pngByte(uint8_t b) {
  rinc_pngOut[rinc_pngOutLen++] = b;
  if (rinc_pngOutLen == sizeof rinc_pngOut) { rinc_pngChunk("IDAT", rinc_pngOut, rinc_pngOutLen); rinc_pngOutLen = 0; }
}
/* n bits of v, low first (deflate's order) */
static void rinc_pngPut(uint32_t v, int n) {
  rinc_pngBits |= v << rinc_pngBitCount;
  rinc_pngBitCount += (uint32_t)n;
  while (rinc_pngBitCount >= 8) { rinc_pngByte((uint8_t)rinc_pngBits); rinc_pngBits >>= 8; rinc_pngBitCount -= 8; }
}
/* a Huffman code of n bits, written high first */
static void rinc_pngCode(uint32_t code, int n) {
  uint32_t r = 0;
  int i;
  for (i = 0; i < n; i++) r |= (code >> i & 1) << (n - 1 - i);
  rinc_pngPut(r, n);
}
/* a literal or length symbol, in deflate's fixed codes */
static void rinc_pngSymbol(int s) {
  if (s < 144) rinc_pngCode((uint32_t)(0x30 + s), 8);
  else if (s < 256) rinc_pngCode((uint32_t)(0x190 + s - 144), 9);
  else if (s < 280) rinc_pngCode((uint32_t)(s - 256), 7);
  else rinc_pngCode((uint32_t)(0xC0 + s - 280), 8);
}
static const uint16_t rinc_lenBase[29] = {3, 4, 5, 6, 7, 8, 9, 10, 11, 13, 15, 17, 19, 23, 27, 31, 35, 43, 51, 59, 67, 83, 99, 115, 131, 163, 195, 227, 258};
static const uint8_t rinc_lenExtra[29] = {0, 0, 0, 0, 0, 0, 0, 0, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3, 3, 3, 4, 4, 4, 4, 5, 5, 5, 5, 0};
static const uint16_t rinc_distBase[30] = {1, 2, 3, 4, 5, 7, 9, 13, 17, 25, 33, 49, 65, 97, 129, 193, 257, 385, 513, 769, 1025, 1537, 2049, 3073,
                                           4097, 6145, 8193, 12289, 16385, 24577};
static const uint8_t rinc_distExtra[30] = {0, 0, 0, 0, 1, 1, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7, 7, 8, 8, 9, 9, 10, 10, 11, 11, 12, 12, 13, 13};
static void rinc_pngMatch(int len, int dist) {
  int i = 28, j = 29;
  while (rinc_lenBase[i] > len) i--;
  rinc_pngSymbol(257 + i);
  rinc_pngPut((uint32_t)(len - rinc_lenBase[i]), rinc_lenExtra[i]);
  while (rinc_distBase[j] > dist) j--;
  rinc_pngCode((uint32_t)j, 5);
  rinc_pngPut((uint32_t)(dist - rinc_distBase[j]), rinc_distExtra[j]);
}

/* the data PNG compresses: each row, a filter byte (0: none) before it */
static const uint8_t *rinc_pngPixels;
static uint32_t rinc_pngW;
static uint32_t rinc_pngRow; /* (bytes from a row to the next) */
int rinc_pngStride;
int rinc_pngTrue;
static uint32_t rinc_pngBpp = 1, rinc_pngH;
/* byte k of the rows as the picture has them: each row's filter byte (0), then its pixels: palette indexes,
   or (rinc_pngTrue: true colour) each pixel's red, green and blue, colour 0 its row's in pc.colorList's */
static int rinc_pngData(uint32_t k) {
  uint32_t len = rinc_pngW * rinc_pngBpp + 1, y = k / len, col = k % len, c;
  if (!col) return 0;
  if (rinc_pngBpp == 1) return rinc_pngPixels[y * rinc_pngRow + col - 1];
  c = rinc_pngPixels[y * rinc_pngRow + (col - 1) / 3];
  if (c) c = rinc_rgb((int)c);
  else { /* (RGB565, its bits again below: 31 is 255) */
    uint32_t p = rinc_listAt(&rinc_colorList, (int)((col - 1) / 3 * rinc_W / rinc_pngW), (int)(y * rinc_H / rinc_pngH)), r = p >> 11, g = p >> 5 & 63, b = p & 31;
    c = (r << 3 | r >> 2) << 16 | (g << 2 | g >> 4) << 8 | (b << 3 | b >> 2);
  }
  return (int)(c >> (16 - 8 * ((col - 1) % 3)) & 255);
}

/* the flags chunk (see the top): only records in the picture, with any flags */
static void rinc_pngFlagChunk(const int32_t *flags, int count, int w, int h) {
  uint8_t head[8], rec[8];
  uint32_t crc, n = 0, size = 5;
  int i;
  for (i = 0; i < count; i++)
    if (flags[i * 3] >= 0 && flags[i * 3] < w && flags[i * 3 + 1] >= 0 && flags[i * 3 + 1] < h && flags[i * 3 + 2]) {
      n++;
      if ((uint32_t)flags[i * 3 + 2] > 255) size = 8; /* (a flag past the eighth: rnF4, its flags whole) */
    }
  if (!n) return;
  rinc_put32be(head, n * size);
  memcpy(head + 4, size == 8 ? "rnF4" : "rnFg", 4);
  crc = rinc_crc(0, head + 4, 4);
  if (rinc_fs->write((const char *)head, 8) != 8) rinc_pngBad = 1;
  for (i = 0; i < count; i++) {
    int32_t x = flags[i * 3], y = flags[i * 3 + 1];
    uint32_t f = (uint32_t)flags[i * 3 + 2];
    if (x < 0 || x >= w || y < 0 || y >= h || !f) continue;
    rec[0] = (uint8_t)(x >> 8); rec[1] = (uint8_t)x; rec[2] = (uint8_t)(y >> 8); rec[3] = (uint8_t)y;
    if (size == 8) rinc_put32be(rec + 4, f);
    else rec[4] = (uint8_t)f;
    crc = rinc_crc(crc, rec, size);
    if (rinc_fs->write((const char *)rec, (int)size) != (int)size) rinc_pngBad = 1;
  }
  rinc_put32be(head, crc);
  if (rinc_fs->write((const char *)head, 4) != 4) rinc_pngBad = 1;
}

/* a sheet's pixel data (sheet: rinc_pngWrite), streamed as one IDAT chunk of known length, its CRC as it goes */
static uint32_t rinc_pngCrcRun;
static void rinc_pngStreamOut(void) {
  if (!rinc_pngOutLen) return;
  rinc_pngCrcRun = rinc_crc(rinc_pngCrcRun, rinc_pngOut, rinc_pngOutLen);
  if (rinc_fs->write((const char *)rinc_pngOut, (int)rinc_pngOutLen) != (int)rinc_pngOutLen) rinc_pngBad = 1;
  rinc_pngOutLen = 0;
}
static void rinc_pngStreamByte(uint8_t b) {
  rinc_pngOut[rinc_pngOutLen++] = b;
  if (rinc_pngOutLen == sizeof rinc_pngOut) rinc_pngStreamOut();
}
/* a sheet's rows: each in a stored (uncompressed) block of its own, its filter byte 0 then its pixels packed
   at depth, each pixel index[its color]; so row y is at a sum in the IDAT chunk (plans/sheets.md) */
static void rinc_pngSheetData(const uint8_t *pixels, int w, int h, int depth, const uint8_t *index) {
  uint32_t rowBytes = ((uint32_t)w * (uint32_t)depth + 7) / 8, len = 2 + (uint32_t)h * (5 + 1 + rowBytes) + 4, a = 1, b = 0;
  uint8_t head[8], tail[4];
  int x, y;
  rinc_put32be(head, len);
  memcpy(head + 4, "IDAT", 4);
  if (rinc_fs->write((const char *)head, 8) != 8) rinc_pngBad = 1;
  rinc_pngCrcRun = rinc_crc(0, head + 4, 4);
  rinc_pngOutLen = 0;
  rinc_pngStreamByte(0x78); rinc_pngStreamByte(0x01); /* (zlib: deflate, a 32 KB window) */
  for (y = 0; y < h; y++) {
    uint32_t n = rowBytes + 1, acc = 0, bits = 0;
    rinc_pngStreamByte(y == h - 1); /* (stored; the last block: the last row) */
    rinc_pngStreamByte((uint8_t)n); rinc_pngStreamByte((uint8_t)(n >> 8));
    rinc_pngStreamByte((uint8_t)~n); rinc_pngStreamByte((uint8_t)(~n >> 8));
#define rinc_SHEET_OUT(v) do { uint8_t o_ = (uint8_t)(v); rinc_pngStreamByte(o_); a = (a + o_) % 65521; b = (b + a) % 65521; } while (0)
    rinc_SHEET_OUT(0); /* (filter: none) */
    for (x = 0; x < w; x++) {
      acc = acc << depth | index[pixels[(uint32_t)y * (uint32_t)w + (uint32_t)x]];
      bits += (uint32_t)depth;
      if (bits == 8) { rinc_SHEET_OUT(acc); acc = bits = 0; }
    }
    if (bits) rinc_SHEET_OUT(acc << (8 - bits));
#undef rinc_SHEET_OUT
  }
  {
    uint32_t d = b << 16 | a;
    rinc_pngStreamByte((uint8_t)(d >> 24)); rinc_pngStreamByte((uint8_t)(d >> 16)); rinc_pngStreamByte((uint8_t)(d >> 8)); rinc_pngStreamByte((uint8_t)d);
  }
  rinc_pngStreamOut();
  rinc_put32be(tail, rinc_pngCrcRun);
  if (rinc_fs->write((const char *)tail, 4) != 4) rinc_pngBad = 1;
}
int rinc_pngWrite(const char *path, const uint8_t *pixels, int w, int h, const char *notes, int n0, int solid, const int32_t *flags, int flagCount, int sheet) {
  static const uint8_t signature[8] = {137, 'P', 'N', 'G', 13, 10, 26, 10};
  uint8_t head[13], plte[768], trns[1] = {0}, index[256], used[256];
  uint32_t n, k, d, i, colors = 256;
  int depth = 8;
  if (!rinc_fs || w < 1 || h < 1 || w > 4096 || h > 4096 || n0 < 0 || n0 > rinc_PNG_NOTES || rinc_fs->open(path, 1)) return -1;
  for (i = 0; i < 256; i++) index[i] = (uint8_t)i;
  memset(used, 1, sizeof used); /* (a picture: every color, Rinc's palette as its own) */
  if (sheet) { /* (a sheet: the colors it uses, 0 first, in order, as its own palette, as few bits as hold them) */
    memset(used, 0, sizeof used);
    used[0] = 1;
    for (k = 0; k < (uint32_t)w * (uint32_t)h; k++) used[pixels[k]] = 1;
    for (i = 0, colors = 0; i < 256; i++) if (used[i]) index[i] = (uint8_t)colors++;
    depth = colors <= 2 ? 1 : colors <= 4 ? 2 : colors <= 16 ? 4 : 8;
    if (depth == 8) { for (i = 0; i < 256; i++) index[i] = (uint8_t)i, used[i] = 1; colors = 256; } /* (8 bits: Rinc's palette, as ever) */
  }
  rinc_pngBad = rinc_fs->write((const char *)signature, 8) != 8;
  rinc_put32be(head, (uint32_t)w);
  rinc_put32be(head + 4, (uint32_t)h);
  rinc_pngBpp = rinc_pngTrue && !sheet ? 3 : 1; rinc_pngH = (uint32_t)h;
  head[8] = (uint8_t)depth; head[9] = rinc_pngBpp == 3 ? 2 : 3; head[10] = head[11] = head[12] = 0; /* (indexed, at depth bits a pixel, or RGB; not interlaced) */
  rinc_pngChunk("IHDR", head, 13);
  if (rinc_pngBpp == 3) colors = 0, solid = 1; /* (true colour: no palette, nothing see-through) */
  for (i = 0; i < 256; i++) {
    uint32_t c = rinc_rgb((int)i), at = index[i];
    if (!used[i]) continue; /* (a color it doesn't use: not in its palette) */
    plte[at * 3] = (uint8_t)(c >> 16); plte[at * 3 + 1] = (uint8_t)(c >> 8); plte[at * 3 + 2] = (uint8_t)c;
  }
  if (colors) rinc_pngChunk("PLTE", plte, colors * 3);
  if (!solid) rinc_pngChunk("tRNS", trns, 1); /* (color 0: see-through, but for a solid picture: the screen) */
  if (n0 > 0) { /* the app's notes: text, named Rinc (in plte's room, done with) */
    memcpy(plte, "Rinc", 5);
    memcpy(plte + 5, notes, (size_t)n0);
    rinc_pngChunk("tEXt", plte, 5 + (uint32_t)n0);
  }
  if (flags && flagCount > 0) rinc_pngFlagChunk(flags, flagCount, w, h);
  if (sheet) {
    rinc_pngSheetData(pixels, w, h, depth, index);
    rinc_pngChunk("IEND", 0, 0);
    if (rinc_fs->close()) rinc_pngBad = 1;
    return rinc_pngBad ? -1 : 0;
  }
  rinc_pngPixels = pixels; rinc_pngW = (uint32_t)w; rinc_pngRow = rinc_pngStride > w ? (uint32_t)rinc_pngStride : (uint32_t)w;
  rinc_pngStride = 0;
  rinc_pngOutLen = rinc_pngBits = rinc_pngBitCount = 0; rinc_pngAdlerA = 1; rinc_pngAdlerB = 0;
  rinc_pngByte(0x78); rinc_pngByte(0x01); /* (zlib: deflate, a 32 KB window) */
  rinc_pngPut(1, 1); rinc_pngPut(1, 2); /* (the last block, with fixed codes) */
  n = (uint32_t)h * ((uint32_t)w * rinc_pngBpp + 1);
  for (k = 0; k < n;) {
    int best = 0, bestDist = 0, c = rinc_pngData(k), di;
    for (di = 0; di < 2; di++) { /* (the byte before, a run; or the row above) */
      int len = 0;
      d = di ? (uint32_t)w * rinc_pngBpp + 1 : rinc_pngBpp;
      if (k < d || d > 32768) continue;
      while (k + (uint32_t)len < n && len < 258 && rinc_pngData(k + (uint32_t)len) == rinc_pngData(k + (uint32_t)len - d)) len++;
      if (len > best) { best = len; bestDist = (int)d; }
    }
    if (best >= 3) {
      rinc_pngMatch(best, bestDist);
      for (i = 0; i < (uint32_t)best; i++) {
        rinc_pngAdlerA = (rinc_pngAdlerA + (uint32_t)rinc_pngData(k + i)) % 65521; rinc_pngAdlerB = (rinc_pngAdlerB + rinc_pngAdlerA) % 65521;
      }
      k += (uint32_t)best;
    } else {
      rinc_pngSymbol(c);
      rinc_pngAdlerA = (rinc_pngAdlerA + (uint32_t)c) % 65521; rinc_pngAdlerB = (rinc_pngAdlerB + rinc_pngAdlerA) % 65521;
      k++;
    }
  }
  rinc_pngSymbol(256); /* (the block's end) */
  if (rinc_pngBitCount) rinc_pngPut(0, 8 - (int)rinc_pngBitCount);
  d = rinc_pngAdlerB << 16 | rinc_pngAdlerA;
  rinc_pngByte((uint8_t)(d >> 24)); rinc_pngByte((uint8_t)(d >> 16)); rinc_pngByte((uint8_t)(d >> 8)); rinc_pngByte((uint8_t)d);
  if (rinc_pngOutLen) rinc_pngChunk("IDAT", rinc_pngOut, rinc_pngOutLen);
  rinc_pngChunk("IEND", 0, 0);
  if (rinc_fs->close()) rinc_pngBad = 1;
  return rinc_pngBad ? -1 : 0;
}

/* ------------------------------------------------------------------ reading */

static int rinc_pngInLen, rinc_pngInAt;
static int (*rinc_pngReader)(char *buf, int n); /* where bytes come from: storage (rinc_fs), else this */
static int rinc_raw;                           /* inflating raw deflate data (a zip's), rinc_pngLeft bytes of it */
static uint32_t rinc_pngLeft; /* bytes left of the IDAT chunk being read */
static int rinc_pngByteIn(void) {
  if (rinc_pngInAt == rinc_pngInLen) {
    rinc_pngInLen = rinc_pngReader ? rinc_pngReader((char *)rinc_pngIn, (int)sizeof rinc_pngIn) : rinc_fs->read((char *)rinc_pngIn, (int)sizeof rinc_pngIn);
    rinc_pngInAt = 0;
    if (rinc_pngInLen <= 0) { rinc_pngInLen = 0; return -1; }
  }
  return rinc_pngIn[rinc_pngInAt++];
}
static uint32_t rinc_png32(void) {
  uint32_t v = 0;
  int i, b;
  for (i = 0; i < 4; i++) { if ((b = rinc_pngByteIn()) < 0) rinc_pngBad = 1; v = v << 8 | (uint32_t)(b & 255); }
  return v;
}
/* the next byte of the compressed data, across IDAT chunks (-1 at their end) */
static int rinc_pngData8(void) {
  if (rinc_raw) {
    if (!rinc_pngLeft) return -1;
    rinc_pngLeft--;
    return rinc_pngByteIn();
  }
  while (!rinc_pngLeft) {
    uint32_t len, type;
    rinc_png32(); /* (the CRC of the chunk before) */
    len = rinc_png32(); type = rinc_png32();
    if (rinc_pngBad || type != 0x49444154u) return -1; /* IDAT */
    rinc_pngLeft = len;
  }
  rinc_pngLeft--;
  return rinc_pngByteIn();
}
static uint32_t rinc_inBits, rinc_inCount;
static int rinc_bit(void) {
  int b;
  if (!rinc_inCount) {
    if ((b = rinc_pngData8()) < 0) { rinc_pngBad = 1; b = 0; }
    rinc_inBits = (uint32_t)b; rinc_inCount = 8;
  }
  rinc_inCount--;
  b = (int)(rinc_inBits & 1); rinc_inBits >>= 1;
  return b;
}
static uint32_t rinc_bits(int n) { uint32_t v = 0; int i; for (i = 0; i < n; i++) v |= (uint32_t)rinc_bit() << i; return v; }

/* a tree from its codes' lengths (counts, then symbols: a small tree has the same layout, shorter) */
static void rinc_tree(rinc_Tree *t, const uint8_t *lengths, int n) {
  uint16_t at[16];
  int i, sum = 0;
  memset(t->counts, 0, sizeof t->counts);
  for (i = 0; i < n; i++) t->counts[lengths[i]]++;
  t->counts[0] = 0;
  for (i = 0; i < 16; i++) { at[i] = (uint16_t)sum; sum += t->counts[i]; }
  for (i = 0; i < n; i++) if (lengths[i]) t->symbols[at[lengths[i]]++] = (uint16_t)i;
}
static int rinc_symbol(const rinc_Tree *t) {
  int code = 0, first = 0, index = 0, len;
  for (len = 1; len < 16; len++) {
    int count = t->counts[len];
    code |= rinc_bit();
    if (code - count < first) return t->symbols[index + (code - first)];
    index += count; first += count; first <<= 1; code <<= 1;
  }
  rinc_pngBad = 1;
  return 0;
}
/* the zlib stream, inflated into out from at (back-references reach only what's written from start) */
static int rinc_inflate(uint8_t *out, uint32_t start, uint32_t cap, uint32_t *end) {
  static const uint8_t order[19] = {16, 17, 18, 0, 8, 7, 9, 6, 10, 5, 11, 4, 12, 3, 13, 2, 14, 1, 15};
  uint32_t at = start;
  int last = 0;
  rinc_inCount = 0;
  if (!rinc_raw) rinc_bits(16); /* (the zlib header: deflate, its window) */
  while (!last && !rinc_pngBad) {
    uint32_t type;
    last = (int)rinc_bits(1);
    type = rinc_bits(2);
    if (type == 0) { /* stored */
      uint32_t len, i;
      rinc_inCount = 0;
      len = rinc_bits(16); rinc_bits(16);
      for (i = 0; i < len; i++) { int b = rinc_pngData8(); if (b < 0 || at >= cap) return -1; out[at++] = (uint8_t)b; }
      continue;
    }
    if (type == 1) { /* fixed codes */
      uint8_t lengths[288];
      int i;
      for (i = 0; i < 288; i++) lengths[i] = (uint8_t)(i < 144 ? 8 : i < 256 ? 9 : i < 280 ? 7 : 8);
      rinc_tree(&rinc_png.r.lit, lengths, 288);
      for (i = 0; i < 30; i++) lengths[i] = 5;
      rinc_tree((rinc_Tree *)&rinc_png.r.dist, lengths, 30);
    } else if (type == 2) { /* its own codes: their lengths first, in codes of their own */
      uint8_t lengths[320];
      int nlit = (int)rinc_bits(5) + 257, ndist = (int)rinc_bits(5) + 1, ncode = (int)rinc_bits(4) + 4, i;
      memset(lengths, 0, 19);
      for (i = 0; i < ncode; i++) lengths[order[i]] = (uint8_t)rinc_bits(3);
      rinc_tree((rinc_Tree *)&rinc_png.r.dist, lengths, 19);
      for (i = 0; i < nlit + ndist && !rinc_pngBad;) {
        int s = rinc_symbol((const rinc_Tree *)&rinc_png.r.dist), repeat = 0, value = 0;
        if (s < 16) { lengths[i++] = (uint8_t)s; continue; }
        if (s == 16) { if (!i) return -1; value = lengths[i - 1]; repeat = 3 + (int)rinc_bits(2); }
        else if (s == 17) repeat = 3 + (int)rinc_bits(3);
        else repeat = 11 + (int)rinc_bits(7);
        if (i + repeat > nlit + ndist) return -1;
        while (repeat--) lengths[i++] = (uint8_t)value;
      }
      rinc_tree(&rinc_png.r.lit, lengths, nlit);
      rinc_tree((rinc_Tree *)&rinc_png.r.dist, lengths + nlit, ndist);
    } else return -1;
    for (;;) {
      int s = rinc_symbol(&rinc_png.r.lit);
      if (rinc_pngBad) return -1;
      if (s < 256) { if (at >= cap) return -1; out[at++] = (uint8_t)s; }
      else if (s == 256) break;
      else {
        uint32_t len, dist, i;
        s -= 257;
        if (s >= 29) return -1;
        len = rinc_lenBase[s] + rinc_bits(rinc_lenExtra[s]);
        s = rinc_symbol((const rinc_Tree *)&rinc_png.r.dist);
        if (s >= 30) return -1;
        dist = rinc_distBase[s] + rinc_bits(rinc_distExtra[s]);
        if (dist > at - start || len > cap - at) return -1;
        for (i = 0; i < len; i++, at++) out[at] = out[at - dist];
      }
    }
  }
  *end = at;
  return rinc_pngBad ? -1 : 0;
}

/* the palette's nearest color to an RGB one (exactly i, for the palette's own color i, if i is given) */
static uint8_t rinc_nearest(uint32_t c, int i) {
  int k, best = 0;
  uint32_t bestD = 0xFFFFFFFFu;
  if (i >= 0 && rinc_rgb(i) == c) return (uint8_t)i;
  for (k = 0; k < 256; k++) {
    uint32_t p = rinc_rgb(k);
    int dr = (int)(p >> 16) - (int)(c >> 16), dg = (int)(p >> 8 & 255) - (int)(c >> 8 & 255), db = (int)(p & 255) - (int)(c & 255);
    uint32_t d = (uint32_t)(dr * dr * 3 + dg * dg * 4 + db * db * 2);
    if (k && d < bestD) { bestD = d; best = k; } /* (0 is see-through: a color's never 0) */
  }
  return (uint8_t)best;
}
static int rinc_paeth(int a, int b, int c) {
  int p = a + b - c, pa = p > a ? p - a : a - p, pb = p > b ? p - b : b - p, pc = p > c ? p - c : c - p;
  return pa <= pb && pa <= pc ? a : pb <= pc ? b : c;
}

/* raw deflate data, as a zip holds a file: size bytes of it from read, inflated into out (cap bytes):
   how many bytes, or -1 */
int rinc_inflateRaw(int (*read)(char *buf, int n), uint32_t size, uint8_t *out, uint32_t cap) {
  uint32_t end = 0;
  int bad;
  rinc_pngReader = read; rinc_raw = 1;
  rinc_pngBad = 0; rinc_pngInLen = rinc_pngInAt = 0; rinc_pngLeft = size;
  bad = rinc_inflate(out, 0, cap, &end) || rinc_pngBad;
  rinc_pngReader = 0; rinc_raw = 0;
  return bad ? -1 : (int)end;
}

/* a PNG to read: from storage, else the bundle (an exported game's, read in place): 0, or -1 if neither
   has it; and closed again */
static const char *rinc_pngBundled; static uint32_t rinc_pngBundledLeft;
static int rinc_pngFromBundle(char *buf, int n) {
  if ((uint32_t)n > rinc_pngBundledLeft) n = (int)rinc_pngBundledLeft;
  memcpy(buf, rinc_pngBundled, (size_t)n);
  rinc_pngBundled += n; rinc_pngBundledLeft -= (uint32_t)n;
  return n;
}
static int rinc_pngOpen(const char *path) {
  const rinc_File *f = strncmp(path, "/rinc/", 6) ? 0 : rinc_bundleFile(path + 6); /* (the bundle's first, as rinc_readFile's) */
  if (!f) return rinc_fs && !rinc_fs->open(path, 0) ? 0 : -1;
  rinc_pngBundled = f->data; rinc_pngBundledLeft = f->len;
  rinc_pngReader = rinc_pngFromBundle;
  return 0;
}
static void rinc_pngClose(void) {
  if (rinc_pngReader == rinc_pngFromBundle) rinc_pngReader = 0;
  else rinc_fs->close();
}
/* the app's notes (the tEXt chunk named Rinc), before the pixels: into out, how many bytes; or -1 */
int rinc_pngNotes(const char *path, char *out, uint32_t cap) {
  uint32_t len, type, i;
  int n = -1;
  uint8_t sig[8];
  if (rinc_pngOpen(path)) return -1;
  rinc_pngBad = 0; rinc_pngInLen = rinc_pngInAt = 0;
  for (i = 0; i < 8; i++) sig[i] = (uint8_t)rinc_pngByteIn();
  while (!memcmp(sig, "\211PNG\r\n\032\n", 8)) {
    len = rinc_png32(); type = rinc_png32();
    if (rinc_pngBad || type == 0x49444154u || type == 0x49454E44u || len > (1u << 24)) break; /* (IDAT, IEND: no notes before the pixels) */
    if (type == 0x74455874u && len >= 5) { /* tEXt: its name, a 0, then its text */
      char name[5];
      for (i = 0; i < 5; i++) name[i] = (char)rinc_pngByteIn();
      if (!memcmp(name, "Rinc", 5)) {
        for (n = 0, i = 5; i < len; i++) { int b = rinc_pngByteIn(); if ((uint32_t)n < cap) out[n++] = (char)b; }
        break;
      }
      for (i = 5; i < len + 4; i++) rinc_pngByteIn();
      continue;
    }
    for (i = 0; i < len + 4; i++) rinc_pngByteIn(); /* (another: skipped, its CRC too) */
  }
  rinc_pngClose();
  return rinc_pngBad ? -1 : n;
}

/* by sprite (w, h given): an index, a byte a sprite (2, with more than 255 values), 0 for none or k for the
   k-th of the values, then the values, the flags sprites have, each once, 4 bytes, little-endian (a sheet of
   walls and floors keeps a few): a game's lookup two reads. Counted first (bytes 0: how many, and the room,
   in *sprites; the values told apart in the room it'll be laid out in, rinc_flagScratch), then laid out */
static uint32_t rinc_flagSprites, rinc_flagWide, rinc_flagDistinct, rinc_flagScratchMost;
static uint8_t *rinc_flagScratch;
/* flags f's number (from 1) among the *d values at vals, 4 bytes each: added if it isn't there and there's
   room for another (most); 0 if there isn't */
static uint32_t rinc_flagValue(uint8_t *vals, uint32_t *d, uint32_t most, int32_t f) {
  uint32_t k;
  for (k = 0; k < *d; k++)
    if ((int32_t)((uint32_t)vals[k * 4] | (uint32_t)vals[k * 4 + 1] << 8 | (uint32_t)vals[k * 4 + 2] << 16 | (uint32_t)vals[k * 4 + 3] << 24) == f) return k + 1;
  if (*d >= most) return 0;
  vals[*d * 4] = (uint8_t)f; vals[*d * 4 + 1] = (uint8_t)(f >> 8); vals[*d * 4 + 2] = (uint8_t)(f >> 16); vals[*d * 4 + 3] = (uint8_t)(f >> 24);
  return ++*d;
}
int rinc_pngFlags(const char *path, int32_t *out, uint32_t cap, int w, int h, uint8_t *bytes, uint32_t *sprites) {
  uint32_t len, type, i, picW = 0, picH = 0, distinct = 0;
  int n = 0, over = 0;
  uint8_t sig[8];
  if (sprites) *sprites = 0;
  if (bytes && w > 0 && h > 0) { /* (its count first: the values, the index's width, the room) */
    uint32_t need = 0;
    int c;
    rinc_flagScratch = bytes; rinc_flagScratchMost = cap / 4;
    c = rinc_pngFlags(path, 0, 0x7fffffff, w, h, 0, &need);
    rinc_flagScratch = 0;
    if (c < 0) return -1;
    if (sprites) *sprites = need;
    if (need > cap) return -1;
    rinc_flagWide = rinc_flagDistinct > 255 ? 2 : c > 0 ? 1 : 0;
    if (!c) return 0;
    memset(bytes, 0, rinc_flagSprites * rinc_flagWide);
  }
  if (rinc_pngOpen(path)) return -1;
  rinc_pngBad = 0; rinc_pngInLen = rinc_pngInAt = 0;
  for (i = 0; i < 8; i++) sig[i] = (uint8_t)rinc_pngByteIn();
  if (memcmp(sig, "\211PNG\r\n\032\n", 8)) { rinc_pngClose(); return -1; }
  for (;;) {
    len = rinc_png32(); type = rinc_png32();
    if (rinc_pngBad || type == 0x49444154u || type == 0x49454E44u || len > (1u << 24)) break; /* (IDAT, IEND: none before the pixels) */
    if (type == 0x49484452u && len == 13) { /* IHDR: its size */
      picW = rinc_png32(); picH = rinc_png32();
      for (i = 8; i < 17; i++) rinc_pngByteIn();
      if (w > 0 && h > 0) rinc_flagSprites = (picW / (uint32_t)w) * (picH / (uint32_t)h);
      continue;
    }
    if (type == 0x726E4667u || type == 0x726E4634u) { /* rnFg, rnF4: the flags, 8 bits or 32 a record */
      uint32_t size = type == 0x726E4634u ? 8 : 5;
      for (i = 0; i + size <= len && !rinc_pngBad; i += size) {
        int32_t x = rinc_pngByteIn() << 8, y, f;
        x |= rinc_pngByteIn(); y = rinc_pngByteIn() << 8; y |= rinc_pngByteIn();
        f = size == 8 ? (int32_t)rinc_png32() : rinc_pngByteIn();
        if (w > 0 && h > 0) { /* (by sprite: those at a sprite's top left in the picture, with any) */
          uint32_t s;
          if (!f || x % w || y % h || (uint32_t)x >= picW / (uint32_t)w * (uint32_t)w || (uint32_t)y >= picH) continue;
          s = (uint32_t)(y / h) * (picW / (uint32_t)w) + (uint32_t)(x / w);
          if (bytes) { /* (the index's entry: its value's number; the values after the index) */
            uint32_t k = rinc_flagValue(bytes + rinc_flagSprites * rinc_flagWide, &distinct, 0xFFFFFFFFu, f);
            bytes[s * rinc_flagWide] = (uint8_t)k;
            if (rinc_flagWide == 2) bytes[s * 2 + 1] = (uint8_t)(k >> 8);
          } else if (rinc_flagScratch && !over && !rinc_flagValue(rinc_flagScratch, &distinct, rinc_flagScratchMost, f))
            over = 1; /* (no room to tell them apart: counted as all different) */
        } else if ((uint32_t)n * 3 + 3 <= cap) {
          out[n * 3] = x; out[n * 3 + 1] = y; out[n * 3 + 2] = f;
        }
        n++;
      }
      if (w > 0 && h > 0 && !bytes) { /* (counting: the room its index and values need) */
        rinc_flagDistinct = rinc_flagScratch && !over ? distinct : (uint32_t)n;
        if (sprites && n) *sprites = rinc_flagSprites * (rinc_flagDistinct > 255 ? 2u : 1u) + rinc_flagDistinct * 4;
      }
      break;
    }
    for (i = 0; i < len + 4; i++) rinc_pngByteIn(); /* (another: skipped, its CRC too) */
  }
  rinc_pngClose();
  return rinc_pngBad ? -1 : n;
}

/* part of a sheet saved uncompressed (rinc_pngWrite's sheet): its rows read in turn, each a stored block,
   those in the part kept (its columns, shifted to start on a byte), the rest passed over: into out, packed
   (an indexed one of 1, 2 or 4 bits, then its palette) or a byte a pixel. -3 if it isn't such a sheet */
static int rinc_pngPart(uint8_t *out, uint32_t cap, uint32_t w, uint32_t h, int depth, int kind, uint32_t rowBytes, const int32_t *part,
                        int packed, const uint8_t *map, uint32_t size[2], uint32_t *need, int *depthOut) {
  int32_t x0 = part[0] < 0 ? 0 : part[0], y0 = part[1] < 0 ? 0 : part[1];
  int32_t x1 = part[0] + part[2] > (int32_t)w ? (int32_t)w : part[0] + part[2], y1 = part[1] + part[3] > (int32_t)h ? (int32_t)h : part[1] + part[3];
  uint32_t pw, ph, outRow, bytes, y, i;
  uint8_t *stage;
  int b0, b1;
  if (kind != 3) return -3;
  if (x1 <= x0 || y1 <= y0) return -1; /* (nothing of it in the picture) */
  pw = (uint32_t)(x1 - x0); ph = (uint32_t)(y1 - y0);
  packed = packed && depth < 8;
  outRow = packed ? (pw * (uint32_t)depth + 7) / 8 : pw;
  bytes = ph * outRow + (packed ? 1u << depth : 0);
  size[0] = pw; size[1] = ph;
  *need = bytes + rowBytes; /* (and a row, read in, after it) */
  if (*need > cap) return -2;
  stage = out + bytes;
  b0 = rinc_pngData8(); b1 = rinc_pngData8();
  if (b0 < 0 || b1 < 0 || (b0 & 15) != 8) return -3; /* (zlib's header: deflate) */
  for (y = 0; y < (uint32_t)y1; y++) {
    int hd[5], f;
    for (i = 0; i < 5; i++) hd[i] = rinc_pngData8();
    if (hd[0] < 0 || (hd[0] & 6) || (uint32_t)(hd[1] | hd[2] << 8) != rowBytes + 1 || ((hd[1] | hd[2] << 8) ^ (hd[3] | hd[4] << 8)) != 0xffff) return -3; /* (a stored block, a row) */
    if ((f = rinc_pngData8()) != 0) return -3; /* (its filter: none) */
    for (i = 0; i < rowBytes; i++) { int c = rinc_pngData8(); if (c < 0) return -3; stage[i] = (uint8_t)c; }
    if (y < (uint32_t)y0) continue;
    {
      uint8_t *to = out + (y - (uint32_t)y0) * outRow;
      if (packed) memset(to, 0, outRow);
      for (i = 0; i < pw; i++) {
        uint32_t bit = ((uint32_t)x0 + i) * (uint32_t)depth;
        int v = depth == 8 ? stage[(uint32_t)x0 + i] : stage[bit / 8] >> (8 - depth - (int)(bit % 8)) & ((1 << depth) - 1);
        if (packed) { uint32_t o = i * (uint32_t)depth; to[o / 8] |= (uint8_t)(v << (8 - depth - (int)(o % 8))); }
        else to[i] = map[v];
      }
    }
  }
  if (packed) { memcpy(out + ph * outRow, map, (size_t)(1u << depth)); *depthOut = depth; }
  return (int)bytes;
}
int rinc_pngRead(const char *path, uint8_t *out, uint32_t cap, uint32_t size[2], uint32_t *need, int packed, int *depthOut, const int32_t *part) {
  uint8_t *map = rinc_png.r.map; /* (an indexed PNG's colors, as the palette's) */
  uint32_t w = 0, h = 0, rowBytes, base, end = 0, x, y, len, type;
  int depth = 0, kind = -1, channels, pixelBytes, i, b;
  uint8_t sig[8];
  size[0] = size[1] = 0; *need = 0; *depthOut = 8;
  if (!out || rinc_pngOpen(path)) return -1;
  rinc_pngBad = 0; rinc_pngInLen = rinc_pngInAt = 0; rinc_pngLeft = 0;
  for (i = 0; i < 8; i++) sig[i] = (uint8_t)rinc_pngByteIn();
  if (memcmp(sig, "\211PNG\r\n\032\n", 8)) { rinc_pngClose(); return -1; }
  for (i = 0; i < 256; i++) map[i] = (uint8_t)i;
  for (;;) { /* chunks, up to the first IDAT */
    len = rinc_png32(); type = rinc_png32();
    if (rinc_pngBad) { rinc_pngClose(); return -1; }
    if (type == 0x49484452u) { /* IHDR */
      uint8_t hd[13];
      for (i = 0; i < 13; i++) hd[i] = (uint8_t)rinc_pngByteIn();
      w = (uint32_t)hd[0] << 24 | (uint32_t)hd[1] << 16 | (uint32_t)hd[2] << 8 | hd[3];
      h = (uint32_t)hd[4] << 24 | (uint32_t)hd[5] << 16 | (uint32_t)hd[6] << 8 | hd[7];
      depth = hd[8]; kind = hd[9];
      if (hd[12] || !w || !h || w > 4096 || h > 4096 || (kind == 3 ? depth > 8 : depth != 8) || (kind != 0 && kind != 2 && kind != 3 && kind != 4 && kind != 6)) {
        rinc_pngClose(); return -1; /* (interlaced, 16 bits, or the like: not read) */
      }
      rinc_png32();
    } else if (type == 0x504C5445u) { /* PLTE: each color, the palette's nearest */
      for (i = 0; i < (int)(len / 3); i++) {
        uint32_t c = (uint32_t)rinc_pngByteIn() << 16; c |= (uint32_t)rinc_pngByteIn() << 8; c |= (uint32_t)rinc_pngByteIn();
        if (i < 256) map[i] = rinc_nearest(c, i);
      }
      for (i = (int)(len / 3) * 3; i < (int)len; i++) rinc_pngByteIn();
      rinc_png32();
    } else if (type == 0x74524E53u && kind == 3) { /* tRNS: see-through colors are 0 */
      for (i = 0; i < (int)len; i++) { b = rinc_pngByteIn(); if (i < 256 && b < 128) map[i] = 0; }
      rinc_png32();
    } else if (type == 0x49444154u) { rinc_pngLeft = len; break; } /* IDAT */
    else { for (x = 0; x < len + 4; x++) rinc_pngByteIn(); } /* (any other: skipped, its CRC too) */
    if (rinc_pngBad || (!len && type == 0x49454E44u)) { rinc_pngClose(); return -1; } /* (IEND, before any IDAT) */
  }
  if (kind < 0) { rinc_pngClose(); return -1; }
  channels = kind == 2 ? 3 : kind == 4 ? 2 : kind == 6 ? 4 : 1;
  rowBytes = (w * (uint32_t)channels * (uint32_t)depth + 7) / 8;
  pixelBytes = (channels * depth + 7) / 8;
  size[0] = w; size[1] = h;
  if (part) { /* (a part of it: a sheet saved uncompressed, read a row at a time) */
    int r = rinc_pngPart(out, cap, w, h, depth, kind, rowBytes, part, packed, map, size, need, depthOut);
    rinc_pngClose();
    return r;
  }
  *need = h * ((rowBytes > w ? rowBytes : w) + 1); /* (the rows as they come, as its end) */
  packed = packed && kind == 3 && depth < 8; /* (kept as it is: an indexed one of 1, 2 or 4 bits; then its palette) */
  if (packed && *need < h * rowBytes + (1u << depth)) *need = h * rowBytes + (1u << depth);
  base = *need - h * (rowBytes + 1);
  if (*need > cap) { rinc_pngClose(); return -2; }
  if (rinc_inflate(out, base, *need, &end) || end - base < h * (rowBytes + 1)) { rinc_pngClose(); return -1; }
  rinc_pngClose();
  for (y = 0; y < h; y++) { /* the filters, undone, in place */
    uint8_t *row = out + base + y * (rowBytes + 1), *up = y ? row - (rowBytes + 1) : 0;
    int f = row[0];
    row++;
    if (up) up++;
    for (x = 0; x < rowBytes; x++) {
      int a = x >= (uint32_t)pixelBytes ? row[x - (uint32_t)pixelBytes] : 0, u = up ? up[x] : 0, c = up && x >= (uint32_t)pixelBytes ? up[x - (uint32_t)pixelBytes] : 0;
      row[x] = (uint8_t)(row[x] + (f == 1 ? a : f == 2 ? u : f == 3 ? (a + u) / 2 : f == 4 ? rinc_paeth(a, u, c) : 0));
    }
  }
  if (packed) { /* each row as it is (its pixels, packed), where it goes; then its palette: index -> Rinc's color */
    for (y = 0; y < h; y++) memmove(out + y * rowBytes, out + base + y * (rowBytes + 1) + 1, rowBytes);
    memcpy(out + h * rowBytes, map, (size_t)(1u << depth));
    *depthOut = depth;
    return (int)(h * rowBytes + (1u << depth));
  }
  for (y = 0; y < h; y++) { /* each row's pixels, as the palette's colors, where they go */
    const uint8_t *row = out + base + y * (rowBytes + 1) + 1;
    uint8_t *to = out + y * w; /* (each pixel onto bytes already read) */
    uint32_t last = 0xFFFFFFFFu; uint8_t lastColor = 0; /* (the color before, often the same) */
    for (x = 0; x < w; x++) {
      uint32_t c;
      if (kind == 3) { uint32_t bit = x * (uint32_t)depth; to[x] = map[row[bit / 8] >> (8 - depth - (int)(bit % 8)) & ((1 << depth) - 1)]; continue; }
      if (kind == 0 || kind == 4) { if (kind == 4 && row[x * 2 + 1] < 128) { to[x] = 0; continue; } c = row[x * (uint32_t)channels] * 0x010101u; }
      else { if (kind == 6 && row[x * 4 + 3] < 128) { to[x] = 0; continue; } c = (uint32_t)row[x * (uint32_t)channels] << 16 | (uint32_t)row[x * (uint32_t)channels + 1] << 8 | row[x * (uint32_t)channels + 2]; }
      if (c != last) { last = c; lastColor = rinc_nearest(c, -1); }
      to[x] = lastColor;
    }
  }
  return (int)(w * h);
}
