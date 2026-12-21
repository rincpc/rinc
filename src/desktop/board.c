/* rinc -setup-board: Rinc onto a Fruit Jam, from this computer, with nothing else installed. The firmware
   and the card's files are built into this rinc (tools/boardsetup.cmake), so the board, the card and the
   desktop are one version, and nothing's fetched.

   1. The firmware: a board already running Rinc is found on USB serial (Raspberry Pi's vendor id, and it
      answers as Rinc) and restarted into its bootloader (the port opened at 1200 baud, the Pico SDK's
      signal). A board that isn't (a new one) is put there by hand, once: BOOT held, RESET tapped. Either
      way it shows as a drive (RP2350, its INFO_UF2.TXT says so), and rinc.uf2 copied onto it is flashed;
      the board restarts on its own.
   2. The card: once the board's back, each file put over serial, as tools/install.py does (the
      firmware's own console, Ctrl-B, needs nothing on the card: its put command, the file as hex). Or,
      with -to, into a card in a reader here. Only Rinc's own files are replaced: projects and saves stay.

   Only a port that answers as Rinc is restarted by itself: another board on USB (a keyboard's, say) is
   never touched.

   The same steps, from an app with them on its screen (system/setup): the desktop module's setup (src/desktop/
   desktop.rio), which runs them on a thread of their own, so the app keeps drawing, and says where they are. */
#define _CRT_SECURE_NO_WARNINGS
#define _DEFAULT_SOURCE /* (cfmakeraw, nanosleep: glibc's) */
#define _DARWIN_C_SOURCE
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
#include <stdarg.h>
#include "rinc.h"
#include "desktop_host.h"
/* desktop.rio's enums, in its order */
enum { rinc_Step_idle, rinc_Step_looking, rinc_Step_boot, rinc_Step_firmware, rinc_Step_restarting, rinc_Step_files, rinc_Step_done, rinc_Step_failed };
enum { rinc_Ask_look, rinc_Ask_all, rinc_Ask_firmware, rinc_Ask_files, rinc_Ask_cancel, rinc_Ask_cards };
#ifdef _WIN32
#include <windows.h>
#include <direct.h>
#else
#include <dirent.h>
#include <fcntl.h>
#include <termios.h>
#include <unistd.h>
#include <sys/ioctl.h>
#include <sys/stat.h>
#include <time.h>
#endif

const uint8_t *rinc_tool(const char *name, uint32_t *size); /* (main.c: rinc's tools, after its program: the firmware, UF2Z, and the card's files, CARD) */
static const uint8_t *rinc_boardFiles; static uint32_t rinc_boardFilesSize;

/* where setting up is (the app's desktop.setup asks), what it said last, and whether to stop */
static volatile int rinc_setupApp, rinc_setupStepNow, rinc_setupStop;
static char rinc_setupSaid[400];
static void rinc_setupLock(int on);
static void rinc_tell(int err, const char *fmt, ...) {
  char text[sizeof rinc_setupSaid]; const char *s = text; size_t n; va_list ap;
  va_start(ap, fmt); vsnprintf(text, sizeof text, fmt, ap); va_end(ap);
  if (!rinc_setupApp) { fputs(text, err ? stderr : stdout); fflush(err ? stderr : stdout); return; }
  while (*s == '\n') s++;
  if (!strncmp(s, "rinc: ", 6)) s += 6;
  n = strlen(s);
  while (n && s[n - 1] == '\n') n--;
  rinc_setupLock(1); snprintf(rinc_setupSaid, sizeof rinc_setupSaid, "%.*s", (int)n, s); rinc_setupLock(0);
}
static int rinc_stopped(void) { /* (asked to stop: said so) */
  if (rinc_setupStop) rinc_tell(1, "rinc: stopped\n");
  return rinc_setupStop;
}
static void rinc_nap(int ms) {
#ifdef _WIN32
  Sleep((DWORD)ms);
#else
  struct timespec t = {ms / 1000, (long)(ms % 1000) * 1000000L};
  nanosleep(&t, 0);
#endif
}

/* ---------------------------------------------------------------- serial */

