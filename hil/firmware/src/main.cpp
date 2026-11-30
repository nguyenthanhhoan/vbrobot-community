// VBrobot HIL reference firmware (Arduino framework: ESP32, STM32, AVR, RP2040).
//
// The board talks to the VBrobot physics simulator over its USB serial port:
// it receives simulated sensors (SENSOR) every tick and answers with an
// actuator command (COMMAND) computed by user_control(). Until the simulator
// configures it, the board announces itself with HELLO twice a second.
// The on-board LED is lit while a session runs and blinks fast after a STOP.
//
// SPDX-License-Identifier: Apache-2.0
#include <Arduino.h>

#include "vbhil_device.h"

#ifndef VBHIL_BOARD
#define VBHIL_BOARD "arduino"
#endif
#ifndef VBHIL_BAUD
#define VBHIL_BAUD 115200
#endif
#ifndef VBHIL_FW_VERSION
#define VBHIL_FW_VERSION 0x010000
#endif
#ifndef LED_BUILTIN
#define LED_BUILTIN 2
#endif

static vbhil_device dev;
static vbhil_demo demo;

// Your controller goes here: read sensor->position[j], velocity[j], effort[j],
// gyro/accel and contact[], write cmd->value[j] in the configured mode
// (cfg->mode: VBHIL_POSITION rad|m, VBHIL_VELOCITY rad/s|m/s, VBHIL_TORQUE N*m|N).
// The library clamps every value to the limits from CONFIG before sending.
static void user_control(void *user, const vbhil_config *cfg, const vbhil_sensor *sensor, vbhil_command *cmd) {
    vbhil_demo_control(user, cfg, sensor, cmd);
}

static void send(int n) {
    if (n > 0) Serial.write(dev.out, (size_t)n);
}

void setup() {
    Serial.begin(VBHIL_BAUD);
    pinMode(LED_BUILTIN, OUTPUT);
    vbhil_demo_init(&demo);
    vbhil_device_init(&dev, VBHIL_BOARD, VBHIL_FW_VERSION, VBHIL_CAP_POSITION | VBHIL_CAP_VELOCITY | VBHIL_CAP_TORQUE,
                      user_control, &demo);
}

void loop() {
    static uint32_t last_hello = 0;
    uint32_t now = millis();
    if (!dev.configured && now - last_hello >= 500) {
        last_hello = now;
        send(vbhil_device_hello(&dev));
    }
    while (Serial.available() > 0) send(vbhil_device_push(&dev, (uint8_t)Serial.read()));
    if (dev.stopped && dev.configured)
        digitalWrite(LED_BUILTIN, (now / 100) % 2 ? HIGH : LOW);
    else
        digitalWrite(LED_BUILTIN, dev.configured ? HIGH : LOW);
}
