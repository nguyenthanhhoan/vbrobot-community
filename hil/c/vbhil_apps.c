/*
 * vbhil_apps -- sample robot controllers for the HIL firmware (C99).
 * See vbhil_apps.h. SPDX-License-Identifier: Apache-2.0
 */
#include "vbhil_apps.h"

#include <math.h>
#include <string.h>

static const char *const NAMES[VBHIL_APP_COUNT] = {"sine", "crawl", "drive", "sweep",
                                                   "walk4", "balance", "pick", "push"};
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

/* ---- crawl / walk4: quadruped gait, position mode ------------------------ */
#if VBHIL_MAX_JOINTS >= 12
#define HAVE_GAIT 1
typedef struct {
    float period;   /* s per gait cycle                           */
    float stride;   /* thigh swing amplitude, rad                 */
    float lift;     /* extra knee flexion in swing, rad           */
    float sway;     /* hip abduction moving the body sideways     */
    float duty;     /* fraction of the cycle a leg is in the air  */
    float stand_s;  /* stand-up ramp, s                           */
    float start_s;  /* the gait starts, s                         */
    float stand[3]; /* hip, thigh, knee standing pose             */
    float order[4]; /* phase of the legs fl, fr, rl, rr            */
    float thigh;    /* joint sign conventions of the robot        */
    float knee;
} quad_gait;

/* generic quadruped model: statically stable crawl, rl -> fl -> rr -> fr */
static const quad_gait CRAWL = {3.0f, 0.20f, 0.25f, 0.04f, 0.25f, 3.0f, 3.5f, {0.0f, -0.6f, 1.2f},
                                {0.25f, 0.75f, 0.0f, 0.5f}, 1.0f, 1.0f};
/* Unitree Go2: trot, diagonal leg pairs swing together */
static const quad_gait WALK4 = {0.4f, 0.15f, 0.30f, 0.0f, 0.5f, 1.0f, 1.5f, {0.0f, 0.9f, -1.8f},
                                {0.0f, 0.5f, 0.5f, 0.0f}, 1.0f, -1.0f};

static void gait(vbhil_app *a, const quad_gait *g, float t, vbhil_command *cmd) {
    float ramp = smooth(t / g->stand_s);
    float tg = t - g->start_s;
    float side = 0.0f;
    if (tg > 0.0f) {
        float ph = fmodf(tg / g->period, 1.0f);
        side = sinf(2.0f * PI_F * (ph - 0.125f));
    }
    for (int leg = 0; leg < 4; ++leg) {
        float th = 0.0f, lift = 0.0f;
        if (tg > 0.0f) {
            float p = fmodf(tg / g->period - g->order[leg] + 1.0f, 1.0f);
            if (p < g->duty) { /* swing forward with the foot lifted */
                th = g->stride - 2.0f * g->stride * smooth(p / g->duty);
                lift = g->lift * sinf(PI_F * p / g->duty);
            } else {           /* stance: push the body forward */
                th = -g->stride + 2.0f * g->stride * (p - g->duty) / (1.0f - g->duty);
            }
        }
        for (int k = 0; k < 3; ++k) {
            int j = leg * 3 + k;
            float base = a->q0[j] + ramp * (g->stand[k] - a->q0[j]);
            cmd->value[j] = base + (k == 0 ? g->sway * side : (k == 1 ? g->thigh * th : g->knee * lift));
        }
    }
}
#else /* boards built for fewer joints (e.g. Arduino Uno) leave the legged robots out */
#define HAVE_GAIT 0
#endif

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

/* ---- sweep / pick / push: joint waypoint player, position mode ------------ */
#define SWEEP_WP 6
static const float SWEEP[SWEEP_WP][6] = {
    {-0.70f, 0.80f, 1.20f, 0.0f, 0.60f, 0.0f}, /* above the start of the sweep */
    {-0.70f, 0.90f, 1.45f, 0.0f, 0.60f, 0.0f}, /* flange down near the floor   */
    {0.50f, 0.90f, 1.45f, 0.0f, 0.60f, 0.0f},  /* sweep across, pushing the object */
    {0.50f, 0.60f, 1.00f, 0.0f, 0.60f, 0.0f},  /* lift clear                   */
    {0.00f, 0.00f, 0.00f, 0.0f, 0.00f, 0.0f},  /* home                         */
    {0.00f, 0.00f, 0.00f, 0.0f, 0.00f, 0.0f},  /* hold                         */
};

