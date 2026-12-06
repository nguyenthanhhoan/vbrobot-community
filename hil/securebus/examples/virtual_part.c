/* Virtual robot part on the VBrobot secure bus: the part_node of the firmware, on stdin/stdout.
 *
 *   virtual_part ADDR KEY_HEX64        (the host controller starts it as a child process)
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>

#include "part_node.h"

#ifdef _WIN32
#include <fcntl.h>
#include <io.h>
#include <windows.h>
#include <bcrypt.h>
#pragma comment(lib, "bcrypt.lib")
static void random_bytes(uint8_t *out, size_t n) { BCryptGenRandom(NULL, out, (ULONG)n, BCRYPT_USE_SYSTEM_PREFERRED_RNG); }
static uint32_t now_ms(void) { return (uint32_t)GetTickCount64(); }
#else
#include <unistd.h>
static void random_bytes(uint8_t *out, size_t n) {
  FILE *f = fopen("/dev/urandom", "rb");
  if (!f || fread(out, 1, n, f) != n) { fprintf(stderr, "no random source\n"); exit(2); }
  fclose(f);
}
static uint32_t now_ms(void) {
  struct timespec ts;
  clock_gettime(CLOCK_MONOTONIC, &ts);
  return (uint32_t)(ts.tv_sec * 1000u + ts.tv_nsec / 1000000u);
}
#endif

static void write_out(const uint8_t *data, size_t len, void *user) {
  (void)user;
  fwrite(data, 1, len, stdout);
  fflush(stdout);
}

static void nonce(uint8_t out[VBSB_NONCE], void *user) {
  (void)user;
  random_bytes(out, VBSB_NONCE);
}

int main(int argc, char **argv) {
  part_node part;
  uint8_t key[32], buf[256];
  int addr, i;
  if (argc != 3 || strlen(argv[2]) != 64 || (addr = atoi(argv[1])) < 1 || addr > 254) {
    fprintf(stderr, "usage: virtual_part ADDR KEY_HEX64\n");
    return 2;
  }
  for (i = 0; i < 32; i++) {
    unsigned v;
    if (sscanf(argv[2] + 2 * i, "%2x", &v) != 1) return 2;
    key[i] = (uint8_t)v;
  }
#ifdef _WIN32
  _setmode(_fileno(stdin), _O_BINARY);
  _setmode(_fileno(stdout), _O_BINARY);
#endif
  if (pn_init(&part, (uint8_t)addr, key, write_out, nonce, NULL) != VBSB_OK) return 2;
  memset(key, 0, sizeof key);
  pn_poll(&part, now_ms(), 0.0f); /* first JOIN */
  for (;;) {
    /* lockstep with the controller: every byte batch is a command; time advances 1 ms per frame */
#ifdef _WIN32
    int n = _read(0, buf, (unsigned)sizeof buf);
#else
    ssize_t n = read(0, buf, sizeof buf);
#endif
    if (n <= 0) return 0; /* controller closed the pipe */
    pn_receive(&part, buf, (size_t)n);
    pn_poll(&part, now_ms(), 0.001f);
  }
}
