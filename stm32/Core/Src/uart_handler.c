/**
 * @file uart_handler.c
 * @brief UART communication implementation - Bare-metal version
 * 
 * Implements protocol for receiving event batches and sending features
 * Uses direct register access instead of HAL for simplicity
 */

#include "uart_handler.h"
#include "stm32f767xx_baremetal.h"
#include <string.h>

// Reception state machine
typedef enum {
    UART_STATE_IDLE,
    UART_STATE_WAIT_SYNC,
    UART_STATE_WAIT_COUNT,
    UART_STATE_WAIT_DATA,
    UART_STATE_READY
} UART_State_t;

// Static buffers
static uint8_t rx_buffer[UART_RX_BUFFER_SIZE];
static Event_t event_storage[MAX_EVENTS_PER_BATCH];
static EventBatch_t current_batch = {
    .events = event_storage,
    .count = 0,
    .capacity = MAX_EVENTS_PER_BATCH
};

static UART_State_t uart_state = UART_STATE_IDLE;
static UART_HandleTypeDef* uart_handle = NULL;
static uint32_t rx_index = 0;
static uint32_t expected_count = 0;

/**
 * @brief Initialize UART handler
 */
void UART_Handler_Init(void* huart) {
    uart_handle = huart;
    uart_state = UART_STATE_IDLE;
    rx_index = 0;
    current_batch.count = 0;
}

/**
 * @brief Start receiving (call after initialization)
 */
void UART_Start_Receive(void) {
    uart_state = UART_STATE_WAIT_SYNC;
    rx_index = 0;
    
    // Start DMA reception for sync marker (4 bytes)
    HAL_UART_Receive_DMA(uart_handle, rx_buffer, 4);
}

/**
 * @brief Check if batch is ready
 */
int UART_Is_Batch_Ready(void) {
    return (uart_state == UART_STATE_READY) ? 1 : 0;
}

/**
 * @brief Parse received data and populate event batch
 */
static int parse_received_data(uint8_t* data, uint32_t count, EventBatch_t* batch) {
    if (count > batch->capacity) {
        return 0;  // Too many events
    }
    
    // Data format from PC:
    // [SYNC:4] [COUNT:4] [X:count*2] [Y:count*2] [T:count*4] [P:count*1]
    
    uint32_t offset = 8;  // Skip sync and count (already parsed)
    
    // Parse X coordinates (uint16_t)
    uint16_t* x_data = (uint16_t*)(data + offset);
    offset += count * 2;
    
    // Parse Y coordinates (uint16_t)
    uint16_t* y_data = (uint16_t*)(data + offset);
    offset += count * 2;
    
    // Parse timestamps (uint32_t)
    uint32_t* t_data = (uint32_t*)(data + offset);
    offset += count * 4;
    
    // Parse polarities (int8_t)
    int8_t* p_data = (int8_t*)(data + offset);
    
    // Fill event structures
    for (uint32_t i = 0; i < count; i++) {
        batch->events[i].x = x_data[i];
        batch->events[i].y = y_data[i];
        batch->events[i].timestamp = t_data[i];
        batch->events[i].polarity = p_data[i];
    }
    
    batch->count = count;
    return 1;
}

/**
 * @brief Get received batch
 */
uint32_t UART_Get_Batch(EventBatch_t* batch) {
    if (uart_state != UART_STATE_READY) {
        return 0;
    }
    
    // Copy batch data
    batch->count = current_batch.count;
    batch->capacity = current_batch.capacity;
    batch->events = current_batch.events;
    
    // Reset state for next batch
    uart_state = UART_STATE_WAIT_SYNC;
    UART_Start_Receive();
    
    return current_batch.count;
}

/**
 * @brief Send features back to PC
 */
int UART_Send_Features(const Features_t* features) {
    static uint8_t tx_buffer[32];
    uint32_t offset = 0;
    
    // Pack FEAT sync marker (little-endian)
    tx_buffer[offset++] = 'F';
    tx_buffer[offset++] = 'E';
    tx_buffer[offset++] = 'A';
    tx_buffer[offset++] = 'T';
    
    // Pack feature data (match Python struct format: '<IIffff')
    uint32_t* u32_ptr;
    float* f32_ptr;
    
    // pos_count (uint32)
    u32_ptr = (uint32_t*)&tx_buffer[offset];
    *u32_ptr = features->pos_count;
    offset += 4;
    
    // neg_count (uint32)
    u32_ptr = (uint32_t*)&tx_buffer[offset];
    *u32_ptr = features->neg_count;
    offset += 4;
    
    // centroid_x (float)
    f32_ptr = (float*)&tx_buffer[offset];
    *f32_ptr = features->centroid_x;
    offset += 4;
    
    // centroid_y (float)
    f32_ptr = (float*)&tx_buffer[offset];
    *f32_ptr = features->centroid_y;
    offset += 4;
    
    // motion_x (float)
    f32_ptr = (float*)&tx_buffer[offset];
    *f32_ptr = features->motion_x;
    offset += 4;
    
    // motion_y (float)
    f32_ptr = (float*)&tx_buffer[offset];
    *f32_ptr = features->motion_y;
    offset += 4;
    
    // Send via UART (28 bytes total)
    HAL_StatusTypeDef status = HAL_UART_Transmit(uart_handle, tx_buffer, 28, 1000);
    
    return (status == HAL_OK) ? 1 : 0;
}

/**
 * @brief UART receive complete callback
 * 
 * This should be called from HAL_UART_RxCpltCallback() in main.c
 * Implements simple state machine for protocol parsing
 */
void UART_RxCpltCallback(void) {
    switch (uart_state) {
        case UART_STATE_WAIT_SYNC: {
            // Check for 'EVNT' sync marker
            uint32_t sync = *(uint32_t*)rx_buffer;
            if (sync == SYNC_EVNT) {
                uart_state = UART_STATE_WAIT_COUNT;
                // Start receiving count (4 bytes)
                HAL_UART_Receive_IT(uart_handle, rx_buffer + 4, 4);
            } else {
                // Invalid sync, restart
                UART_Start_Receive();
            }
            break;
        }
        
        case UART_STATE_WAIT_COUNT: {
            // Parse event count
            expected_count = *(uint32_t*)(rx_buffer + 4);
            
            if (expected_count > 0 && expected_count <= MAX_EVENTS_PER_BATCH) {
                uart_state = UART_STATE_WAIT_DATA;
                // Start receiving event data
                uint32_t data_size = expected_count * 9;  // 2+2+4+1 bytes per event
                HAL_UART_Receive_DMA(uart_handle, rx_buffer + 8, data_size);
            } else {
                // Invalid count, restart
                UART_Start_Receive();
            }
            break;
        }
        
        case UART_STATE_WAIT_DATA: {
            // Parse received data
            if (parse_received_data(rx_buffer, expected_count, &current_batch)) {
                uart_state = UART_STATE_READY;
            } else {
                // Parse error, restart
                UART_Start_Receive();
            }
            break;
        }
        
        default:
            uart_state = UART_STATE_IDLE;
            break;
    }
}

/**
 * @brief UART transmit complete callback
 */
void UART_TxCpltCallback(void) {
    // Transmission complete, can send next packet
}
