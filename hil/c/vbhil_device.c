/* vbhil_device -- device side of the VBrobot HIL protocol. SPDX-License-Identifier: Apache-2.0 */
#include "vbhil_device.h"

#include <math.h>
#include <string.h>

void vbhil_device_init(vbhil_device *d, const char *board, uint32_t fw_version, uint16_t caps,
                       vbhil_control_fn control, void *user) {
    memset(d, 0, sizeof *d);
    vbhil_rx_init(&d->rx);
    strncpy(d->board, board ? board : "", VBHIL_BOARD_SIZE - 1);
    d->fw_version = fw_version;
    d->caps = caps;
    d->control = control;
    d->user = user;
}

static int emit(vbhil_device *d, uint8_t type) {
    d->msg.type = type;
    d->msg.session = d->session;
    d->msg.seq = ++d->seq;
    int n = vbhil_encode(&d->msg, d->out, sizeof d->out);
    return n > 0 ? n : 0;
}

static int fault(vbhil_device *d, uint16_t code) {
    memset(&d->msg.u, 0, sizeof d->msg.u);
    d->msg.u.code = code;
    return emit(d, VBHIL_FAULT);
}

int vbhil_device_hello(vbhil_device *d) {
    memset(&d->msg.u, 0, sizeof d->msg.u);
    d->msg.u.hello.proto_version = VBHIL_VERSION;
    d->msg.u.hello.max_joints = VBHIL_MAX_JOINTS > 255 ? 255 : VBHIL_MAX_JOINTS;
    d->msg.u.hello.caps = d->caps;
    d->msg.u.hello.fw_version = d->fw_version;
    memcpy(d->msg.u.hello.board, d->board, VBHIL_BOARD_SIZE);
    return emit(d, VBHIL_HELLO);
}

int vbhil_device_heartbeat(vbhil_device *d, uint32_t uptime_ms) {
    memset(&d->msg.u, 0, sizeof d->msg.u);
    d->msg.u.uptime_ms = uptime_ms;
    return emit(d, VBHIL_HEARTBEAT);
}

static int vbhil_finite(float x) { return x == x && x - x == 0.0f; }

static int config_ok(const vbhil_config *c) {
    for (unsigned j = 0; j < c->n_joints; ++j) {
        if (!vbhil_finite(c->min[j]) || !vbhil_finite(c->max[j]) || !vbhil_finite(c->max_velocity[j]) || !vbhil_finite(c->max_effort[j]))
            return 0;
        if (!(c->min[j] < c->max[j]) || !(c->max_velocity[j] > 0.0f) || !(c->max_effort[j] > 0.0f)) return 0;
    }
    return c->period_us >= 100u && c->period_us <= 1000000u;
}

static float clamp(float x, float lo, float hi) { return x < lo ? lo : (x > hi ? hi : x); }

static int on_config(vbhil_device *d) {
    const vbhil_config *c = &d->msg.u.config;
    d->session = d->msg.session;
    d->configured = 0;
    d->stopped = 1;
    if (!config_ok(c)) return fault(d, VBHIL_FAULT_BAD_CONFIG);
    if (!(d->caps & (1u << c->mode))) return fault(d, VBHIL_FAULT_UNSUPPORTED_MODE);
    d->cfg = *c;
    d->configured = 1;
    d->stopped = 0;
    memset(&d->msg.u, 0, sizeof d->msg.u);
    d->msg.u.ready.n_joints = d->cfg.n_joints;
    d->msg.u.ready.mode = d->cfg.mode;
    return emit(d, VBHIL_READY);
}

