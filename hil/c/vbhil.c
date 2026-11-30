/* vbhil -- VBrobot HIL wire protocol v1. SPDX-License-Identifier: Apache-2.0 */
#include "vbhil.h"

#include <string.h>

/* ---- CRC-32C (Castagnoli, reflected 0x82F63B78), check("123456789") = 0xE3069283 */
uint32_t vbhil_crc32c(const uint8_t *data, size_t len) {
    uint32_t crc = 0xFFFFFFFFu;
    for (size_t i = 0; i < len; ++i) {
        crc ^= data[i];
        for (int b = 0; b < 8; ++b) crc = (crc >> 1) ^ (0x82F63B78u & (0u - (crc & 1u)));
    }
    return crc ^ 0xFFFFFFFFu;
}

/* ---- COBS ---------------------------------------------------------------- */
size_t vbhil_cobs_encode(const uint8_t *in, size_t len, uint8_t *out) {
    size_t code_at = 0, o = 1;
    uint8_t code = 1;
    for (size_t i = 0; i < len; ++i) {
        if (in[i] == 0) {
            out[code_at] = code;
            code_at = o++;
            code = 1;
        } else {
            out[o++] = in[i];
            if (++code == 0xFF) {
                out[code_at] = code;
                code_at = o++;
                code = 1;
            }
        }
    }
    out[code_at] = code;
    return o;
}

int vbhil_cobs_decode(const uint8_t *in, size_t len, uint8_t *out, size_t cap) {
    size_t i = 0, o = 0;
    while (i < len) {
        uint8_t code = in[i++];
        if (code == 0) return VBHIL_E_COBS;
        for (uint8_t k = 1; k < code; ++k) {
            if (i >= len || in[i] == 0) return VBHIL_E_COBS;
            if (o >= cap) return VBHIL_E_OVERFLOW;
            out[o++] = in[i++];
        }
        if (code != 0xFF && i < len) {
            if (o >= cap) return VBHIL_E_OVERFLOW;
            out[o++] = 0;
        }
    }
    return (int)o;
}

/* ---- little-endian packing (portable, IEEE-754 float32 assumed) ----------- */
typedef struct {
    uint8_t *p;
    size_t n, cap;
    int err;
} wr;

static void w8(wr *w, uint8_t v) {
    if (w->n >= w->cap) {
        w->err = 1;
        return;
    }
    w->p[w->n++] = v;
}
static void w16(wr *w, uint16_t v) {
    w8(w, (uint8_t)v);
    w8(w, (uint8_t)(v >> 8));
}
static void w32(wr *w, uint32_t v) {
    w16(w, (uint16_t)v);
    w16(w, (uint16_t)(v >> 16));
}
static void wf(wr *w, float f) {
    uint32_t v;
    memcpy(&v, &f, 4);
    w32(w, v);
}
static void wfs(wr *w, const float *f, unsigned n) {
    for (unsigned i = 0; i < n; ++i) wf(w, f[i]);
}

typedef struct {
    const uint8_t *p;
    size_t n, len;
} rd;

static uint8_t r8(rd *r) { return r->p[r->n++]; }
static uint16_t r16(rd *r) {
    uint16_t v = r8(r);
    return (uint16_t)(v | ((uint16_t)r8(r) << 8));
}
static uint32_t r32(rd *r) {
    uint32_t v = r16(r);
    return v | ((uint32_t)r16(r) << 16);
}
static float rf(rd *r) {
    uint32_t v = r32(r);
    float f;
    memcpy(&f, &v, 4);
    return f;
}
static void rfs(rd *r, float *f, unsigned n) {
    for (unsigned i = 0; i < n; ++i) f[i] = rf(r);
}

