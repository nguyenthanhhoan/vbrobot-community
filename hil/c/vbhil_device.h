/*
 * vbhil_device -- device side of the VBrobot HIL protocol (C99).
 *
 * The same code runs on a microcontroller (ESP32, STM32, AVR, RP2040), on a
 * Linux SBC and in the "virtual MCU" on a PC. Feed received bytes one by one
 * to vbhil_device_push(); whenever it returns > 0, send that many bytes from
 * device->out back to the host.
 *
 * Every command is clamped to the limits from CONFIG before it is sent, and a
 * STOP (or a SENSOR flagged STOPPED) latches the device silent until the host
 * sends a new CONFIG.
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#ifndef VBHIL_DEVICE_H
#define VBHIL_DEVICE_H

#include "vbhil.h"

#ifdef __cplusplus
extern "C" {
#endif

/* Fills cmd->value[0..cfg->n_joints) for the sensor sample; cmd->mode is cfg->mode. */
typedef void (*vbhil_control_fn)(void *user, const vbhil_config *cfg, const vbhil_sensor *sensor,
                                 vbhil_command *cmd);

#define VBHIL_FAULT_BAD_CONFIG 1u
#define VBHIL_FAULT_UNSUPPORTED_MODE 2u
#define VBHIL_FAULT_NOT_CONFIGURED 3u

typedef struct {
    vbhil_rx rx;
    vbhil_message msg;
    vbhil_config cfg;
    vbhil_command cmd;
    uint8_t out[VBHIL_FRAME_MAX];
    char board[VBHIL_BOARD_SIZE];
    uint32_t fw_version;
    uint16_t caps;
    uint32_t session;
    uint32_t seq;
    uint8_t configured;
    uint8_t stopped;
    uint32_t frames_ok;
    uint32_t frames_bad;
    uint32_t commands;
    vbhil_control_fn control;
    void *user;
} vbhil_device;

void vbhil_device_init(vbhil_device *d, const char *board, uint32_t fw_version, uint16_t caps,
                       vbhil_control_fn control, void *user);
/* Builds a HELLO frame in d->out; returns its length. Send it until READY. */
int vbhil_device_hello(vbhil_device *d);
/* Builds a HEARTBEAT frame in d->out; returns its length. */
int vbhil_device_heartbeat(vbhil_device *d, uint32_t uptime_ms);
/* Processes one received byte; returns the length of a reply in d->out, or 0. */
int vbhil_device_push(vbhil_device *d, uint8_t byte);

/* Reference controller: a smooth per-joint sine around the start pose.
 * POSITION mode sends the target, VELOCITY mode a P-velocity, TORQUE mode PD torque. */
typedef struct {
    float amplitude; /* fraction of half the joint range, 0..1 */
    float frequency; /* Hz */
    float kp;        /* torque mode: N*m/rad per N*m of max_effort */
    float kd;        /* torque mode: N*m*s/rad per N*m of max_effort */
    uint8_t started;
    uint32_t tick0;
    float q0[VBHIL_MAX_JOINTS];
} vbhil_demo;

void vbhil_demo_init(vbhil_demo *demo);
void vbhil_demo_control(void *user, const vbhil_config *cfg, const vbhil_sensor *sensor, vbhil_command *cmd);

#ifdef __cplusplus
}
#endif
#endif /* VBHIL_DEVICE_H */
