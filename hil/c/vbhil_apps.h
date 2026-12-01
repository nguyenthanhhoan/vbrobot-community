/*
 * vbhil_apps -- sample robot controllers for the HIL firmware (C99).
 *
 * The same controller code runs on a microcontroller (ESP32, STM32, AVR,
 * RP2040), on a Linux SBC and in the virtual MCU on a PC, so a controller is
 * proven in the 3D physics simulation before the real robot exists.
 *
 *   sine   any robot, any mode   smooth per-joint sine around the start pose
 *   crawl  quadruped, position   statically stable crawl gait (12 joints,
 *                                legs fl, fr, rl, rr x hip, thigh, knee)
 *   drive  mobile base, velocity drives a square with the IMU gyro closing
 *                                the heading loop (2 joints: left, right wheel)
 *   sweep  6-axis arm, position  moves down to the floor and sweeps an object
 *                                aside with the flange, then returns home
 *
 * Controllers for the real robot models in models/ (joint order as listed in
 * each model's vbrobot.json):
 *   walk4    Unitree Go2 (12 joints, position)   stands up and crawls forward
 *   balance  Unitree H1 (19 joints, position)    balances on the IMU (ankle and
 *                                                hip strategy), squats, waves
 *   pick     Franka Panda (7 + gripper, position) picks a cube up and places it
 *   push     UR5e (6 joints, position)           pushes a box along the floor
 *   (the TIAGo mobile base runs drive)
 *
 * A controller that does not fit the CONFIG (joint count or mode) holds the
 * robot still (position: start pose, velocity / torque: zero).
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#ifndef VBHIL_APPS_H
#define VBHIL_APPS_H

#include "vbhil_device.h"

#ifdef __cplusplus
extern "C" {
#endif

enum {
    VBHIL_APP_SINE = 0,
    VBHIL_APP_CRAWL = 1,
    VBHIL_APP_DRIVE = 2,
    VBHIL_APP_SWEEP = 3,
    VBHIL_APP_WALK4 = 4,
    VBHIL_APP_BALANCE = 5,
    VBHIL_APP_PICK = 6,
    VBHIL_APP_PUSH = 7,
    VBHIL_APP_COUNT = 8
};

typedef struct {
    int id;
    uint8_t started;
    uint8_t fits; /* the CONFIG suits this controller */
    uint32_t tick0;
    float q0[VBHIL_MAX_JOINTS];
    vbhil_demo sine;
    /* drive */
    float yaw, yaw_goal, seg_t0;
    uint8_t seg;
    /* sweep, pick, push: waypoint player */
    uint8_t wp;
    float wp_t0, wp_dur;
    float wp_from[VBHIL_MAX_JOINTS];
    /* balance: IMU tilt estimate (rad) */
    float pitch, roll;
} vbhil_app;

/* Controller id for a name ("sine", "crawl", ..., "push"), or -1. */
int vbhil_app_from_name(const char *name);
const char *vbhil_app_name(int id);
void vbhil_app_init(vbhil_app *app, int id);
/* vbhil_control_fn: pass a vbhil_app* as user. */
void vbhil_app_control(void *user, const vbhil_config *cfg, const vbhil_sensor *sensor, vbhil_command *cmd);

#ifdef __cplusplus
}
#endif
#endif /* VBHIL_APPS_H */
