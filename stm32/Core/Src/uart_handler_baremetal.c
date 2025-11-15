/**
 * @file uart_handler_baremetal.c
 * @brief Simple UART handler for bare-metal implementation
 * 
 * Simplified for hackathon demo - polling-based for reliability
 */

#include "uart_handler.h"
#include "stm32f767xx_baremetal.h"
#include <string.h>

// Static buffers
static uint8_t rx_buffer[UART_RX_BUFFER_SIZE];
static Event_t event_storage[MAX_EVENTS_PER_BATCH];
static EventBatch_t current_batch = {
    .events = event_storage,
    .count = 0,
    .capacity = MAX_EVENTS_PER_BATCH
};

static int batch_ready = 0;
static uint32_t sync_buffer = 0;
static int receiving_state = 0; // 0=waiting sync, 1=got sync, 2=reading data
static uint32_t expected_count = 0;
static uint32_t bytes_received = 0;

/**
 * @brief Initialize UART handler
 */
void UART_Handler_Init(void* huart) {
    // In bare-metal version, UART is already initialized in main
    batch_ready = 0;
    current_batch.count = 0;
}

/**
 * @brief Simple blocking UART receive
 */
static uint8_t uart_getc(void) {
    while (!(USART3->ISR & USART_ISR_RXNE));
    return (uint8_t)(USART3->RDR & 0xFF);
}

/**
 * @brief Receive multiple bytes
 */
static void uart_receive(uint8_t* buffer, uint32_t size) {
    for (uint32_t i = 0; i < size; i++) {
        buffer[i] = uart_getc();
    }
}

/**
 * @brief Send multiple bytes
 */
static void uart_send(const uint8_t* buffer, uint32_t size) {
    for (uint32_t i = 0; i < size; i++) {
        uart_putc(buffer[i]);
    }
}

/**
 * @brief Non-blocking check for available byte
 */
static int uart_available(void) {
    return (USART3->ISR & USART_ISR_RXNE) ? 1 : 0;
}

/**
 * @brief Try to read one byte (non-blocking)
 */
static uint8_t uart_getc_nonblock(void) {
    return (uint8_t)(USART3->RDR & 0xFF);
}

/**
 * @brief Start receiving (non-blocking state machine)
 */
void UART_Start_Receive(void) {
    receiving_state = 0;
    sync_buffer = 0;
    bytes_received = 0;
    expected_count = 0;
    batch_ready = 0;
}

/**
 * @brief Poll for incoming data (call repeatedly in main loop)
 */
void UART_Poll(void) {
    if (batch_ready) return;  // Already have data
    
    // Process all available bytes
    while (uart_available()) {
        uint8_t byte = uart_getc_nonblock();
        
        if (receiving_state == 0) {
            // Looking for sync marker "EVNT" = 0x45564E54
            sync_buffer = (sync_buffer << 8) | byte;
            if (sync_buffer == SYNC_EVNT) {
                receiving_state = 1;
                bytes_received = 0;
                uart_puts("GOT_SYNC\r\n");  // Debug
            }
        }
        else if (receiving_state == 1) {
            // Reading count (4 bytes)
            ((uint8_t*)&expected_count)[bytes_received++] = byte;
            if (bytes_received >= 4) {
                if (expected_count > 0 && expected_count <= MAX_EVENTS_PER_BATCH) {
                    receiving_state = 2;
                    bytes_received = 0;
                    uart_puts("GOT_COUNT\r\n");  // Debug
                } else {
                    uart_puts("BAD_COUNT\r\n");  // Debug
                    receiving_state = 0;  // Invalid count, restart
                }
            }
        }
        else if (receiving_state == 2) {
            // Reading event data
            rx_buffer[bytes_received++] = byte;
            uint32_t expected_bytes = expected_count * 9;  // 2+2+4+1 per event
            
            if (bytes_received >= expected_bytes) {
                uart_puts("GOT_DATA\r\n");  // Debug
                
                // Parse complete batch
                uint32_t offset = 0;
                
                // X coordinates
                uint16_t* x_data = (uint16_t*)(rx_buffer + offset);
                offset += expected_count * 2;
                
                // Y coordinates  
                uint16_t* y_data = (uint16_t*)(rx_buffer + offset);
                offset += expected_count * 2;
                
                // Timestamps
                uint32_t* t_data = (uint32_t*)(rx_buffer + offset);
                offset += expected_count * 4;
                
                // Polarities
                int8_t* p_data = (int8_t*)(rx_buffer + offset);
                
                // Fill events
                for (uint32_t i = 0; i < expected_count; i++) {
                    current_batch.events[i].x = x_data[i];
                    current_batch.events[i].y = y_data[i];
                    current_batch.events[i].timestamp = t_data[i];
                    current_batch.events[i].polarity = p_data[i];
                }
                
                current_batch.count = expected_count;
                batch_ready = 1;
                receiving_state = 0;
            }
        }
    }
}

/**
 * @brief Check if batch is ready
 */
int UART_Is_Batch_Ready(void) {
    return batch_ready;
}

/**
 * @brief Get the current batch
 * @param batch Pointer to EventBatch_t to fill
 * @return Number of events received
 */
uint32_t UART_Get_Batch(EventBatch_t* batch) {
    // Copy to provided batch
    batch->events = current_batch.events;
    batch->count = current_batch.count;
    batch->capacity = current_batch.capacity;
    return current_batch.count;
}

/**
 * @brief Send features back to PC
 */
int UART_Send_Features(const Features_t* features) {
    uint8_t tx_buffer[28];
    uint32_t offset = 0;
    
    // Sync marker "FEAT"
    uint32_t* u32_ptr = (uint32_t*)&tx_buffer[offset];
    *u32_ptr = SYNC_FEAT;
    offset += 4;
    
    // pos_count
    u32_ptr = (uint32_t*)&tx_buffer[offset];
    *u32_ptr = features->pos_count;
    offset += 4;
    
    // neg_count
    u32_ptr = (uint32_t*)&tx_buffer[offset];
    *u32_ptr = features->neg_count;
    offset += 4;
    
    // centroid_x
    float* f32_ptr = (float*)&tx_buffer[offset];
    *f32_ptr = features->centroid_x;
    offset += 4;
    
    // centroid_y
    f32_ptr = (float*)&tx_buffer[offset];
    *f32_ptr = features->centroid_y;
    offset += 4;
    
    // motion_x
    f32_ptr = (float*)&tx_buffer[offset];
    *f32_ptr = features->motion_x;
    offset += 4;
    
    // motion_y
    f32_ptr = (float*)&tx_buffer[offset];
    *f32_ptr = features->motion_y;
    offset += 4;
    
    // Send via UART
    uart_send(tx_buffer, 28);
    
    return 1;
}

/**
 * @brief Dummy callbacks for compatibility
 */
void UART_RxCpltCallback(void) {
    // Not used in polling mode
}

void UART_TxCpltCallback(void) {
    // Not used in polling mode
}
