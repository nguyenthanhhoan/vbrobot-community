// VBrobot secure-bus part node (Arduino framework: ESP32, STM32, AVR, RP2040).
//
// The board is one joint drive of a robot. It talks to the robot's main controller over
// its USB serial port with the compiled VBrobot secure-bus library (../../lib): JOIN at
// start-up, then authenticated DATA frames (counter + 8-byte BLAKE2s tag) in both directions.
// Forged, replayed or foreign frames are dropped; 3 in a row trip the link, the joint holds
// its position and the board asks to JOIN again. The LED is lit while the link is keyed.
// Host side: python examples/61_secure_bus_board.py --port <port>
//
// SPDX-License-Identifier: Apache-2.0
#include <Arduino.h>

extern "C" {
#include "part_node.h"
}

#if __has_include("part_key_local.h")
#include "part_key_local.h"  // written by: python examples/61_secure_bus_board.py --provision
#else
#include "part_key.h"        // demo key, development only
#endif

#if defined(ARDUINO_ARCH_AVR) || defined(ARDUINO_ARCH_STM32) || defined(ARDUINO_ARCH_ESP32)
#include <EEPROM.h>
#define HAVE_EEPROM 1
#endif
#ifndef LED_BUILTIN
#define LED_BUILTIN 2
#endif
#ifndef PART_BAUD
#define PART_BAUD 115200
#endif

static part_node part;
static uint32_t boot_count;

static void write_serial(const uint8_t *data, size_t len, void *) { Serial.write(data, len); }

// Part nonces must never repeat: a persistent boot counter, timing jitter and ADC noise are
// mixed with BLAKE2s. Boards with a hardware RNG use it as well. For production use a TRNG.
static void make_nonce(uint8_t out[VBSB_NONCE], void *) {
  static uint32_t calls;
  vbsb_blake2s h;
  uint8_t digest[32];
  vbsb_blake2s_init(&h, 32, nullptr, 0);
  uint32_t seed[4] = {boot_count, ++calls, (uint32_t)micros(), (uint32_t)millis()};
  vbsb_blake2s_update(&h, (const uint8_t *)seed, sizeof seed);
#if defined(ARDUINO_ARCH_ESP32)
  uint32_t hw[4] = {esp_random(), esp_random(), esp_random(), esp_random()};
  vbsb_blake2s_update(&h, (const uint8_t *)hw, sizeof hw);
#endif
  for (int i = 0; i < 32; i++) {
    uint16_t sample[2] = {(uint16_t)analogRead(A0), (uint16_t)micros()};
    vbsb_blake2s_update(&h, (const uint8_t *)sample, sizeof sample);
  }
  vbsb_blake2s_final(&h, digest);
  memcpy(out, digest, VBSB_NONCE);
}

void setup() {
  Serial.begin(PART_BAUD);
  pinMode(LED_BUILTIN, OUTPUT);
#ifdef HAVE_EEPROM
#if defined(ARDUINO_ARCH_ESP32)
  EEPROM.begin(8);
#endif
  EEPROM.get(0, boot_count);
  boot_count++;
  EEPROM.put(0, boot_count);
#if defined(ARDUINO_ARCH_ESP32)
  EEPROM.commit();
#endif
#endif
  pn_init(&part, PART_ADDR, PART_KEY, write_serial, make_nonce, nullptr);
}

void loop() {
  static uint32_t last_us = micros();
  uint8_t buf[64];
  size_t n = 0;
  while (Serial.available() && n < sizeof buf) buf[n++] = (uint8_t)Serial.read();
  if (n) pn_receive(&part, buf, n);
  uint32_t now_us = micros();
  pn_poll(&part, millis(), (now_us - last_us) * 1e-6f);
  last_us = now_us;
  digitalWrite(LED_BUILTIN, pn_holding(&part) ? LOW : HIGH);
}