#ifdef _WIN32
typedef HANDLE rinc_Port;
#define rinc_NO_PORT INVALID_HANDLE_VALUE
static rinc_Port rinc_portOpen(const char *name, int baud) {
  char path[80]; DCB d; COMMTIMEOUTS t = {MAXDWORD, 0, 0, 0, 2000};
  HANDLE h;
  snprintf(path, sizeof path, "\\\\.\\%s", name);
  h = CreateFileA(path, GENERIC_READ | GENERIC_WRITE, 0, 0, OPEN_EXISTING, 0, 0);
  if (h == INVALID_HANDLE_VALUE) return h;
  memset(&d, 0, sizeof d); d.DCBlength = sizeof d;
  GetCommState(h, &d);
  d.BaudRate = (DWORD)baud; d.ByteSize = 8; d.Parity = NOPARITY; d.StopBits = ONESTOPBIT; d.fBinary = 1;
  d.fDtrControl = DTR_CONTROL_ENABLE; d.fRtsControl = RTS_CONTROL_ENABLE; d.fOutxCtsFlow = d.fOutxDsrFlow = d.fOutX = d.fInX = 0;
  if (!SetCommState(h, &d) || !SetCommTimeouts(h, &t)) { CloseHandle(h); return INVALID_HANDLE_VALUE; } /* (at 1200: the board's gone already) */
  return h;
}
static void rinc_portClose(rinc_Port p) { CloseHandle(p); }
static int rinc_portWrite(rinc_Port p, const char *s, int n) {
  DWORD put; int at = 0;
  while (at < n) { if (!WriteFile(p, s + at, (DWORD)(n - at), &put, 0) || !put) return -1; at += (int)put; }
  return 0;
}
static int rinc_portRead(rinc_Port p, char *buf, int cap) { DWORD got = 0; return ReadFile(p, buf, (DWORD)cap, &got, 0) ? (int)got : -1; }
/* the ports present (HARDWARE\DEVICEMAP\SERIALCOMM) that are Raspberry Pi's USB serial (VID 2E8A, as the
   Pico SDK's is): their names, COM3 say, space-separated */
static void rinc_portsOf(char *out, size_t cap) {
  HKEY usb, map; char present[1024] = " ", name[256], value[64]; DWORD i, j, n, vn, type;
  out[0] = 0;
  if (!RegOpenKeyExA(HKEY_LOCAL_MACHINE, "HARDWARE\\DEVICEMAP\\SERIALCOMM", 0, KEY_READ, &map)) {
    for (i = 0; vn = sizeof name, n = sizeof value, !RegEnumValueA(map, i, name, &vn, 0, &type, (BYTE *)value, &n); i++)
      if (type == REG_SZ && strlen(present) + strlen(value) + 2 < sizeof present) { strcat(present, value); strcat(present, " "); }
    RegCloseKey(map);
  }
  if (RegOpenKeyExA(HKEY_LOCAL_MACHINE, "SYSTEM\\CurrentControlSet\\Enum\\USB", 0, KEY_READ, &usb)) return;
  for (i = 0; n = sizeof name, !RegEnumKeyExA(usb, i, name, &n, 0, 0, 0, 0); i++) {
    HKEY dev; char inst[256];
    if (_strnicmp(name, "VID_2E8A", 8) || RegOpenKeyExA(usb, name, 0, KEY_READ, &dev)) continue;
    for (j = 0; n = sizeof inst, !RegEnumKeyExA(dev, j, inst, &n, 0, 0, 0, 0); j++) {
      HKEY params; char key[300], port[64], word[70]; DWORD pn = sizeof port;
      snprintf(key, sizeof key, "%s\\Device Parameters", inst);
      if (RegOpenKeyExA(dev, key, 0, KEY_READ, &params)) continue;
      if (!RegQueryValueExA(params, "PortName", 0, &type, (BYTE *)port, &pn) && type == REG_SZ) {
        snprintf(word, sizeof word, " %s ", port);
        if (strstr(present, word) && !strstr(out, port) && strlen(out) + strlen(port) + 2 < cap) { strcat(out, port); strcat(out, " "); }
      }
      RegCloseKey(params);
    }
    RegCloseKey(dev);
  }
  RegCloseKey(usb);
}
#else
typedef int rinc_Port;
#define rinc_NO_PORT (-1)
static rinc_Port rinc_portOpen(const char *name, int baud) {
  struct termios t; int f = open(name, O_RDWR | O_NOCTTY | O_NONBLOCK), dtr = TIOCM_DTR;
  if (f < 0) return -1;
  if (tcgetattr(f, &t)) { close(f); return -1; }
  cfmakeraw(&t);
  cfsetispeed(&t, baud == 1200 ? B1200 : B115200); cfsetospeed(&t, baud == 1200 ? B1200 : B115200);
  t.c_cflag |= CLOCAL | CREAD;
  tcsetattr(f, TCSANOW, &t);
  ioctl(f, TIOCMBIS, &dtr);
  return f;
}
static void rinc_portClose(rinc_Port p) { close(p); }
static int rinc_portWrite(rinc_Port p, const char *s, int n) {
  int at = 0, k, tries = 0;
  while (at < n) {
    k = (int)write(p, s + at, (size_t)(n - at));
    if (k > 0) { at += k; tries = 0; }
    else if (++tries > 500) return -1;
    else rinc_nap(10);
  }
  return 0;
}
static int rinc_portRead(rinc_Port p, char *buf, int cap) { int k = (int)read(p, buf, (size_t)cap); return k < 0 ? 0 : k; }
/* the ports that may be a Rinc: Raspberry Pi's USB serial on Linux (VID 2e8a, from sysfs), and the USB
   modems on macOS (cu.usbmodem*: each asked, Rinc's answers) */
