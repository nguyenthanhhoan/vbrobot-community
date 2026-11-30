/*
 * vbhil_apps -- sample robot controllers for the HIL firmware (C99).
 * See vbhil_apps.h. SPDX-License-Identifier: Apache-2.0
 */
#include "vbhil_apps.h"

#include <math.h>
#include <string.h>

static const char *const NAMES[VBHIL_APP_COUNT] = {"sine", "crawl", "drive", "sweep"};
static const float PI_F = 3.14159265359f;

int vbhil_app_from_name(const char *name) {
    for (int i = 0; i < VBHIL_APP_COUNT; ++i)
        if (name && !strcmp(name, NAMES[i])) return i;
    return -1;
}

const char *vbhil_app_name(int id) { return id >= 0 && id < VBHIL_APP_COUNT ? NAMES[id] : "?"; }

void vbhil_app_init(vbhil_app *app, int id) {
    memset(app, 0, sizeof *app);
    app->id = (id >= 0 && id < VBHIL_APP_COUNT) ? id : VBHIL_APP_SINE;
    vbhil_demo_init(&app->sine);
}

static float clampf(float x, float lo, float hi) { return x < lo ? lo : (x > hi ? hi : x); }
static float smooth(float s) {
    s = clampf(s, 0.0f, 1.0f);
    return s * s * (3.0f - 2.0f * s);
}

/* ---- crawl: quadruped, position mode ------------------------------------- */
#define CRAWL_PERIOD 3.0f  /* s per gait cycle                      */
#define CRAWL_STRIDE 0.20f /* thigh swing amplitude, rad             */
#define CRAWL_LIFT 0.25f   /* extra knee flexion in swing, rad       */
#define CRAWL_SWAY 0.04f   /* hip abduction moving the body sideways  */
#define CRAWL_DUTY 0.25f   /* fraction of the cycle a leg is in the air */
#define CRAWL_STAND_S 3.0f /* stand-up ramp                          */
#define CRAWL_START_S 3.5f /* walking starts                         */

static void crawl(vbhil_app *a, float t, vbhil_command *cmd) {
    static const float stand[3] = {0.0f, -0.6f, 1.2f};  /* hip, thigh, knee */
    static const float order[4] = {0.25f, 0.75f, 0.0f, 0.5f}; /* fl, fr, rl, rr: rl -> fl -> rr -> fr */
    float ramp = smooth(t / CRAWL_STAND_S);
    float tg = t - CRAWL_START_S;
    float side = 0.0f;
    if (tg > 0.0f) {
        float ph = fmodf(tg / CRAWL_PERIOD, 1.0f);
        side = sinf(2.0f * PI_F * (ph - 0.125f));
    }
    for (int leg = 0; leg < 4; ++leg) {
        float th = 0.0f, lift = 0.0f;
        if (tg > 0.0f) {
            float p = fmodf(tg / CRAWL_PERIOD - order[leg] + 1.0f, 1.0f);
            if (p < CRAWL_DUTY) { /* swing forward with the foot lifted */
                th = CRAWL_STRIDE - 2.0f * CRAWL_STRIDE * smooth(p / CRAWL_DUTY);
                lift = CRAWL_LIFT * sinf(PI_F * p / CRAWL_DUTY);
            } else {              /* stance: push the body forward */
                th = -CRAWL_STRIDE + 2.0f * CRAWL_STRIDE * (p - CRAWL_DUTY) / (1.0f - CRAWL_DUTY);
            }
        }
        for (int k = 0; k < 3; ++k) {
            int j = leg * 3 + k;
            float base = a->q0[j] + ramp * (stand[k] - a->q0[j]);
            cmd->value[j] = base + (k == 0 ? CRAWL_SWAY * side : (k == 1 ? th : lift));
        }
    }
}

/* ---- drive: differential base, velocity mode, gyro heading loop ---------- */
#define DRIVE_SPEED 1.6f   /* wheel rad/s on the straights  */
#define DRIVE_SIDE_S 3.0f  /* seconds per side              */
#define DRIVE_TURN_MAX 1.6f /* wheel rad/s while turning on the spot */
#define DRIVE_TURN_MIN 0.9f /* wheels scrub when turning: keep above the friction dead band */

