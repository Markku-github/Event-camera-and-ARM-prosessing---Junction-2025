/**
 * @file benchmark.c
 * @brief DWT cycle counter benchmarking implementation
 */

#include "benchmark.h"

// DWT (Data Watchpoint and Trace) registers for Cortex-M7
#define DWT_CTRL    (*(volatile uint32_t*)0xE0001000)
#define DWT_CYCCNT  (*(volatile uint32_t*)0xE0001004)
#define DEM_CR      (*(volatile uint32_t*)0xE000EDFC)

#define DEM_CR_TRCENA   (1 << 24)
#define DWT_CTRL_CYCCNTENA  (1 << 0)

/**
 * @brief Initialize DWT cycle counter
 */
void Benchmark_Init(void) {
    // Enable DWT and ITM blocks
    DEM_CR |= DEM_CR_TRCENA;
    
    // Reset cycle counter
    DWT_CYCCNT = 0;
    
    // Enable cycle counter
    DWT_CTRL |= DWT_CTRL_CYCCNTENA;
}

/**
 * @brief Start cycle counting
 */
void Benchmark_Start(void) {
    // Reset counter to 0
    DWT_CYCCNT = 0;
}

/**
 * @brief Stop cycle counting and return elapsed cycles
 */
uint32_t Benchmark_Stop(void) {
    return DWT_CYCCNT;
}

/**
 * @brief Convert cycles to microseconds
 */
float Benchmark_CyclesToUs(uint32_t cycles, uint32_t cpu_freq_mhz) {
    return (float)cycles / (float)cpu_freq_mhz;
}