static void rinc_portsOf(char *out, size_t cap) {
  DIR *d; struct dirent *e;
  out[0] = 0;
#ifdef __APPLE__
  if (!(d = opendir("/dev"))) return;
  while ((e = readdir(d)))
    if (!strncmp(e->d_name, "cu.usbmodem", 11) && strlen(out) + strlen(e->d_name) + 7 < cap) { strcat(out, "/dev/"); strcat(out, e->d_name); strcat(out, " "); }
#else
  if (!(d = opendir("/sys/class/tty"))) return;
  while ((e = readdir(d))) {
    char path[300], vid[8] = ""; FILE *f;
    if (strncmp(e->d_name, "ttyACM", 6)) continue;
    snprintf(path, sizeof path, "/sys/class/tty/%s/device/../idVendor", e->d_name);
    if ((f = fopen(path, "r"))) { if (!fgets(vid, sizeof vid, f)) vid[0] = 0; fclose(f); }
    if (!strncmp(vid, "2e8a", 4) && strlen(out) + strlen(e->d_name) + 7 < cap) { strcat(out, "/dev/"); strcat(out, e->d_name); strcat(out, " "); }
  }
#endif
  closedir(d);
}
#endif

/* what the board says, until a line (its console's prompt taken off) starts with one of ends: that line
   in *line, 1; or 0, quiet for wait ms */
static int rinc_portUntil(rinc_Port p, const char *const *ends, int wait, char *line, size_t cap) {
  static char got[8192]; int n = 0, quiet = 0, k, i, at;
  while (quiet < wait) {
    k = rinc_portRead(p, got + n, (int)sizeof got - 1 - n);
    if (k > 0) { n += k; quiet = 0; } else { rinc_nap(10); quiet += 10; }
    got[n] = 0;
    for (at = 0, i = 0; i <= n; i++) {
      if (got[i] != '\n' && got[i] != '\r' && got[i]) continue;
      { const char *s = got + at; int len = i - at, e;
        while (len > 0 && (*s == '>' || *s == ' ')) { s++; len--; }
        for (e = 0; ends[e]; e++)
          if (len >= (int)strlen(ends[e]) && !strncmp(s, ends[e], strlen(ends[e]))) {
            snprintf(line, cap, "%.*s", len, s);
            return 1;
          } }
      at = i + 1;
    }
    if (n > (int)sizeof got - 512) { memmove(got, got + n - 256, 256); n = 256; }
  }
  return 0;
}
/* the firmware's own console on port name (Ctrl-B: whatever's running gives way), if it's a Rinc's */
static rinc_Port rinc_rincAt(const char *name) {
  static const char *const ready[] = {"Rinc: rio REPL", 0};
  char line[200]; rinc_Port p = rinc_portOpen(name, 115200);
  if (p == rinc_NO_PORT) return p;
  if (rinc_portWrite(p, "\x02", 1) || !rinc_portUntil(p, ready, 3000, line, sizeof line)) { rinc_portClose(p); return rinc_NO_PORT; }
  rinc_nap(200);
  while (rinc_portRead(p, line, sizeof line) > 0) {} /* (what's said after it) */
  return p;
}
/* a Rinc on USB: its console open, its port's name in name; or none */
static rinc_Port rinc_findRinc(const char *given, char *name, size_t cap) {
  char ports[1024], *s, *e; rinc_Port p;
  if (given) { snprintf(name, cap, "%s", given); return rinc_rincAt(given); }
  rinc_portsOf(ports, sizeof ports);
  for (s = ports; *s; s = e + 1) {
    if (!(e = strchr(s, ' '))) break;
    *e = 0;
    if ((p = rinc_rincAt(s)) != rinc_NO_PORT) { snprintf(name, cap, "%s", s); return p; }
  }
  return rinc_NO_PORT;
}

