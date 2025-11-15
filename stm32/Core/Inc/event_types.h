/**
 * @file event_types.h
 * @brief Data structures for event camera processing
 */

#ifndef EVENT_TYPES_H
#define EVENT_TYPES_H

#include <stdint.h>

/**
 * @brief Single event from camera
 */
typedef struct {
    uint16_t x;          // X coordinate
    uint16_t y;          // Y coordinate
    uint32_t timestamp;  // Timestamp in microseconds (relative)
    int8_t polarity;     // Polarity: 0=OFF, 1=ON
} Event_t;

/**
 * @brief Batch of events received from PC
 */
typedef struct {
    Event_t* events;     // Pointer to event array
    uint32_t count;      // Number of events in batch
    uint32_t capacity;   // Maximum capacity
} EventBatch_t;

/**
 * @brief Polarity counts
 */
typedef struct {
    uint32_t positive;   // Number of positive (ON) events
    uint32_t negative;   // Number of negative (OFF) events
} PolarityCounts_t;

/**
 * @brief 2D point (float)
 */
typedef struct {
    float x;
    float y;
} Point2D_t;

/**
 * @brief Processed features to send back to PC
 */
typedef struct {
    uint32_t pos_count;      // Positive event count
    uint32_t neg_count;      // Negative event count
    float centroid_x;        // Centroid X coordinate
    float centroid_y;        // Centroid Y coordinate
    float motion_x;          // Motion vector X
    float motion_y;          // Motion vector Y
} Features_t;

#endif // EVENT_TYPES_H