static int body_write(const vbhil_message *m, wr *w) {
    switch (m->type) {
    case VBHIL_HELLO:
        w8(w, m->u.hello.proto_version);
        w8(w, m->u.hello.max_joints);
        w16(w, m->u.hello.caps);
        w32(w, m->u.hello.fw_version);
        for (int i = 0; i < VBHIL_BOARD_SIZE; ++i) w8(w, (uint8_t)m->u.hello.board[i]);
        return VBHIL_OK;
    case VBHIL_CONFIG: {
        const vbhil_config *c = &m->u.config;
        if (c->n_joints < 1 || c->n_joints > VBHIL_MAX_JOINTS || c->mode > VBHIL_TORQUE ||
            c->n_contacts > VBHIL_MAX_CONTACTS)
            return VBHIL_E_RANGE;
        w8(w, c->n_joints);
        w8(w, c->mode);
        w8(w, c->n_contacts);
        w8(w, c->flags);
        w32(w, c->period_us);
        for (unsigned j = 0; j < c->n_joints; ++j) {
            wf(w, c->min[j]);
            wf(w, c->max[j]);
            wf(w, c->max_velocity[j]);
            wf(w, c->max_effort[j]);
        }
        return VBHIL_OK;
    }
    case VBHIL_READY:
        w8(w, m->u.ready.n_joints);
        w8(w, m->u.ready.mode);
        w16(w, 0);
        return VBHIL_OK;
    case VBHIL_SENSOR: {
        const vbhil_sensor *s = &m->u.sensor;
        if (s->n_joints < 1 || s->n_joints > VBHIL_MAX_JOINTS || s->n_contacts > VBHIL_MAX_CONTACTS)
            return VBHIL_E_RANGE;
        w32(w, s->tick);
        w8(w, s->n_joints);
        w8(w, s->flags);
        w8(w, s->n_contacts);
        w8(w, 0);
        for (unsigned j = 0; j < s->n_joints; ++j) {
            wf(w, s->position[j]);
            wf(w, s->velocity[j]);
            wf(w, s->effort[j]);
        }
        wfs(w, s->gyro, 3);
        wfs(w, s->accel, 3);
        wfs(w, s->contact, s->n_contacts);
        return VBHIL_OK;
    }
    case VBHIL_COMMAND: {
        const vbhil_command *c = &m->u.command;
        if (c->n_joints < 1 || c->n_joints > VBHIL_MAX_JOINTS || c->mode > VBHIL_TORQUE) return VBHIL_E_RANGE;
        w32(w, c->tick);
        w8(w, c->mode);
        w8(w, c->n_joints);
        w16(w, 0);
        wfs(w, c->value, c->n_joints);
        return VBHIL_OK;
    }
    case VBHIL_STOP:
    case VBHIL_FAULT:
        w16(w, m->u.code);
        w16(w, 0);
        return VBHIL_OK;
    case VBHIL_HEARTBEAT:
        w32(w, m->u.uptime_ms);
        return VBHIL_OK;
    default:
        return VBHIL_E_TYPE;
    }
}

int vbhil_encode(const vbhil_message *m, uint8_t *frame, size_t cap) {
    uint8_t payload[VBHIL_PAYLOAD_MAX];
    wr w = {payload, 0, sizeof payload - VBHIL_CRC_SIZE, 0};
    w8(&w, 'V');
    w8(&w, 'B');
    w8(&w, VBHIL_VERSION);
    w8(&w, m->type);
    w32(&w, m->session);
    w32(&w, m->seq);
    int st = body_write(m, &w);
    if (st != VBHIL_OK) return st;
    if (w.err) return VBHIL_E_OVERFLOW;
    w.cap = sizeof payload;
    w32(&w, vbhil_crc32c(payload, w.n));
    if (cap < w.n + w.n / 254 + 2) return VBHIL_E_OVERFLOW;
    size_t n = vbhil_cobs_encode(payload, w.n, frame);
    frame[n++] = 0;
    return (int)n;
}