/* ---------------------------------------------------------------- the bootloader's drive */

static int rinc_isBootDrive(const char *dir) {
  char path[600], text[512]; FILE *f; size_t n;
  snprintf(path, sizeof path, "%s/INFO_UF2.TXT", dir);
  if (!(f = fopen(path, "rb"))) return 0;
  n = fread(text, 1, sizeof text - 1, f); text[n] = 0;
  fclose(f);
  return strstr(text, "RP2350") != 0;
}
/* the RP2350's bootloader drive, mounted: its folder in out */
static int rinc_findDrive(char *out, size_t cap) {
#ifdef _WIN32
  DWORD drives = GetLogicalDrives(); int i; UINT was = SetErrorMode(SEM_FAILCRITICALERRORS); /* (no "insert a disk" box for an empty reader) */
  for (i = 2; i < 26; i++) {
    char root[4] = {(char)('A' + i), ':', '\\', 0};
    if (!(drives >> i & 1) || GetDriveTypeA(root) != DRIVE_REMOVABLE) continue;
    root[2] = 0;
    if (rinc_isBootDrive(root)) { snprintf(out, cap, "%s", root); SetErrorMode(was); return 1; }
  }
  SetErrorMode(was);
#else
  const char *user = getenv("USER");
  char bases[3][200]; int b;
#ifdef __APPLE__
  snprintf(bases[0], sizeof bases[0], "/Volumes"); bases[1][0] = bases[2][0] = 0;
#else
  snprintf(bases[0], sizeof bases[0], "/media/%s", user ? user : "");
  snprintf(bases[1], sizeof bases[1], "/run/media/%s", user ? user : "");
  snprintf(bases[2], sizeof bases[2], "/media");
#endif
  for (b = 0; b < 3; b++) {
    DIR *d; struct dirent *e;
    if (!bases[b][0] || !(d = opendir(bases[b]))) continue;
    while ((e = readdir(d))) {
      char dir[600];
      if (e->d_name[0] == '.') continue;
      snprintf(dir, sizeof dir, "%s/%s", bases[b], e->d_name);
      if (rinc_isBootDrive(dir)) { snprintf(out, cap, "%s", dir); closedir(d); return 1; }
    }
    closedir(d);
  }
#endif
  return 0;
}

/* ---------------------------------------------------------------- what's built in */

