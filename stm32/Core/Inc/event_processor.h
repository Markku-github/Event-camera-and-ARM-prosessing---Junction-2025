/**
 * @file event_processor.h
 * @brief Event processing functions (C and Assembly)
 */

#ifndef EVENT_PROCESSOR_H
#define EVENT_PROCESSOR_H

#include "event_types.h"

/**
 * @brief Count positive and negative events (C implementation)
 * @param events Array of events
 * @param count Number of events
 * @return PolarityCounts_t with positive and negative counts
 */
PolarityCounts_t count_polarities_c(const Event_t* events, uint32_t count);

/**
 * @brief Count positive and negative events (ARM Assembly implementation)
 * @param polarities Array of polarity values (int8_t: 0 or 1)
 * @param count Number of events
 * @return PolarityCounts_t with positive and negative counts
 */
PolarityCounts_t count_polarities_asm(const int8_t* polarities, uint32_t count);

/**
 * @brief Calculate centroid (center of mass) of events
 * @param events Array of events
 * @param count Number of events
 * @return Point2D_t with centroid coordinates
 */
Point2D_t calculate_centroid(const Event_t* events, uint32_t count);

/**
 * @brief Calculate motion vector between two centroids
 * @param current Current centroid
 * @param previous Previous centroid
 * @return Point2D_t with motion vector
 */
Point2D_t calculate_motion(Point2D_t current, Point2D_t previous);

/**
 * @brief Process event batch and extract features
 * @param batch Event batch to process
 * @param use_asm Use assembly implementation for polarity counting
 * @return Features_t with extracted features
 */
Features_t process_event_batch(const EventBatch_t* batch, int use_asm);

#endif // EVENT_PROCESSOR_H