/* Franka Panda: 7 arm joints + gripper (finger opening, m); inverse kinematics solved offline */
#if VBHIL_MAX_JOINTS >= 8
#define HAVE_PICK 1
#define PICK_WP 9
static const float PICK[PICK_WP][8] = {
    {-0.1838f, 0.2697f, -0.1705f, -2.0676f, 0.0625f, 2.3326f, -1.1767f, 0.04f},  /* above the cube, open */
    {-0.2237f, 0.6270f, -0.1156f, -2.0520f, 0.1498f, 2.6713f, -1.2365f, 0.04f},  /* fingers around it    */
    {-0.2237f, 0.6270f, -0.1156f, -2.0520f, 0.1498f, 2.6713f, -1.2365f, 0.0f},   /* grip                 */
    {-0.1700f, 0.2393f, -0.1855f, -2.0540f, 0.0581f, 2.2885f, -1.1738f, 0.0f},   /* lift                 */
    {0.2651f, 0.2359f, 0.0867f, -2.0542f, -0.0269f, 2.2891f, -0.4182f, 0.0f},    /* above the target     */
    {0.2852f, 0.6116f, 0.0589f, -2.0573f, -0.0741f, 2.6670f, -0.3859f, 0.0f},    /* lower                */
    {0.2852f, 0.6116f, 0.0589f, -2.0573f, -0.0741f, 2.6670f, -0.3859f, 0.04f},   /* release              */
    {0.2611f, 0.2673f, 0.0906f, -2.0678f, -0.0330f, 2.3337f, -0.4140f, 0.04f},   /* clear                */
    {0.0f, 0.0f, 0.0f, -1.5708f, 0.0f, 1.5708f, -0.7853f, 0.04f},                 /* home                 */
};
#else
#define HAVE_PICK 0
#endif

/* UR5e: flange pointing down, pushes a box along the floor */
#define PUSH_WP 8
static const float PUSH[PUSH_WP][6] = {
    {-1.1069f, -1.1177f, 1.6385f, -2.0917f, -1.5708f, 0.4639f},  /* above the start          */
    {-1.1069f, -0.8185f, 1.7442f, -2.4965f, -1.5708f, 0.4639f},  /* flange down behind the box */
    {-1.2791f, -0.9051f, 1.9410f, -2.6067f, -1.5708f, 0.2917f},  /* push 1/4                 */
    {-1.4800f, -0.9644f, 2.0808f, -2.6872f, -1.5708f, 0.0908f},  /* push 2/4                 */
    {-1.7002f, -0.9961f, 2.1583f, -2.7330f, -1.5708f, -0.1294f}, /* push 3/4                 */
    {-1.9210f, -0.9999f, 2.1678f, -2.7387f, -1.5708f, -0.3502f}, /* push 4/4                 */
    {-1.9211f, -1.4802f, 1.9755f, -2.0661f, -1.5708f, -0.3503f}, /* lift                     */
    {-1.5708f, -1.5708f, 1.5708f, -1.5708f, -1.5708f, 0.0f},     /* home                     */
};

typedef struct {
    const float *table; /* rows x cols */
    int rows, cols;
    float speed;        /* fraction of the joint speed limit (smoothstep peaks at 1.5x) */
} waypoints;

static void wp_start(vbhil_app *a, const vbhil_config *cfg, const waypoints *w, const float *from, float t) {
    float dur = 1.0f;
    const float *to = w->table + a->wp * w->cols;
    for (int j = 0; j < w->cols; ++j) {
        a->wp_from[j] = from[j];
        float v = w->speed * cfg->max_velocity[j];
        float d = v > 0.0f ? fabsf(to[j] - from[j]) / v : 0.0f;
        if (d > dur) dur = d;
    }
    a->wp_t0 = t;
    a->wp_dur = dur;
}

static void wp_play(vbhil_app *a, const vbhil_config *cfg, const waypoints *w, float t, vbhil_command *cmd) {
    if (t == 0.0f || a->wp_dur == 0.0f) wp_start(a, cfg, w, a->q0, t);
    const float *to = w->table + a->wp * w->cols;
    float s = smooth((t - a->wp_t0) / a->wp_dur);
    for (int j = 0; j < w->cols; ++j) cmd->value[j] = a->wp_from[j] + s * (to[j] - a->wp_from[j]);
    if (t - a->wp_t0 >= a->wp_dur + 0.3f && a->wp < w->rows - 1) {
        a->wp++;
        wp_start(a, cfg, w, to, t);
    }
}

static const waypoints SWEEP_PATH = {&SWEEP[0][0], SWEEP_WP, 6, 0.5f};
#if HAVE_PICK
static const waypoints PICK_PATH = {&PICK[0][0], PICK_WP, 8, 0.25f};
#endif
static const waypoints PUSH_PATH = {&PUSH[0][0], PUSH_WP, 6, 0.25f};

/* ---- balance: Unitree H1 (19 joints), torque mode ------------------------- */
#if VBHIL_MAX_JOINTS >= 19
/* joints: hip yaw, roll, pitch, knee, ankle (left, right), torso,
 *         shoulder pitch, roll, yaw, elbow (left, right)                      */
static const float BAL_KP[19] = {400, 400, 400, 600, 400, 400, 400, 400, 600, 400, 300,
                                 100, 100, 50, 50, 100, 100, 50, 50}; /* N m / rad   */
static const float BAL_KD[19] = {10, 10, 10, 12, 10, 10, 10, 10, 12, 10, 6,
                                 2, 2, 1, 1, 2, 2, 1, 1};             /* N m s / rad */