static const uint8_t *rinc_gzFrom; static uint32_t rinc_gzLeft;
static int rinc_gzRead(char *buf, int n) {
  uint32_t k = (uint32_t)n < rinc_gzLeft ? (uint32_t)n : rinc_gzLeft;
  memcpy(buf, rinc_gzFrom, k); rinc_gzFrom += k; rinc_gzLeft -= k;
  return (int)k;
}
/* the firmware, unzipped (malloc'd): its size in *size, or 0 */
static uint8_t *rinc_boardUf2(uint32_t *size) {
  uint32_t n, at = 10, usize; const uint8_t *g = rinc_tool("UF2Z", &n); uint8_t *out;
  if (!g || n < 18 || g[0] != 0x1F || g[1] != 0x8B || g[2] != 8) return 0;
  if (g[3] & 4) at += 2 + (g[at] | g[at + 1] << 8); /* (FEXTRA) */
  if (g[3] & 8) while (at < n && g[at++]) {} /* (FNAME) */
  if (g[3] & 16) while (at < n && g[at++]) {} /* (FCOMMENT) */
  if (g[3] & 2) at += 2; /* (FHCRC) */
  usize = (uint32_t)g[n - 4] | (uint32_t)g[n - 3] << 8 | (uint32_t)g[n - 2] << 16 | (uint32_t)g[n - 1] << 24;
  if (at >= n - 8 || !(out = (uint8_t *)malloc(usize))) return 0;
  rinc_gzFrom = g + at; rinc_gzLeft = n - 8 - at;
  if ((uint32_t)rinc_inflateRaw(rinc_gzRead, n - 8 - at, out, usize) != usize) { free(out); return 0; }
  *size = usize;
  return out;
}
static int rinc_filesRead(uint32_t at, uint8_t *buf, uint32_t n) {
  if (at > rinc_boardFilesSize) return -1;
  if (n > rinc_boardFilesSize - at) n = rinc_boardFilesSize - at;
  memcpy(buf, rinc_boardFiles + at, n);
  return (int)n;
}
static void rinc_filesTell(int err, const char *text) { rinc_tell(err, "%s", text); }
/* each of the card's files to put */
static int rinc_eachFile(int (*put)(const char *rel, const uint8_t *data, uint32_t n)) {
  rinc_Zip z;
  memset(&z, 0, sizeof z);
  z.size = rinc_boardFilesSize; z.read = rinc_filesRead; z.name = "the card's files"; z.tell = rinc_filesTell; z.put = put;
  return rinc_zipInstall(&z);
}

static int rinc_fileCount;
static int rinc_countFile(const char *rel, const uint8_t *data, uint32_t n) { (void)rel; (void)data; (void)n; rinc_fileCount++; return 0; }

/* the card in a reader: each file into to/rinc/..., its folders made */
static const char *rinc_cardTo; static int rinc_cardDone;
static void rinc_makeDirs(char *path) { /* (each folder of path, but its last part: any not there yet, from its top; a slash or a backslash between) */
  char *s, was;
  for (s = path + 1; *s; s++)
    if ((*s == '/' || *s == '\\') && s[-1] != ':') {
      was = *s; *s = 0;
#ifdef _WIN32
      _mkdir(path);
#else
      mkdir(path, 0777);
#endif
      *s = was;
    }
}
static int rinc_putCard(const char *rel, const uint8_t *data, uint32_t n) {
  char path[800]; FILE *f;
  if (rinc_stopped()) return -1;
  snprintf(path, sizeof path, "%s/rinc/%s", rinc_cardTo, rel);
  rinc_makeDirs(path);
  if (!(f = fopen(path, "wb")) || (n && fwrite(data, 1, n, f) != n) || fclose(f)) { rinc_tell(1, "rinc: can't write %s\n", path); return -1; }
  rinc_cardDone++;
  return 0;
}

/* the board's card, over serial: each file with the console's put, as hex */
static rinc_Port rinc_putPort;
static int rinc_putBoard(const char *rel, const uint8_t *data, uint32_t n) {
  static const char *const start[] = {"putting", "can't", "no storage", "a path", 0};
  static const char *const end[] = {"saved", "couldn't", "gave up", 0};
  static const char hexDigits[] = "0123456789abcdef";
  char line[200], cmd[300], want[40], chunk[132]; uint32_t i; int k = 0;
  if (rinc_stopped()) return -1;
  snprintf(cmd, sizeof cmd, "put %s\r", rel);
  if (rinc_portWrite(rinc_putPort, cmd, (int)strlen(cmd)) || !rinc_portUntil(rinc_putPort, start, 20000, line, sizeof line)) {
    rinc_tell(1, "\nrinc: the board stopped answering (at %s)\n", rel); return -1;
  }
  if (strncmp(line, "putting", 7)) {
    if (!strncmp(line, "no storage", 10)) rinc_tell(1, "\nrinc: the board has no SD card in it (a FAT32 one): put one in, restart the board, and then: rinc -setup-board files\n");
    else rinc_tell(1, "\nrinc: %s: %s\n", rel, line);
    return -1;
  }
  for (i = 0; i < n; i++) { /* (128 hex digits a line) */
    chunk[k++] = hexDigits[data[i] >> 4]; chunk[k++] = hexDigits[data[i] & 15];
    if (k == 128 || i + 1 == n) {
      if (i + 1 < n) chunk[k++] = '\r';
      if (rinc_portWrite(rinc_putPort, chunk, k)) { rinc_tell(1, "\nrinc: the board stopped answering (at %s)\n", rel); return -1; }
      k = 0;
    }
  }
  snprintf(want, sizeof want, "saved %lu bytes", (unsigned long)n);
  if (rinc_portWrite(rinc_putPort, "\x04", 1) || !rinc_portUntil(rinc_putPort, end, 20000, line, sizeof line) || strcmp(line, want)) {
    rinc_tell(1, "\nrinc: %s: %s\n", rel, line); return -1;
  }
  rinc_cardDone++;
  if (!rinc_setupApp) { printf("\r  the card: %d of %d files", rinc_cardDone, rinc_fileCount); fflush(stdout); }
  return 0;
}