static int body_read(vbhil_message *m, rd *r) {
    size_t blen = r->len - r->n;
    switch (m->type) {
    case VBHIL_HELLO:
        if (blen != 8 + VBHIL_BOARD_SIZE) return VBHIL_E_LENGTH;
        m->u.hello.proto_version = r8(r);
        m->u.hello.max_joints = r8(r);
        m->u.hello.caps = r16(r);
        m->u.hello.fw_version = r32(r);
        for (int i = 0; i < VBHIL_BOARD_SIZE; ++i) m->u.hello.board[i] = (char)r8(r);
        return VBHIL_OK;
    case VBHIL_CONFIG: {
        vbhil_config *c = &m->u.config;
        if (blen < 8) return VBHIL_E_LENGTH;
        c->n_joints = r8(r);
        c->mode = r8(r);
        c->n_contacts = r8(r);
        c->flags = r8(r);
        c->period_us = r32(r);
        if (c->n_joints < 1 || c->n_joints > VBHIL_MAX_JOINTS || c->mode > VBHIL_TORQUE ||
            c->n_contacts > VBHIL_MAX_CONTACTS)
            return VBHIL_E_RANGE;
        if (blen != 8u + 16u * c->n_joints) return VBHIL_E_LENGTH;
        for (unsigned j = 0; j < c->n_joints; ++j) {
            c->min[j] = rf(r);
            c->max[j] = rf(r);
            c->max_velocity[j] = rf(r);
            c->max_effort[j] = rf(r);
        }
        return VBHIL_OK;
    }
    case VBHIL_READY:
        if (blen != 4) return VBHIL_E_LENGTH;
        m->u.ready.n_joints = r8(r);
        m->u.ready.mode = r8(r);
        return VBHIL_OK;
    case VBHIL_SENSOR: {
        vbhil_sensor *s = &m->u.sensor;
        if (blen < 8) return VBHIL_E_LENGTH;
        s->tick = r32(r);
        s->n_joints = r8(r);
        s->flags = r8(r);
        s->n_contacts = r8(r);
        (void)r8(r);
        if (s->n_joints < 1 || s->n_joints > VBHIL_MAX_JOINTS || s->n_contacts > VBHIL_MAX_CONTACTS)
            return VBHIL_E_RANGE;
        if (blen != 8u + 12u * s->n_joints + 24u + 4u * s->n_contacts) return VBHIL_E_LENGTH;
        for (unsigned j = 0; j < s->n_joints; ++j) {
            s->position[j] = rf(r);
            s->velocity[j] = rf(r);
            s->effort[j] = rf(r);
        }
        rfs(r, s->gyro, 3);
        rfs(r, s->accel, 3);
        rfs(r, s->contact, s->n_contacts);
        return VBHIL_OK;
    }
    case VBHIL_COMMAND: {
        vbhil_command *c = &m->u.command;
        if (blen < 8) return VBHIL_E_LENGTH;
        c->tick = r32(r);
        c->mode = r8(r);
        c->n_joints = r8(r);
        (void)r16(r);
        if (c->n_joints < 1 || c->n_joints > VBHIL_MAX_JOINTS || c->mode > VBHIL_TORQUE) return VBHIL_E_RANGE;
        if (blen != 8u + 4u * c->n_joints) return VBHIL_E_LENGTH;
        rfs(r, c->value, c->n_joints);
        return VBHIL_OK;
    }
    case VBHIL_STOP:
    case VBHIL_FAULT:
        if (blen != 4) return VBHIL_E_LENGTH;
        m->u.code = r16(r);
        return VBHIL_OK;
    case VBHIL_HEARTBEAT:
        if (blen != 4) return VBHIL_E_LENGTH;
        m->u.uptime_ms = r32(r);
        return VBHIL_OK;
    default:
        return VBHIL_E_TYPE;
    }
}

int vbhil_decode(const uint8_t *frame, size_t len, vbhil_message *m) {
    uint8_t payload[VBHIL_PAYLOAD_MAX];
    int n = vbhil_cobs_decode(frame, len, payload, sizeof payload);
    if (n < 0) return n;
    if (n < VBHIL_HEADER_SIZE + VBHIL_CRC_SIZE) return VBHIL_E_SHORT;
    size_t body_end = (size_t)n - VBHIL_CRC_SIZE;
    rd crc = {payload, body_end, (size_t)n};
    if (r32(&crc) != vbhil_crc32c(payload, body_end)) return VBHIL_E_CRC;
    rd r = {payload, 0, body_end};
    if (r8(&r) != 'V' || r8(&r) != 'B') return VBHIL_E_MAGIC;
    if (r8(&r) != VBHIL_VERSION) return VBHIL_E_VERSION;
    memset(m, 0, sizeof *m);
    m->type = r8(&r);
    m->session = r32(&r);
    m->seq = r32(&r);
    return body_read(m, &r);
}

void vbhil_rx_init(vbhil_rx *rx) {
    rx->len = 0;
    rx->overflow = 0;
}

int vbhil_rx_push(vbhil_rx *rx, uint8_t byte, vbhil_message *msg) {
    if (byte != 0) {
        if (rx->len < sizeof rx->buf)
            rx->buf[rx->len++] = byte;
        else
            rx->overflow = 1;
        return 0;
    }
    size_t len = rx->len;
    int overflow = rx->overflow;
    vbhil_rx_init(rx);
    if (overflow) return VBHIL_E_OVERFLOW;
    if (len == 0) return 0; /* idle delimiter */
    int st = vbhil_decode(rx->buf, len, msg);
    return st == VBHIL_OK ? 1 : st;
}

const char *vbhil_status_name(int s) {
    switch (s) {
    case VBHIL_OK: return "ok";
    case VBHIL_E_SHORT: return "short";
    case VBHIL_E_CRC: return "crc";
    case VBHIL_E_MAGIC: return "magic";
    case VBHIL_E_VERSION: return "version";
    case VBHIL_E_TYPE: return "type";
    case VBHIL_E_LENGTH: return "length";
    case VBHIL_E_RANGE: return "range";
    case VBHIL_E_COBS: return "cobs";
    case VBHIL_E_OVERFLOW: return "overflow";
    default: return "unknown";
    }
}