#define BAL_KA 0.5f        /* ankle pitch per rad of forward lean     */
#define BAL_KDA 0.04f      /*             per rad/s                   */
#define BAL_KR 0.5f        /* hip roll per rad of sideways lean       */
#define BAL_KDR 0.04f
#define BAL_SQUAT_T0 4.0f  /* squat: start, duration, depth (rad)     */
#define BAL_SQUAT_S 6.0f
#define BAL_SQUAT_DEPTH 0.30f
#define BAL_WAVE_T0 3.0f   /* right arm out, elbow waves              */
#define BAL_WAVE_HZ 0.6f
#define BAL_WAVE_ARM (-1.2f)

static void balance(vbhil_app *a, const vbhil_config *cfg, float t, float dt, const vbhil_sensor *s,
                    vbhil_command *cmd) {
    float ax = s->accel[0], ay = s->accel[1], az = s->accel[2];
    if (ax * ax + ay * ay + az * az > 25.0f) { /* the accelerometer sees gravity: complementary filter */
        a->pitch = 0.98f * (a->pitch + s->gyro[1] * dt) + 0.02f * atan2f(-ax, az);
        a->roll = 0.98f * (a->roll + s->gyro[0] * dt) + 0.02f * atan2f(ay, az);
    }
    float q[19];
    for (int j = 0; j < 19; ++j) q[j] = a->q0[j];
    float u = (t - BAL_SQUAT_T0) / BAL_SQUAT_S;
    float sq = (u > 0.0f && u < 1.0f) ? sinf(PI_F * u) : 0.0f;
    float depth = BAL_SQUAT_DEPTH * sq * sq;
    static const int legs[2][3] = {{2, 3, 4}, {7, 8, 9}};
    for (int l = 0; l < 2; ++l) { /* feet flat, torso upright */
        q[legs[l][0]] -= depth;
        q[legs[l][1]] += 2.0f * depth;
        q[legs[l][2]] += -depth + BAL_KA * a->pitch + BAL_KDA * s->gyro[1];
    }
    q[1] += BAL_KR * a->roll + BAL_KDR * s->gyro[0];
    q[6] += BAL_KR * a->roll + BAL_KDR * s->gyro[0];
    float w = smooth((t - BAL_WAVE_T0) / 1.0f);
    float tw = t > BAL_WAVE_T0 ? t - BAL_WAVE_T0 : 0.0f;
    q[16] += w * BAL_WAVE_ARM;
    q[18] += w * 0.5f * (1.0f - cosf(2.0f * PI_F * BAL_WAVE_HZ * tw));
    for (int j = 0; j < 19; ++j) { /* joint PD, as the robot's motor drivers run it */
        float qt = clampf(q[j], cfg->min[j], cfg->max[j]);
        cmd->value[j] = BAL_KP[j] * (qt - s->position[j]) - BAL_KD[j] * s->velocity[j];
    }
}
#define HAVE_BALANCE 1
#else /* a board built for fewer joints (e.g. Arduino Uno) cannot run the humanoid */
#define HAVE_BALANCE 0
#endif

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
        a->fits = (HAVE_GAIT && id == VBHIL_APP_CRAWL && cfg->n_joints == 12 && cfg->mode == VBHIL_POSITION) ||
                  (id == VBHIL_APP_DRIVE && cfg->n_joints == 2 && cfg->mode == VBHIL_VELOCITY) ||
                  (id == VBHIL_APP_SWEEP && cfg->n_joints == 6 && cfg->mode == VBHIL_POSITION) ||
                  (HAVE_GAIT && id == VBHIL_APP_WALK4 && cfg->n_joints == 12 && cfg->mode == VBHIL_POSITION) ||
                  (HAVE_BALANCE && id == VBHIL_APP_BALANCE && cfg->n_joints == 19 && cfg->mode == VBHIL_TORQUE) ||
                  (HAVE_PICK && id == VBHIL_APP_PICK && cfg->n_joints == 8 && cfg->mode == VBHIL_POSITION) ||
                  (id == VBHIL_APP_PUSH && cfg->n_joints == 6 && cfg->mode == VBHIL_POSITION);
    }
    float dt = (float)cfg->period_us * 1e-6f;
    float t = (float)(s->tick - a->tick0) * dt;
    if (!a->fits) { /* hold still */
        for (unsigned j = 0; j < cfg->n_joints; ++j) cmd->value[j] = cfg->mode == VBHIL_POSITION ? a->q0[j] : 0.0f;
        return;
    }
    switch (a->id) {
#if HAVE_GAIT
    case VBHIL_APP_CRAWL: gait(a, &CRAWL, t, cmd); break;
    case VBHIL_APP_WALK4: gait(a, &WALK4, t, cmd); break;
#endif
    case VBHIL_APP_DRIVE: drive(a, t, dt, s, cmd); break;
    case VBHIL_APP_SWEEP: wp_play(a, cfg, &SWEEP_PATH, t, cmd); break;
#if HAVE_PICK
    case VBHIL_APP_PICK: wp_play(a, cfg, &PICK_PATH, t, cmd); break;
#endif
    case VBHIL_APP_PUSH: wp_play(a, cfg, &PUSH_PATH, t, cmd); break;
#if HAVE_BALANCE
    case VBHIL_APP_BALANCE: balance(a, cfg, t, dt, s, cmd); break;
#endif
    default: break;
    }
}