/* ---------------------------------------------------------------- the steps */

/* how: 0 both, 1 the firmware alone, 2 the card's files alone. port, drive: given (else found); to: the
   card in a reader, its folder (the files there, not over serial). 0 done, else 1 (said why) */
int rinc_setupBoard(int how, const char *port, const char *drive, const char *to) {
  char name[300], at[600]; rinc_Port p; int waited;
  uint32_t firmware;
  if (!(rinc_boardFiles = rinc_tool("CARD", &rinc_boardFilesSize)) || !rinc_tool("UF2Z", &firmware)) {
    rinc_tell(1, "rinc: this rinc hasn't the board's firmware and files (a release's has, after its program in its file: or build with RINC_BOARD_UF2)\n");
    return 1;
  }
  rinc_fileCount = 0; rinc_cardDone = 0;
  rinc_eachFile(rinc_countFile);
  rinc_setupStepNow = to ? rinc_Step_files : rinc_Step_looking;
  if (to) { /* (a card in a reader: no board needed) */
    rinc_cardTo = to;
    if (rinc_eachFile(rinc_putCard)) return 1;
    rinc_tell(0, "rinc: %d files into %s/rinc (Rinc's own: projects and saves there stay)\n", rinc_cardDone, to);
    return 0;
  }
  if (how != 2) {
    uint32_t size; uint8_t *uf2; FILE *f;
    if (drive) snprintf(at, sizeof at, "%s", drive);
    else if (rinc_findDrive(at, sizeof at)) rinc_tell(0, "rinc: a board's waiting for its firmware, at %s\n", at);
    else {
      if ((p = rinc_findRinc(port, name, sizeof name)) != rinc_NO_PORT) {
        rinc_portClose(p);
        rinc_tell(0, "rinc: Rinc's on %s: restarting it to take its new firmware\n", name);
        if ((p = rinc_portOpen(name, 1200)) != rinc_NO_PORT) rinc_portClose(p); /* (1200 baud: the Pico SDK's signal, into its bootloader) */
      } else if (port) { /* (named, and not answering as Rinc: another firmware, told the same way) */
        rinc_tell(0, "rinc: restarting the board on %s into its bootloader\n", port);
        if ((p = rinc_portOpen(port, 1200)) != rinc_NO_PORT) rinc_portClose(p);
      } else {
        rinc_setupStepNow = rinc_Step_boot;
        rinc_tell(0, "rinc: no Rinc answering on USB. The first time, put the board in its bootloader by hand:\n"
               "  hold its BOOT button, tap RESET, let go of BOOT. It shows up as a drive, RP2350.\n");
      }
      for (waited = 0; !rinc_findDrive(at, sizeof at); waited += 250) {
        if (waited > 5 * 60 * 1000) { rinc_tell(1, "rinc: no board came (its drive, RP2350)\n"); return 1; }
        if (rinc_stopped()) return 1;
        rinc_nap(250);
      }
      rinc_tell(0, "rinc: the board's at %s\n", at);
    }
    if (!rinc_isBootDrive(at)) { rinc_tell(1, "rinc: %s isn't an RP2350's bootloader (its INFO_UF2.TXT says not)\n", at); return 1; }
    if (!(uf2 = rinc_boardUf2(&size))) { rinc_tell(1, "rinc: the firmware built in is damaged\n"); return 1; }
    snprintf(name, sizeof name, "%s/rinc.uf2", at);
    rinc_setupStepNow = rinc_Step_firmware; /* (not stopped from here: a firmware half written won't start) */
    rinc_tell(0, "rinc: writing the firmware (%lu KB)...\n", (unsigned long)(size >> 10));
    f = fopen(name, "wb");
    if (!f || fwrite(uf2, 1, size, f) != size) { rinc_tell(1, "rinc: can't write %s\n", name); free(uf2); if (f) fclose(f); return 1; }
    fclose(f); /* (the board restarts once it has the last of it: closing may fail, it's gone) */
    free(uf2);
    rinc_tell(0, "rinc: the firmware's on: the board restarts\n");
    if (how == 1) return 0;
    rinc_setupStepNow = rinc_Step_restarting;
  }
  for (waited = 0; (p = rinc_findRinc(port, name, sizeof name)) == rinc_NO_PORT; waited += 500) {
    if (rinc_stopped()) return 1;
    if (!waited && how == 2) rinc_tell(0, "rinc: looking for Rinc on USB...\n");
    if (waited > 60 * 1000) { rinc_tell(1, "rinc: no Rinc answering on USB%s\n", how == 2 ? " (rinc -setup-board puts it on first)" : " after its restart"); return 1; }
    rinc_nap(500);
  }
  rinc_tell(0, "rinc: Rinc's on %s: its card's files (the system apps, the library, the docs)\n", name);
  rinc_putPort = p; rinc_cardDone = 0;
  rinc_setupStepNow = rinc_Step_files;
  if (rinc_eachFile(rinc_putBoard)) { rinc_portClose(p); return 1; }
  rinc_portWrite(p, "home\r", 5);
  rinc_portClose(p);
  rinc_tell(0, "\nrinc: the board's set up: Rinc's at home on its screen\n");
  return 0;
}

