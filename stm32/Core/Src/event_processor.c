/**
 * @file event_processor.c
 * @brief Event processing implementation
 */

#include "event_processor.h"
#include "uart_handler.h"  // For MAX_EVENTS_PER_BATCH
#include <string.h>

// Store previous centroid for motion calculation
static Point2D_t previous_centroid = {0.0f, 0.0f};
static int has_previous = 0;

/**
 * @brief Count positive and negative events (C implementation)
 */
PolarityCounts_t count_polarities_c(const Event_t* events, uint32_t count) {
    PolarityCounts_t result = {0, 0};
    
    for (uint32_t i = 0; i < count; i++) {
        if (events[i].polarity > 0) {
            result.positive++;
        } else {
            result.negative++;
        }
    }
    
    return result;
}

/**
 * @brief Calculate centroid (center of mass) of events
 */
Point2D_t calculate_centroid(const Event_t* events, uint32_t count) {
    Point2D_t centroid = {0.0f, 0.0f};
    
    if (count == 0) {
        return centroid;
    }
    
    // Sum all coordinates
    float sum_x = 0.0f;
    float sum_y = 0.0f;
    
    for (uint32_t i = 0; i < count; i++) {
        sum_x += (float)events[i].x;
        sum_y += (float)events[i].y;
    }
    
    // Calculate average
    centroid.x = sum_x / (float)count;
    centroid.y = sum_y / (float)count;
    
    return centroid;
}

/**
 * @brief Calculate motion vector between two centroids
 */
Point2D_t calculate_motion(Point2D_t current, Point2D_t previous) {
    Point2D_t motion;
    motion.x = current.x - previous.x;
    motion.y = current.y - previous.y;
    return motion;
}

/**
 * @brief Process event batch and extract features
 */
Features_t process_event_batch(const EventBatch_t* batch, int use_asm) {
    Features_t features;
    memset(&features, 0, sizeof(Features_t));
    
    if (batch == NULL || batch->events == NULL || batch->count == 0) {
        return features;
    }
    
    // Count polarities
    PolarityCounts_t counts;
    
    if (use_asm) {
        // Extract polarity array for assembly function
        // Assembly version expects just the polarity values
        static int8_t polarities[MAX_EVENTS_PER_BATCH];
        for (uint32_t i = 0; i < batch->count && i < MAX_EVENTS_PER_BATCH; i++) {
            polarities[i] = batch->events[i].polarity;
        }
        counts = count_polarities_asm(polarities, batch->count);
    } else {
        counts = count_polarities_c(batch->events, batch->count);
    }
    
    features.pos_count = counts.positive;
    features.neg_count = counts.negative;
    
    // Calculate centroid
    Point2D_t centroid = calculate_centroid(batch->events, batch->count);
    features.centroid_x = centroid.x;
    features.centroid_y = centroid.y;
    
    // Calculate motion
    if (has_previous) {
        Point2D_t motion = calculate_motion(centroid, previous_centroid);
        features.motion_x = motion.x;
        features.motion_y = motion.y;
    } else {
        features.motion_x = 0.0f;
        features.motion_y = 0.0f;
        has_previous = 1;
    }
    
    // Store current as previous for next iteration
    previous_centroid = centroid;
    
    return features;
}