static int on_sensor(vbhil_device *d) {
    const vbhil_sensor *s = &d->msg.u.sensor;
    if (!d->configured) return fault(d, VBHIL_FAULT_NOT_CONFIGURED);
    if (d->msg.session != d->session) return 0; /* stale or foreign session */
    if (s->flags & VBHIL_SENSOR_STOPPED) d->stopped = 1;
    if (d->stopped || s->n_joints != d->cfg.n_joints) return 0;
    vbhil_command *c = &d->cmd;
    memset(c, 0, sizeof *c);
    c->tick = s->tick;
    c->mode = d->cfg.mode;
    c->n_joints = d->cfg.n_joints;
    if (d->control) d->control(d->user, &d->cfg, s, c);
    for (unsigned j = 0; j < c->n_joints; ++j) {
        float v = vbhil_finite(c->value[j]) ? c->value[j] : 0.0f;
        if (c->mode == VBHIL_POSITION)
            v = vbhil_finite(c->value[j]) ? clamp(v, d->cfg.min[j], d->cfg.max[j]) : clamp(s->position[j], d->cfg.min[j], d->cfg.max[j]);
        else if (c->mode == VBHIL_VELOCITY)
            v = clamp(v, -d->cfg.max_velocity[j], d->cfg.max_velocity[j]);
        else
            v = clamp(v, -d->cfg.max_effort[j], d->cfg.max_effort[j]);
        c->value[j] = v;
    }
    c->mode = d->cfg.mode;
    c->n_joints = d->cfg.n_joints;
    c->tick = s->tick;
    d->msg.u.command = *c;
    d->commands++;
    return emit(d, VBHIL_COMMAND);
}

int vbhil_device_push(vbhil_device *d, uint8_t byte) {
    int st = vbhil_rx_push(&d->rx, byte, &d->msg);
    if (st < 0) {
        d->frames_bad++;
        return 0;
    }
    if (st == 0) return 0;
    d->frames_ok++;
    switch (d->msg.type) {
    case VBHIL_CONFIG: return on_config(d);
    case VBHIL_SENSOR: return on_sensor(d);
    case VBHIL_STOP:
        if (d->msg.session == d->session) d->stopped = 1;
        return 0;
    default: return 0;
    }
}

/* ---- reference controller ------------------------------------------------ */
void vbhil_demo_init(vbhil_demo *demo) {
    memset(demo, 0, sizeof *demo);
    demo->amplitude = 0.3f;
    demo->frequency = 0.25f;
    demo->kp = 4.0f;
    demo->kd = 0.4f;
}

void vbhil_demo_control(void *user, const vbhil_config *cfg, const vbhil_sensor *s, vbhil_command *cmd) {
    vbhil_demo *demo = (vbhil_demo *)user;
    const float two_pi = 6.28318530718f;
    if (!demo->started || s->tick == 0) { /* oscillate around the pose the robot starts in */
        demo->tick0 = s->tick;
        for (unsigned j = 0; j < cfg->n_joints; ++j) demo->q0[j] = s->position[j];
        demo->started = 1;
    }
    float t = (float)(s->tick - demo->tick0) * (float)cfg->period_us * 1e-6f;
    float w = two_pi * demo->frequency;
    float ramp = t < 1.0f ? t : 1.0f;
    for (unsigned j = 0; j < cfg->n_joints; ++j) {
        float q0 = demo->q0[j];
        float amp = demo->amplitude * 0.5f * (cfg->max[j] - cfg->min[j]);
        if (amp > 0.9f * (q0 - cfg->min[j])) amp = 0.9f * (q0 - cfg->min[j]);
        if (amp > 0.9f * (cfg->max[j] - q0)) amp = 0.9f * (cfg->max[j] - q0);
        if (amp < 0.0f) amp = 0.0f;
        /* peak reference speed amp * (w + 1/s ramp) stays under 80 % of the limit */
        if (amp * (w + 1.0f) > 0.8f * cfg->max_velocity[j]) amp = 0.8f * cfg->max_velocity[j] / (w + 1.0f);
        float sn = sinf(w * t), cs = cosf(w * t);
        float q_ref = q0 + ramp * amp * sn;
        float dq_ref = ramp * amp * w * cs + (t < 1.0f ? amp * sn : 0.0f);
        if (cfg->mode == VBHIL_POSITION) {
            cmd->value[j] = q_ref;
        } else if (cfg->mode == VBHIL_VELOCITY) {
            cmd->value[j] = dq_ref + 5.0f * (q_ref - s->position[j]);
        } else {
            float kp = demo->kp * cfg->max_effort[j];
            float kd = demo->kd * cfg->max_effort[j];
            cmd->value[j] = kp * (q_ref - s->position[j]) + kd * (dq_ref - s->velocity[j]);
        }
    }
}
