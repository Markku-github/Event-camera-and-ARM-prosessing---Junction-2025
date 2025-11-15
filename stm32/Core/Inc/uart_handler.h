/**
 * @file uart_handler.h
 * @brief UART communication handler for PC<->STM32
 */

#ifndef UART_HANDLER_H
#define UART_HANDLER_H

#include "event_types.h"
#include <stdint.h>

// Protocol sync markers
#define SYNC_EVNT  0x544E5645  // 'EVNT' in little-endian
#define SYNC_FEAT  0x54414546  // 'FEAT' in little-endian

// Buffer sizes
#define MAX_EVENTS_PER_BATCH  2000
#define UART_RX_BUFFER_SIZE   (8 + MAX_EVENTS_PER_BATCH * 9)  // sync + count + event data
#define UART_TX_BUFFER_SIZE   128

/**
 * @brief Initialize UART communication
 * @param huart Pointer to UART handle (from HAL)
 */
void UART_Handler_Init(void* huart);

/**
 * @brief Start receiving event batch from PC
 * @note Non-blocking, uses state machine
 */
void UART_Start_Receive(void);

/**
 * @brief Poll for incoming UART data (call in main loop)
 * @note Updates internal state machine for packet reception
 */
void UART_Poll(void);

/**
 * @brief Check if a complete batch has been received
 * @return 1 if batch ready, 0 otherwise
 */
int UART_Is_Batch_Ready(void);

/**
 * @brief Get the received event batch
 * @param batch Pointer to EventBatch_t to fill
 * @return Number of events received, or 0 on error
 */
uint32_t UART_Get_Batch(EventBatch_t* batch);

/**
 * @brief Send processed features back to PC
 * @param features Pointer to Features_t to send
 * @return 1 on success, 0 on error
 */
int UART_Send_Features(const Features_t* features);

/**
 * @brief UART receive complete callback (called from HAL)
 */
void UART_RxCpltCallback(void);

/**
 * @brief UART transmit complete callback (called from HAL)
 */
void UART_TxCpltCallback(void);

#endif // UART_HANDLER_H
