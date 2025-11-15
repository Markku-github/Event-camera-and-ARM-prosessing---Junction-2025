/**
 * @file benchmark.h
 * @brief Performance benchmarking using DWT cycle counter
 */

#ifndef BENCHMARK_H
#define BENCHMARK_H

#include <stdint.h>

/**
 * @brief Initialize DWT cycle counter for benchmarking
 */
void Benchmark_Init(void);

/**
 * @brief Start cycle counting
 */
void Benchmark_Start(void);

/**
 * @brief Stop cycle counting and return elapsed cycles
 * @return Number of CPU cycles elapsed
 */
uint32_t Benchmark_Stop(void);

/**
 * @brief Convert cycles to microseconds
 * @param cycles Number of CPU cycles
 * @param cpu_freq_mhz CPU frequency in MHz
 * @return Time in microseconds
 */
float Benchmark_CyclesToUs(uint32_t cycles, uint32_t cpu_freq_mhz);

#endif // BENCHMARK_H
