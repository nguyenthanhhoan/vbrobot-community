/* A robot part (one joint drive) on the VBrobot secure bus -- shared by the firmware and the
 * virtual part. Frames travel as COBS(frame) + 0x00 over a serial line.
 *
 * Application payloads inside authenticated DATA frames (little endian):
 *   controller -> part : u8 command (1 = set target) | f32 target (rad)
 *   part -> controller : f32 position (rad) | u16 rejected frames | u8 flags (bit 0: holding)
 *
 * At start-up and after a TRIP the part sends JOIN every 500 ms until the controller answers
 * with KEYS. While tripped it holds its position.
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#ifndef PART_NODE_H
#define PART_NODE_H
#include <stddef.h>
#include <stdint.h>
#include "vbsb/secure_bus.h"

#define PN_FRAME_MAX 64
#define PN_WIRE_MAX (PN_FRAME_MAX + PN_FRAME_MAX / 254 + 2)

typedef void (*pn_write_fn)(const uint8_t *data, size_t len, void *user);
typedef void (*pn_nonce_fn)(uint8_t nonce[VBSB_NONCE], void *user);

typedef struct {
  vbsb_link link;
  pn_write_fn write;
  pn_nonce_fn nonce;
  void *user;
  uint8_t rx[PN_WIRE_MAX];
  size_t rx_len;
  float position, target;
  uint16_t rejected;
  uint32_t last_join_ms, accepted;
} part_node;

int pn_init(part_node *p, uint8_t addr, const uint8_t key[32], pn_write_fn write, pn_nonce_fn nonce, void *user);
/* feed received serial bytes */
void pn_receive(part_node *p, const uint8_t *data, size_t len);
/* call often: sends JOIN when not keyed, moves the joint towards its target (dt in seconds) */
void pn_poll(part_node *p, uint32_t now_ms, float dt);
int pn_holding(const part_node *p);

#endif
