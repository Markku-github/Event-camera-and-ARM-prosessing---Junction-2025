/**
 * @file main.h
 * @brief Main header file - Bare-metal implementation
 */

#ifndef __MAIN_H
#define __MAIN_H

#ifdef __cplusplus
extern "C" {
#endif

/* Bare-metal includes instead of HAL */
#include "stm32f767xx_baremetal.h"
#include <stdint.h>

/* Exported functions prototypes */
void Error_Handler(void);

#ifdef __cplusplus
}
#endif

#endif /* __MAIN_H */