/* ---------------------------------------------------------------- the app's: desktop.setup */

#ifdef _WIN32
static CRITICAL_SECTION rinc_setupMutex; static int rinc_setupMutexMade;
static void rinc_setupLock(int on) {
  if (!rinc_setupMutexMade) { InitializeCriticalSection(&rinc_setupMutex); rinc_setupMutexMade = 1; } /* (first from the app's thread, before any other) */
  if (on) EnterCriticalSection(&rinc_setupMutex); else LeaveCriticalSection(&rinc_setupMutex);
}
#else
#include <pthread.h>
static pthread_mutex_t rinc_setupMutex = PTHREAD_MUTEX_INITIALIZER;
static void rinc_setupLock(int on) { if (on) pthread_mutex_lock(&rinc_setupMutex); else pthread_mutex_unlock(&rinc_setupMutex); }
#endif
static int rinc_setupHow, rinc_setupRunning; static char rinc_setupCard[600];
#ifdef _WIN32
static DWORD WINAPI rinc_setupRun(LPVOID unused) {
#else
static void *rinc_setupRun(void *unused) {
#endif
  int r = rinc_setupBoard(rinc_setupHow, 0, 0, rinc_setupCard[0] ? rinc_setupCard : 0);
  (void)unused;
  if (!r) rinc_tell(0, rinc_setupCard[0] ? "the card's ready: %d files (Rinc's own: projects and saves there stay)" : "the board's set up: Rinc's at home on its screen", rinc_cardDone);
  rinc_setupStepNow = rinc_setupStop ? rinc_Step_idle : r ? rinc_Step_failed : rinc_Step_done; /* (after what it says: the app sees both together) */
  rinc_setupRunning = 0;
  return 0;
}
/* the drives here a card could be in: removable ones, a line each (not a board's bootloader drive) */
static void rinc_cardsOf(char *out, size_t cap) {
  size_t n = 0; out[0] = 0;
#ifdef _WIN32
  { DWORD drives = GetLogicalDrives(); int i; UINT was = SetErrorMode(SEM_FAILCRITICALERRORS);
    for (i = 2; i < 26; i++) {
      char root[4] = {(char)('A' + i), ':', '\\', 0}; DWORD serial;
      if (!(drives >> i & 1) || GetDriveTypeA(root) != DRIVE_REMOVABLE || !GetVolumeInformationA(root, 0, 0, &serial, 0, 0, 0, 0)) continue; /* (a reader with a card in it) */
      root[2] = 0;
      if (!rinc_isBootDrive(root) && n + 4 < cap) n += (size_t)snprintf(out + n, cap - n, "%s\n", root);
    }
    SetErrorMode(was); }
#else
  const char *user = getenv("USER"); char bases[3][200]; int b;
#ifdef __APPLE__
  snprintf(bases[0], sizeof bases[0], "/Volumes"); bases[1][0] = bases[2][0] = 0;
#else
  snprintf(bases[0], sizeof bases[0], "/media/%s", user ? user : ""); snprintf(bases[1], sizeof bases[1], "/run/media/%s", user ? user : ""); bases[2][0] = 0;
#endif
  for (b = 0; b < 3; b++) {
    DIR *d; struct dirent *e;
    if (!bases[b][0] || !(d = opendir(bases[b]))) continue;
    while ((e = readdir(d))) {
      char dir[600];
      if (e->d_name[0] == '.' || !strcmp(e->d_name, "Macintosh HD")) continue;
      snprintf(dir, sizeof dir, "%s/%s", bases[b], e->d_name);
      if (!rinc_isBootDrive(dir) && n + strlen(dir) + 2 < cap) n += (size_t)snprintf(out + n, cap - n, "%s\n", dir);
    }
    closedir(d);
  }
#endif
}
/* setup(ask, card, said) -> Setup (desktop.rio) */
static void rinc_hostSetup(rio_Vm *v, rio_Val *a) { /* (-> Setup: where it goes in a[0], a[1]; ask, card and said after) */
  int ask = a[2].i; const char *card = (const char *)rio_sliceBytes(v, a + 3); uint32_t cardLen = a[4].u;
  char said[sizeof rinc_setupSaid]; desktop_Setup r; rinc_Out o;
  rinc_setupLock(1); rinc_setupLock(0); /* (made, here first) */
  if (ask == rinc_Ask_cards) rinc_cardsOf(said, sizeof said);
  else if (ask == rinc_Ask_cancel) { if (rinc_setupRunning) rinc_setupStop = 1; said[0] = 0; }
  else if (ask != rinc_Ask_look && !rinc_setupRunning) { /* (start: one at a time) */
    rinc_setupHow = ask == rinc_Ask_all ? 0 : ask == rinc_Ask_firmware ? 1 : 2;
    snprintf(rinc_setupCard, sizeof rinc_setupCard, "%.*s", card && cardLen < sizeof rinc_setupCard ? (int)cardLen : 0, card ? card : "");
    rinc_setupApp = 1; rinc_setupStop = 0; rinc_setupSaid[0] = 0; rinc_cardDone = rinc_fileCount = 0;
    rinc_setupStepNow = rinc_Step_looking; rinc_setupRunning = 1;
#ifdef _WIN32
    { HANDLE t = CreateThread(0, 0, rinc_setupRun, 0, 0, 0);
      if (t) CloseHandle(t); else { rinc_setupRunning = 0; rinc_setupStepNow = rinc_Step_failed; rinc_tell(1, "rinc: couldn't start setting up\n"); } }
#else
    { pthread_t t;
      if (!pthread_create(&t, 0, rinc_setupRun, 0)) pthread_detach(t); else { rinc_setupRunning = 0; rinc_setupStepNow = rinc_Step_failed; rinc_tell(1, "rinc: couldn't start setting up\n"); } }
#endif
  }
  if (ask != rinc_Ask_cards) { rinc_setupLock(1); snprintf(said, sizeof said, "%s", rinc_setupSaid); rinc_setupLock(0); }
  if (rinc_into(v, a + 5, &o)) { uint32_t k = (uint32_t)strlen(said); if (k > o.room) k = o.room; memcpy(o.end, said, k); rinc_outAdd(v, &o, k); }
  r.step = rinc_setupStepNow; r.done = rinc_cardDone; r.of = rinc_fileCount;
  rio_putStruct(v, a, &r, sizeof r);
}
/* the desktop module: its proc, and its source (desktop.rio, for apps to compile against) */
int rinc_desktopProcs(rio_Vm *vm) {
  return rio_addFfi(vm, "desktop.setup", desktop_setup_SIG, rinc_hostSetup) || rio_addSource(vm, "desktop", desktop_SOURCE, sizeof desktop_SOURCE - 1);
}
