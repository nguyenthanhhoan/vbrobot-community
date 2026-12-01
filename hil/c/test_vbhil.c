/* Unit tests for vbhil + vbhil_device. Also prints golden vectors with --vectors.
 * SPDX-License-Identifier: Apache-2.0 */
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "vbhil_apps.h"
#include "vbhil_device.h"

static int failures = 0;
#define CHECK(cond)                                                   \
    do {                                                              \
        if (!(cond)) {                                                \
            fprintf(stderr, "%s:%d: CHECK(%s)\n", __FILE__, __LINE__, #cond); \
            ++failures;                                               \
        }                                                             \
    } while (0)

static vbhil_message sample(uint8_t type) {
    vbhil_message m;
    memset(&m, 0, sizeof m);
    m.type = type;
    m.session = 0xA1B2C3D4u;
    m.seq = 7;
    switch (type) {
    case VBHIL_HELLO:
        m.u.hello.proto_version = 1;
        m.u.hello.max_joints = 64;
        m.u.hello.caps = 7;
        m.u.hello.fw_version = 0x010203;
        strcpy(m.u.hello.board, "esp32-devkit");
        break;
    case VBHIL_CONFIG:
        m.u.config.n_joints = 3;
        m.u.config.mode = VBHIL_TORQUE;
        m.u.config.n_contacts = 2;
        m.u.config.period_us = 2000;
        for (int j = 0; j < 3; ++j) {
            m.u.config.min[j] = -1.5f - (float)j;
            m.u.config.max[j] = 1.25f + (float)j;
            m.u.config.max_velocity[j] = 2.0f;
            m.u.config.max_effort[j] = 40.0f + (float)j;
        }
        break;
    case VBHIL_READY:
        m.u.ready.n_joints = 3;
        m.u.ready.mode = VBHIL_TORQUE;
        break;
    case VBHIL_SENSOR:
        m.u.sensor.tick = 42;
        m.u.sensor.n_joints = 3;
        m.u.sensor.flags = 0;
        m.u.sensor.n_contacts = 2;
        for (int j = 0; j < 3; ++j) {
            m.u.sensor.position[j] = 0.125f * (float)(j + 1);
            m.u.sensor.velocity[j] = -0.5f * (float)j;
            m.u.sensor.effort[j] = 3.0f + (float)j;
        }
        m.u.sensor.gyro[2] = 0.01f;
        m.u.sensor.accel[2] = 9.81f;
        m.u.sensor.contact[0] = 12.5f;
        m.u.sensor.contact[1] = 0.0f;
        break;
    case VBHIL_COMMAND:
        m.u.command.tick = 42;
        m.u.command.mode = VBHIL_TORQUE;
        m.u.command.n_joints = 3;
        m.u.command.value[0] = 1.0f;
        m.u.command.value[1] = -2.0f;
        m.u.command.value[2] = 0.0f;
        break;
    case VBHIL_STOP: m.u.code = 3; break;
    case VBHIL_FAULT: m.u.code = 1; break;
    case VBHIL_HEARTBEAT: m.u.uptime_ms = 123456; break;
    }
    return m;
}

static void hex(const uint8_t *p, int n) {
    for (int i = 0; i < n; ++i) printf("%02x", p[i]);
    printf("\n");
}

static void test_crc_cobs(void) {
    CHECK(vbhil_crc32c((const uint8_t *)"123456789", 9) == 0xE3069283u);
    const uint8_t in[] = {0x11, 0x00, 0x00, 0x22, 0x00};
    uint8_t enc[16], dec[16];
    size_t n = vbhil_cobs_encode(in, sizeof in, enc);
    const uint8_t want[] = {0x02, 0x11, 0x01, 0x02, 0x22, 0x01};
    CHECK(n == sizeof want && !memcmp(enc, want, n));
    CHECK(vbhil_cobs_decode(enc, n, dec, sizeof dec) == (int)sizeof in && !memcmp(dec, in, sizeof in));
    uint8_t big[600], benc[700], bdec[700];
    for (int i = 0; i < 600; ++i) big[i] = (uint8_t)(i % 255 + 1);
    size_t bn = vbhil_cobs_encode(big, sizeof big, benc);
    for (size_t i = 0; i < bn; ++i) CHECK(benc[i] != 0);
    CHECK(vbhil_cobs_decode(benc, bn, bdec, sizeof bdec) == 600 && !memcmp(bdec, big, 600));
}

static void test_roundtrip_and_corruption(void) {
    const uint8_t types[] = {VBHIL_HELLO, VBHIL_CONFIG, VBHIL_READY, VBHIL_SENSOR,
                             VBHIL_COMMAND, VBHIL_STOP, VBHIL_FAULT, VBHIL_HEARTBEAT};
    for (size_t t = 0; t < sizeof types; ++t) {
        vbhil_message m = sample(types[t]), back;
        uint8_t frame[VBHIL_FRAME_MAX];
        int n = vbhil_encode(&m, frame, sizeof frame);
        CHECK(n > 0 && frame[n - 1] == 0);
        for (int i = 0; i < n - 1; ++i) CHECK(frame[i] != 0);
        CHECK(vbhil_decode(frame, (size_t)n - 1, &back) == VBHIL_OK);
        CHECK(back.type == m.type && back.session == m.session && back.seq == m.seq);
        uint8_t again[VBHIL_FRAME_MAX];
        CHECK(vbhil_encode(&back, again, sizeof again) == n && !memcmp(again, frame, (size_t)n));
        /* every single-bit flip of the frame must be rejected */
        for (int i = 0; i < n - 1; ++i) {
            for (int b = 0; b < 8; ++b) {
                uint8_t bad[VBHIL_FRAME_MAX];
                memcpy(bad, frame, (size_t)n);
                bad[i] ^= (uint8_t)(1u << b);
                vbhil_message junk;
                CHECK(vbhil_decode(bad, (size_t)n - 1, &junk) != VBHIL_OK);
            }
        }
        /* truncation is rejected */
        vbhil_message junk;
        CHECK(vbhil_decode(frame, (size_t)n - 3, &junk) != VBHIL_OK);
    }
    vbhil_message m = sample(VBHIL_COMMAND);
    uint8_t frame[VBHIL_FRAME_MAX];
    m.u.command.n_joints = 0;
    CHECK(vbhil_encode(&m, frame, sizeof frame) == VBHIL_E_RANGE);
    m = sample(VBHIL_COMMAND);
    CHECK(vbhil_encode(&m, frame, 10) == VBHIL_E_OVERFLOW);
}

static void test_stream(void) {
    vbhil_rx rx;
    vbhil_rx_init(&rx);
    vbhil_message a = sample(VBHIL_SENSOR), b = sample(VBHIL_HEARTBEAT), out;
    uint8_t fa[VBHIL_FRAME_MAX], fb[VBHIL_FRAME_MAX];
    int na = vbhil_encode(&a, fa, sizeof fa), nb = vbhil_encode(&b, fb, sizeof fb);
    int got = 0, errors = 0;
    const uint8_t noise[] = {0x13, 0x37, 0x00};
    for (size_t i = 0; i < sizeof noise; ++i) errors += vbhil_rx_push(&rx, noise[i], &out) < 0;
    for (int i = 0; i < na; ++i)
        if (vbhil_rx_push(&rx, fa[i], &out) == 1) got += out.type == VBHIL_SENSOR && out.u.sensor.tick == 42;
    for (int i = 0; i < nb; ++i)
        if (vbhil_rx_push(&rx, fb[i], &out) == 1) got += out.type == VBHIL_HEARTBEAT;
    CHECK(got == 2 && errors == 1);
    for (int i = 0; i < VBHIL_FRAME_MAX + 5; ++i) vbhil_rx_push(&rx, 0x55, &out);
    CHECK(vbhil_rx_push(&rx, 0, &out) == VBHIL_E_OVERFLOW);
    for (int i = 0; i < na; ++i)
        if (vbhil_rx_push(&rx, fa[i], &out) == 1) got += 1;
    CHECK(got == 3);
}

typedef struct {
    uint8_t buf[VBHIL_FRAME_MAX];
    int n;
} frame_t;

static int feed(vbhil_device *d, const vbhil_message *m, vbhil_message *reply) {
    uint8_t f[VBHIL_FRAME_MAX];
    int n = vbhil_encode(m, f, sizeof f), r = 0;
    for (int i = 0; i < n; ++i) {
        int k = vbhil_device_push(d, f[i]);
        if (k > 0) r = vbhil_decode(d->out, (size_t)k - 1, reply) == VBHIL_OK ? 1 : -1;
    }
    return r;
}

static void test_device(void) {
    static vbhil_device d;
    static vbhil_demo demo;
    vbhil_demo_init(&demo);
    vbhil_device_init(&d, "unit", 0x010000, VBHIL_CAP_POSITION | VBHIL_CAP_TORQUE, vbhil_demo_control, &demo);
    vbhil_message hello, reply;
    int n = vbhil_device_hello(&d);
    CHECK(vbhil_decode(d.out, (size_t)n - 1, &hello) == VBHIL_OK && hello.type == VBHIL_HELLO);
    CHECK(!strcmp(hello.u.hello.board, "unit") && hello.u.hello.caps == 5);

    vbhil_message s = sample(VBHIL_SENSOR);
    CHECK(feed(&d, &s, &reply) == 1 && reply.type == VBHIL_FAULT && reply.u.code == VBHIL_FAULT_NOT_CONFIGURED);

    vbhil_message c = sample(VBHIL_CONFIG);
    c.u.config.mode = VBHIL_VELOCITY; /* not in caps */
    CHECK(feed(&d, &c, &reply) == 1 && reply.type == VBHIL_FAULT && reply.u.code == VBHIL_FAULT_UNSUPPORTED_MODE);
    c = sample(VBHIL_CONFIG);
    c.u.config.max[1] = c.u.config.min[1]; /* empty range */
    CHECK(feed(&d, &c, &reply) == 1 && reply.u.code == VBHIL_FAULT_BAD_CONFIG);
    c = sample(VBHIL_CONFIG);
    CHECK(feed(&d, &c, &reply) == 1 && reply.type == VBHIL_READY && reply.u.ready.n_joints == 3);

    for (uint32_t k = 0; k < 500; ++k) {
        s.u.sensor.tick = k;
        CHECK(feed(&d, &s, &reply) == 1 && reply.type == VBHIL_COMMAND && reply.u.command.tick == k);
        for (int j = 0; j < 3; ++j) CHECK(fabsf(reply.u.command.value[j]) <= c.u.config.max_effort[j]);
    }
    /* far from the reference the PD torque saturates at the effort limit */
    s.u.sensor.position[0] = -100.0f;
    CHECK(feed(&d, &s, &reply) == 1 && reply.u.command.value[0] == c.u.config.max_effort[0]);
    /* a foreign session is ignored */
    vbhil_message other = s;
    other.session ^= 1u;
    CHECK(feed(&d, &other, &reply) == 0);
    /* STOP latches until a new CONFIG */
    vbhil_message stop = sample(VBHIL_STOP);
    CHECK(feed(&d, &stop, &reply) == 0);
    CHECK(feed(&d, &s, &reply) == 0);
    CHECK(feed(&d, &c, &reply) == 1 && reply.type == VBHIL_READY);
    s.u.sensor.tick = 0;
    CHECK(feed(&d, &s, &reply) == 1 && reply.type == VBHIL_COMMAND);
    s.u.sensor.flags = VBHIL_SENSOR_STOPPED;
    CHECK(feed(&d, &s, &reply) == 0);
    /* position mode clamps into the joint range */
    c.u.config.mode = VBHIL_POSITION;
    CHECK(feed(&d, &c, &reply) == 1 && reply.type == VBHIL_READY);
    s.u.sensor.flags = 0;
    s.u.sensor.position[0] = 50.0f;
    s.u.sensor.tick = 0;
    CHECK(feed(&d, &s, &reply) == 1 && reply.u.command.value[0] == c.u.config.max[0]);
}

static void app_config(vbhil_config *c, uint8_t n, uint8_t mode, float lim, float vmax) {
    memset(c, 0, sizeof *c);
    c->n_joints = n;
    c->mode = mode;
    c->period_us = 10000;
    for (unsigned j = 0; j < n; ++j) {
        c->min[j] = -lim;
        c->max[j] = lim;
        c->max_velocity[j] = vmax;
        c->max_effort[j] = 10.0f;
    }
}

static void test_apps(void) {
    CHECK(vbhil_app_from_name("crawl") == VBHIL_APP_CRAWL && vbhil_app_from_name("nope") == -1);
    CHECK(!strcmp(vbhil_app_name(VBHIL_APP_SWEEP), "sweep"));
    static vbhil_app app;
    vbhil_config cfg;
    vbhil_sensor s;
    vbhil_command cmd;
    memset(&s, 0, sizeof s);
    memset(&cmd, 0, sizeof cmd);

    /* crawl: 12 joints, position; stands up to (0, -0.6, 1.2) and then moves the legs */
    app_config(&cfg, 12, VBHIL_POSITION, 1.5f, 0.8f);
    vbhil_app_init(&app, VBHIL_APP_CRAWL);
    float lo = 9.0f, hi = -9.0f;
    for (uint32_t k = 0; k < 1000; ++k) {
        s.tick = k;
        vbhil_app_control(&app, &cfg, &s, &cmd);
        for (unsigned j = 0; j < 12; ++j) CHECK(isfinite(cmd.value[j]) && fabsf(cmd.value[j]) < 1.5f);
        if (k == 340) CHECK(fabsf(cmd.value[1] + 0.6f) < 1e-3f && fabsf(cmd.value[2] - 1.2f) < 1e-3f);
        if (k > 400) {
            if (cmd.value[1] < lo) lo = cmd.value[1];
            if (cmd.value[1] > hi) hi = cmd.value[1];
        }
    }
    CHECK(hi - lo > 0.3f);

    /* a controller that does not fit the CONFIG holds the start pose */
    app_config(&cfg, 6, VBHIL_POSITION, 3.0f, 1.0f);
    vbhil_app_init(&app, VBHIL_APP_CRAWL);
    s.tick = 0;
    s.position[3] = 0.25f;
    vbhil_app_control(&app, &cfg, &s, &cmd);
    CHECK(cmd.value[3] == 0.25f);
    s.position[3] = 0.0f;

    /* drive: straight, then a gyro-closed 90 degree left turn */
    app_config(&cfg, 2, VBHIL_VELOCITY, 100.0f, 2.0f);
    vbhil_app_init(&app, VBHIL_APP_DRIVE);
    int turned = 0;
    for (uint32_t k = 0; k < 1200; ++k) {
        s.tick = k;
        vbhil_app_control(&app, &cfg, &s, &cmd);
        if (k == 150) CHECK(cmd.value[0] > 1.5f && cmd.value[1] > 1.5f);
        s.gyro[2] = 0.21f * (cmd.value[1] - cmd.value[0]); /* ideal unicycle: r / track */
        if (app.seg == 2 && !turned) {
            turned = 1;
            CHECK(fabsf(app.yaw - 1.5708f) < 0.05f);
        }
    }
    CHECK(turned);
    s.gyro[2] = 0.0f;

    /* sweep: reaches its first waypoint, ends at home */
    app_config(&cfg, 6, VBHIL_POSITION, 3.0f, 1.0f);
    vbhil_app_init(&app, VBHIL_APP_SWEEP);
    float first = 0.0f;
    for (uint32_t k = 0; k < 2000; ++k) {
        s.tick = k;
        vbhil_app_control(&app, &cfg, &s, &cmd);
        if (app.wp == 1 && first == 0.0f) first = cmd.value[0];
    }
    CHECK(fabsf(first + 0.70f) < 1e-3f);
    for (unsigned j = 0; j < 6; ++j) CHECK(fabsf(cmd.value[j]) < 1e-4f);

    /* walk4 (Go2): stands at (0, 0.9, -1.8), then diagonal pairs swing together */
    CHECK(vbhil_app_from_name("walk4") == VBHIL_APP_WALK4 && vbhil_app_from_name("push") == VBHIL_APP_PUSH);
    app_config(&cfg, 12, VBHIL_POSITION, 3.0f, 30.0f);
    vbhil_app_init(&app, VBHIL_APP_WALK4);
    float apart = 0.0f;
    for (uint32_t k = 0; k < 400; ++k) {
        s.tick = k;
        vbhil_app_control(&app, &cfg, &s, &cmd);
        if (k == 140) CHECK(fabsf(cmd.value[1] - 0.9f) < 1e-3f && fabsf(cmd.value[2] + 1.8f) < 1e-3f);
        if (k > 160) { /* fl and rr in step, fl and fr out of phase */
            CHECK(fabsf(cmd.value[1] - cmd.value[10]) < 1e-5f && fabsf(cmd.value[2] - cmd.value[11]) < 1e-5f);
            if (fabsf(cmd.value[1] - cmd.value[4]) > apart) apart = fabsf(cmd.value[1] - cmd.value[4]);
        }
    }
    CHECK(apart > 0.25f);

    /* pick (Panda): grips with the 8th joint and finishes open at home */
    app_config(&cfg, 8, VBHIL_POSITION, 3.0f, 2.0f);
    cfg.min[7] = 0.0f;
    cfg.max[7] = 0.04f;
    cfg.max_velocity[7] = 0.1f;
    vbhil_app_init(&app, VBHIL_APP_PICK);
    int gripped = 0;
    for (uint32_t k = 0; k < 6000; ++k) {
        s.tick = k;
        vbhil_app_control(&app, &cfg, &s, &cmd);
        if (app.wp == 3 && cmd.value[7] == 0.0f) gripped = 1;
    }
    CHECK(gripped && app.wp == 8);
    CHECK(fabsf(cmd.value[3] + 1.5708f) < 1e-3f && fabsf(cmd.value[7] - 0.04f) < 1e-4f);

    /* balance (H1): torque mode; holds the start pose with joint PD, leans the ankles into a tilt */
    app_config(&cfg, 19, VBHIL_TORQUE, 3.0f, 10.0f);
    cfg.period_us = 4000;
    memset(&s, 0, sizeof s);
    s.accel[2] = 9.81f;
    vbhil_app_init(&app, VBHIL_APP_BALANCE);
    s.tick = 0;
    vbhil_app_control(&app, &cfg, &s, &cmd);
    for (unsigned j = 0; j < 19; ++j) CHECK(cmd.value[j] == 0.0f); /* on target, upright, still */
    s.accel[0] = -0.5f;                                        /* leaning forward */
    for (uint32_t k = 1; k < 200; ++k) {
        s.tick = k;
        vbhil_app_control(&app, &cfg, &s, &cmd);
    }
    CHECK(app.pitch > 0.02f && cmd.value[4] > 0.0f && cmd.value[9] > 0.0f);
    s.position[3] = 0.1f;                                      /* knee off target: PD pulls it back */
    s.tick = 200;
    vbhil_app_control(&app, &cfg, &s, &cmd);
    CHECK(cmd.value[3] < -50.0f);
    app_config(&cfg, 19, VBHIL_POSITION, 3.0f, 10.0f);         /* needs torque mode: holds still */
    vbhil_app_init(&app, VBHIL_APP_BALANCE);
    s.tick = 0;
    vbhil_app_control(&app, &cfg, &s, &cmd);
    CHECK(cmd.value[3] == 0.1f);
}

int main(int argc, char **argv) {
    if (argc > 1 && !strcmp(argv[1], "--vectors")) {
        const uint8_t types[] = {VBHIL_HELLO, VBHIL_CONFIG, VBHIL_READY, VBHIL_SENSOR,
                                 VBHIL_COMMAND, VBHIL_STOP, VBHIL_FAULT, VBHIL_HEARTBEAT};
        for (size_t t = 0; t < sizeof types; ++t) {
            vbhil_message m = sample(types[t]);
            uint8_t frame[VBHIL_FRAME_MAX];
            int n = vbhil_encode(&m, frame, sizeof frame);
            printf("%u ", types[t]);
            hex(frame, n);
        }
        return 0;
    }
    test_crc_cobs();
    test_roundtrip_and_corruption();
    test_stream();
    test_device();
    test_apps();
    if (failures) {
        fprintf(stderr, "%d check(s) failed\n", failures);
        return 1;
    }
    printf("vbhil: all C tests passed (frame max %d bytes)\n", (int)VBHIL_FRAME_MAX);
    return 0;
}