static void drive(vbhil_app *a, float t, float dt, const vbhil_sensor *s, vbhil_command *cmd) {
    a->yaw += s->gyro[2] * dt; /* integrate the IMU yaw rate */
    float left = 0.0f, right = 0.0f;
    float ts = t - a->seg_t0;
    if (a->seg < 8) {
        if ((a->seg & 1u) == 0) { /* straight side, P-correction on heading */
            float v = DRIVE_SPEED * smooth(ts / 0.5f) * smooth((DRIVE_SIDE_S - ts) / 0.5f);
            float dv = 2.0f * (a->yaw_goal - a->yaw);
            left = v - dv;
            right = v + dv;
            if (ts >= DRIVE_SIDE_S) {
                a->seg++;
                a->seg_t0 = t;
                a->yaw_goal += 0.5f * PI_F;
            }
        } else { /* turn 90 degrees left on the gyro */
            float err = a->yaw_goal - a->yaw;
            float w = clampf(4.0f * err, -DRIVE_TURN_MAX, DRIVE_TURN_MAX);
            if (fabsf(w) < DRIVE_TURN_MIN) w = err > 0 ? DRIVE_TURN_MIN : -DRIVE_TURN_MIN;
            left = -w;
            right = w;
            if (fabsf(err) < 0.03f && ts > 0.3f) {
                a->seg++;
                a->seg_t0 = t;
            }
        }
    }
    cmd->value[0] = left;
    cmd->value[1] = right;
}

/* ---- sweep: 6-axis arm, position mode ------------------------------------ */
#define SWEEP_WP 6
static const float SWEEP[SWEEP_WP][6] = {
    {-0.70f, 0.80f, 1.20f, 0.0f, 0.60f, 0.0f}, /* above the start of the sweep */
    {-0.70f, 0.90f, 1.45f, 0.0f, 0.60f, 0.0f}, /* flange down near the floor   */
    {0.50f, 0.90f, 1.45f, 0.0f, 0.60f, 0.0f},  /* sweep across, pushing the object */
    {0.50f, 0.60f, 1.00f, 0.0f, 0.60f, 0.0f},  /* lift clear                   */
    {0.00f, 0.00f, 0.00f, 0.0f, 0.00f, 0.0f},  /* home                         */
    {0.00f, 0.00f, 0.00f, 0.0f, 0.00f, 0.0f},  /* hold                         */
};

static void sweep_start(vbhil_app *a, const vbhil_config *cfg, const float *from, float t) {
    float dur = 1.0f;
    for (int j = 0; j < 6; ++j) {
        a->wp_from[j] = from[j];
        float v = 0.5f * cfg->max_velocity[j]; /* smoothstep peaks at 1.5x the mean speed */
        float d = v > 0.0f ? fabsf(SWEEP[a->wp][j] - from[j]) / v : 0.0f;
        if (d > dur) dur = d;
    }
    a->wp_t0 = t;
    a->wp_dur = dur;
}

static void sweep(vbhil_app *a, const vbhil_config *cfg, float t, vbhil_command *cmd) {
    if (t == 0.0f || a->wp_dur == 0.0f) sweep_start(a, cfg, a->q0, t);
    float s = smooth((t - a->wp_t0) / a->wp_dur);
    for (int j = 0; j < 6; ++j) cmd->value[j] = a->wp_from[j] + s * (SWEEP[a->wp][j] - a->wp_from[j]);
    if (t - a->wp_t0 >= a->wp_dur + 0.3f && a->wp < SWEEP_WP - 1) {
        a->wp++;
        sweep_start(a, cfg, SWEEP[a->wp - 1], t);
    }
}

/* ---- dispatch ------------------------------------------------------------- */
void vbhil_app_control(void *user, const vbhil_config *cfg, const vbhil_sensor *s, vbhil_command *cmd) {
    vbhil_app *a = (vbhil_app *)user;
    if (a->id == VBHIL_APP_SINE) {
        vbhil_demo_control(&a->sine, cfg, s, cmd);
        return;
    }
    if (!a->started || s->tick == 0) { /* a new run: remember the start pose */
        int id = a->id;
        vbhil_app_init(a, id);
        a->started = 1;
        a->tick0 = s->tick;
        for (unsigned j = 0; j < cfg->n_joints; ++j) a->q0[j] = s->position[j];
        a->fits = (id == VBHIL_APP_CRAWL && cfg->n_joints == 12 && cfg->mode == VBHIL_POSITION) ||
                  (id == VBHIL_APP_DRIVE && cfg->n_joints == 2 && cfg->mode == VBHIL_VELOCITY) ||
                  (id == VBHIL_APP_SWEEP && cfg->n_joints == 6 && cfg->mode == VBHIL_POSITION);
    }
    float dt = (float)cfg->period_us * 1e-6f;
    float t = (float)(s->tick - a->tick0) * dt;
    if (!a->fits) { /* hold still */
        for (unsigned j = 0; j < cfg->n_joints; ++j) cmd->value[j] = cfg->mode == VBHIL_POSITION ? a->q0[j] : 0.0f;
        return;
    }
    if (a->id == VBHIL_APP_CRAWL) crawl(a, t, cmd);
    else if (a->id == VBHIL_APP_DRIVE) drive(a, t, dt, s, cmd);
    else sweep(a, cfg, t, cmd);
}
