#ifndef VB_SECURE_BUS_H
#define VB_SECURE_BUS_H
/* VBrobot secure part bus (VBSB) for microcontrollers -- same frames as vbrobot.securelink.
 *
 * One keyed BLAKE2s (RFC 7693) per frame, 8-byte header, per-part key, per-boot session
 * keys, counters against replay. No heap, no floating point, C99. Carry the frames over
 * CAN FD, UART / RS-485 (inside COBS + CRC), SPI or Ethernet: the transport gives the length.
 *
 *   frame = magic 0xB5 | type<<4 | (taglen & 15) | src | dst | counter u32 LE | payload | tag
 */
#include <stddef.h>
#include <stdint.h>

#define VBSB_MAGIC 0xB5u
#define VBSB_JOIN 1u
#define VBSB_KEYS 2u
#define VBSB_DATA 3u
#define VBSB_CONTROLLER 0u
#define VBSB_HEADER 8u
#define VBSB_NONCE 8u
#define VBSB_MAX_TAG 16u

enum {
  VBSB_OK = 0,
  VBSB_E_ARG = -1,      /* bad argument or buffer too small */
  VBSB_E_FORMAT = -2,   /* wrong magic, type, address or length */
  VBSB_E_AUTH = -3,     /* tag does not match: forged or corrupted */
  VBSB_E_REPLAY = -4,   /* counter not fresh */
  VBSB_E_STATE = -5,    /* not joined, tripped or counter exhausted */
};

typedef struct {
  uint32_t h[8], t, n;
  uint8_t buf[64];
  uint8_t outlen;
} vbsb_blake2s;

void vbsb_blake2s_init(vbsb_blake2s *s, size_t outlen, const uint8_t *key, size_t keylen);
void vbsb_blake2s_update(vbsb_blake2s *s, const uint8_t *in, size_t len);
void vbsb_blake2s_final(vbsb_blake2s *s, uint8_t *out);

/* Controller MCU only: key of one part from the robot's bus master key and the part id ("vbp1-..."). */
void vbsb_part_key(const uint8_t master[32], const char *part_id, uint8_t out[32]);

/* One end of a controller <-> part link (use it in the part; a controller MCU keeps one per part). */
typedef struct {
  uint8_t key[32];        /* part key (flashed at provisioning) */
  uint8_t tx[32], rx[32]; /* session keys */
  uint8_t nonce[VBSB_NONCE];
  uint32_t sent, last, window;
  uint8_t addr, taglen, max_failures, fails;
  uint8_t joined, pending, tripped, is_controller;
} vbsb_link;

/* Tag length 16 is encoded as nibble zero. */
/* addr 1..254, taglen 4..16, window >= 1 (accepted counter gap), max_failures >= 1 */
int vbsb_init(vbsb_link *l, uint8_t addr, const uint8_t key[32], uint8_t taglen, uint32_t window,
              uint8_t max_failures, int is_controller);

/* Part: build JOIN with a fresh random nonce (from a TRNG / unique id + boot counter). */
int vbsb_join(vbsb_link *l, const uint8_t nonce[VBSB_NONCE], uint8_t *out, size_t cap, size_t *len);
/* Controller: check a JOIN and build the KEYS answer with its own fresh nonce. */
int vbsb_answer(vbsb_link *l, const uint8_t *join, size_t jlen, const uint8_t nonce[VBSB_NONCE], uint8_t *out,
                size_t cap, size_t *len);
/* Part: check KEYS and derive the session keys. */
int vbsb_keys(vbsb_link *l, const uint8_t *frame, size_t len);

/* DATA in either direction. */
int vbsb_seal(vbsb_link *l, const uint8_t *payload, size_t plen, uint8_t *out, size_t cap, size_t *len);
/* Verifies, checks freshness; on success points *payload into frame. After max_failures
 * failures in a row the link trips: hold the safe state and JOIN again. */
int vbsb_open(vbsb_link *l, const uint8_t *frame, size_t len, const uint8_t **payload, size_t *plen);

#endif
