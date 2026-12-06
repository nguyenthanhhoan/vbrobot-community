/* A robot part on the VBrobot secure bus -- see part_node.h.  SPDX-License-Identifier: Apache-2.0 */
#include "part_node.h"

#include <string.h>

#include "vbhil.h" /* COBS helpers of the HIL C library */

static void put(part_node *p, const uint8_t *frame, size_t len) {
  uint8_t wire[PN_WIRE_MAX];
  size_t n = vbhil_cobs_encode(frame, len, wire);
  wire[n++] = 0;
  p->write(wire, n, p->user);
}

static void join(part_node *p, uint32_t now_ms) {
  uint8_t nonce[VBSB_NONCE], frame[PN_FRAME_MAX];
  size_t len;
  p->nonce(nonce, p->user);
  if (vbsb_join(&p->link, nonce, frame, sizeof frame, &len) == VBSB_OK) put(p, frame, len);
  p->last_join_ms = now_ms;
}

int pn_init(part_node *p, uint8_t addr, const uint8_t key[32], pn_write_fn write, pn_nonce_fn nonce, void *user) {
  memset(p, 0, sizeof *p);
  p->write = write;
  p->nonce = nonce;
  p->user = user;
  /* tag 8 bytes, accept up to 1024 lost frames, trip after 3 bad frames in a row */
  return vbsb_init(&p->link, addr, key, 8, 1024, 3, 0);
}

int pn_holding(const part_node *p) { return !p->link.joined; }

static void reply(part_node *p) {
  uint8_t payload[7], frame[PN_FRAME_MAX];
  size_t len;
  memcpy(payload, &p->position, 4);
  payload[4] = (uint8_t)p->rejected;
  payload[5] = (uint8_t)(p->rejected >> 8);
  payload[6] = (uint8_t)pn_holding(p);
  if (vbsb_seal(&p->link, payload, sizeof payload, frame, sizeof frame, &len) == VBSB_OK) put(p, frame, len);
}

static void handle(part_node *p, const uint8_t *frame, size_t len) {
  const uint8_t *payload;
  size_t plen;
  int r;
  if (len < VBSB_HEADER) return;
  if ((frame[1] >> 4) == VBSB_KEYS) {
    if (vbsb_keys(&p->link, frame, len) == VBSB_OK) reply(p); /* first reply confirms the new session */
    return;
  }
  r = vbsb_open(&p->link, frame, len, &payload, &plen);
  if (r != VBSB_OK) {
    if (p->rejected < 0xFFFF) p->rejected++;
    return; /* dropped; after 3 in a row the link trips and pn_poll() asks to JOIN again */
  }
  p->accepted++;
  if (plen == 5 && payload[0] == 1) {
    float target;
    memcpy(&target, payload + 1, 4);
    if (target == target && target > -10.0f && target < 10.0f) p->target = target; /* finite, in range */
  }
  reply(p);
}

void pn_receive(part_node *p, const uint8_t *data, size_t len) {
  size_t i;
  for (i = 0; i < len; i++) {
    if (data[i] != 0) {
      if (p->rx_len < sizeof p->rx) p->rx[p->rx_len++] = data[i];
      else p->rx_len = sizeof p->rx + 1; /* overlong: drop until the next delimiter */
      continue;
    }
    if (p->rx_len > 0 && p->rx_len <= sizeof p->rx) {
      uint8_t frame[PN_FRAME_MAX];
      int n = vbhil_cobs_decode(p->rx, p->rx_len, frame, sizeof frame);
      if (n > 0) handle(p, frame, (size_t)n);
    }
    p->rx_len = 0;
  }
}

void pn_poll(part_node *p, uint32_t now_ms, float dt) {
  if (!p->link.joined) {
    if (p->link.tripped || !p->link.pending || now_ms - p->last_join_ms >= 500) join(p, now_ms);
    return; /* holding: the joint does not move */
  }
  {
    float k = dt / 0.02f; /* 20 ms first-order servo */
    if (k > 1.0f) k = 1.0f;
    p->position += (p->target - p->position) * k;
  }
}
