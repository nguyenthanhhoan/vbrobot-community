/*
 * vbhil -- VBrobot hardware-in-the-loop wire protocol, version 1 (C99).
 *
 * A frame on the wire is COBS(payload) followed by a single 0x00 delimiter.
 * payload = header (12 bytes) | body | CRC-32C (4 bytes, little-endian)
 * header  = 'V' 'B' | version (1) | type (1) | session (u32) | seq (u32)
 * All integers and IEEE-754 float32 values are little-endian.
 * See ../PROTOCOL.md for the message bodies and the lockstep rules.
 *
 * No dynamic allocation, no global state; safe on 8-bit AVR up to Linux SBCs.
 * Small MCUs reduce RAM by defining VBHIL_MAX_JOINTS / VBHIL_MAX_CONTACTS
 * before including this header (e.g. -DVBHIL_MAX_JOINTS=6).
 *
 * SPDX-License-Identifier: Apache-2.0
 */
#ifndef VBHIL_H
#define VBHIL_H

#include <stddef.h>
#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#ifndef VBHIL_MAX_JOINTS
#define VBHIL_MAX_JOINTS 64
#endif
#ifndef VBHIL_MAX_CONTACTS
#define VBHIL_MAX_CONTACTS 16
#endif

#define VBHIL_VERSION 1
#define VBHIL_HEADER_SIZE 12
#define VBHIL_CRC_SIZE 4
#define VBHIL_BOARD_SIZE 16

#define VBHIL_SENSOR_BODY_MAX (8 + 12 * VBHIL_MAX_JOINTS + 24 + 4 * VBHIL_MAX_CONTACTS)
#define VBHIL_CONFIG_BODY_MAX (8 + 16 * VBHIL_MAX_JOINTS)
#define VBHIL_BODY_MAX \
    (VBHIL_SENSOR_BODY_MAX > VBHIL_CONFIG_BODY_MAX ? VBHIL_SENSOR_BODY_MAX : VBHIL_CONFIG_BODY_MAX)
#define VBHIL_PAYLOAD_MAX (VBHIL_HEADER_SIZE + VBHIL_BODY_MAX + VBHIL_CRC_SIZE)
/* COBS adds one byte per 254 plus one; the trailing 0x00 delimiter adds one. */
#define VBHIL_FRAME_MAX (VBHIL_PAYLOAD_MAX + VBHIL_PAYLOAD_MAX / 254 + 2)

typedef enum {
    VBHIL_HELLO = 1,     /* device -> host: identity and capabilities        */
    VBHIL_CONFIG = 2,    /* host -> device: joints, mode, period, limits     */
    VBHIL_READY = 3,     /* device -> host: configuration accepted           */
    VBHIL_SENSOR = 4,    /* host -> device: simulated sensors for tick k     */
    VBHIL_COMMAND = 5,   /* device -> host: actuator command for tick k      */
    VBHIL_STOP = 6,      /* host -> device: latched stop, reason code        */
    VBHIL_FAULT = 7,     /* device -> host: device-side fault, code          */
    VBHIL_HEARTBEAT = 8  /* either way: liveness while idle                  */
} vbhil_type;

typedef enum { VBHIL_POSITION = 0, VBHIL_VELOCITY = 1, VBHIL_TORQUE = 2 } vbhil_mode;

#define VBHIL_CAP_POSITION 0x0001u
#define VBHIL_CAP_VELOCITY 0x0002u
#define VBHIL_CAP_TORQUE 0x0004u

#define VBHIL_SENSOR_STOPPED 0x01u /* host has latched STOP; command is ignored */

typedef enum {
    VBHIL_OK = 0,
    VBHIL_E_SHORT = -1,    /* payload shorter than header + CRC            */
    VBHIL_E_CRC = -2,      /* CRC-32C mismatch                             */
    VBHIL_E_MAGIC = -3,    /* not 'VB'                                     */
    VBHIL_E_VERSION = -4,  /* unsupported protocol version                 */
    VBHIL_E_TYPE = -5,     /* unknown message type                         */
    VBHIL_E_LENGTH = -6,   /* body length does not match its counts        */
    VBHIL_E_RANGE = -7,    /* count or enum field out of range             */
    VBHIL_E_COBS = -8,     /* malformed COBS encoding                      */
    VBHIL_E_OVERFLOW = -9  /* frame larger than VBHIL_FRAME_MAX            */
} vbhil_status;

typedef struct {
    uint8_t proto_version;
    uint8_t max_joints;
    uint16_t caps;
    uint32_t fw_version; /* (major << 16) | (minor << 8) | patch */
    char board[VBHIL_BOARD_SIZE]; /* NUL-padded board identifier */
} vbhil_hello;

typedef struct {
    uint8_t n_joints;
    uint8_t mode;
    uint8_t n_contacts;
    uint8_t flags;
    uint32_t period_us;
    float min[VBHIL_MAX_JOINTS];
    float max[VBHIL_MAX_JOINTS];
    float max_velocity[VBHIL_MAX_JOINTS];
    float max_effort[VBHIL_MAX_JOINTS];
} vbhil_config;

typedef struct {
    uint8_t n_joints;
    uint8_t mode;
} vbhil_ready;

typedef struct {
    uint32_t tick;
    uint8_t n_joints;
    uint8_t flags;
    uint8_t n_contacts;
    float position[VBHIL_MAX_JOINTS];
    float velocity[VBHIL_MAX_JOINTS];
    float effort[VBHIL_MAX_JOINTS];
    float gyro[3];  /* rad/s, body frame  */
    float accel[3]; /* m/s^2, body frame  */
    float contact[VBHIL_MAX_CONTACTS]; /* normal force, N */
} vbhil_sensor;

typedef struct {
    uint32_t tick;
    uint8_t mode;
    uint8_t n_joints;
    float value[VBHIL_MAX_JOINTS];
} vbhil_command;

typedef struct {
    uint8_t type;
    uint32_t session;
    uint32_t seq;
    union {
        vbhil_hello hello;
        vbhil_config config;
        vbhil_ready ready;
        vbhil_sensor sensor;
        vbhil_command command;
        uint16_t code;      /* STOP reason or FAULT code */
        uint32_t uptime_ms; /* HEARTBEAT */
    } u;
} vbhil_message;

uint32_t vbhil_crc32c(const uint8_t *data, size_t len);

/* out must hold len + len / 254 + 1 bytes; returns the encoded length (no delimiter). */
size_t vbhil_cobs_encode(const uint8_t *in, size_t len, uint8_t *out);
/* returns the decoded length, or VBHIL_E_COBS / VBHIL_E_OVERFLOW. */
int vbhil_cobs_decode(const uint8_t *in, size_t len, uint8_t *out, size_t cap);

/* Encodes a whole frame including the trailing 0x00; returns its length or < 0. */
int vbhil_encode(const vbhil_message *msg, uint8_t *frame, size_t cap);
/* Decodes one frame without its delimiter; returns VBHIL_OK or < 0. */
int vbhil_decode(const uint8_t *frame, size_t len, vbhil_message *msg);

/* Byte-stream receiver for UART / USB CDC / TCP. */
typedef struct {
    uint8_t buf[VBHIL_FRAME_MAX];
    size_t len;
    uint8_t overflow;
} vbhil_rx;

void vbhil_rx_init(vbhil_rx *rx);
/* 1: msg holds a decoded message, 0: need more bytes, < 0: frame dropped. */
int vbhil_rx_push(vbhil_rx *rx, uint8_t byte, vbhil_message *msg);

const char *vbhil_status_name(int status);

#ifdef __cplusplus
}
#endif
#endif /* VBHIL_H */
