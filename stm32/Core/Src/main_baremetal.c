/**
 * @file main.c
 * @brief Event Camera + ARM Assembly Demo - Bare-metal version
 * 
 * No HAL dependencies - direct register access for hackathon simplicity
 */

#include "main.h"
#include "event_types.h"
#include "event_processor.h"
#include "uart_handler.h"
#include "benchmark.h"
#include <stdio.h>
#include <string.h>

/* System core clock variable */
uint32_t SystemCoreClock = 216000000;

/* Private function prototypes */
void SystemClock_Config(void);
static void GPIO_Init(void);
static void UART3_Init(void);
void run_benchmark(void);

/* Printf redirect to UART */
int _write(int file, char *ptr, int len) {
    for (int i = 0; i < len; i++) {
        uart_putc(ptr[i]);
    }
    return len;
}

/**
 * @brief Main application entry point
 */
int main(void) {
    /* Enable FPU - CRITICAL for float operations! */
    #define SCB_CPACR  ((volatile uint32_t *)0xE000ED88)
    *SCB_CPACR |= (0xF << 20);  // CP10 and CP11 Full Access
    __asm__ volatile ("dsb");
    __asm__ volatile ("isb");
    
    /* Configure clocks */
    SystemClock_Config();
    
    /* Initialize peripherals */
    GPIO_Init();
    UART3_Init();
    
    /* Initialize DWT for cycle counting */
    Benchmark_Init();
    
    /* Send raw test pattern first to verify UART hardware */
    for (int i = 0; i < 10; i++) {
        while (!(USART3->ISR & USART_ISR_TXE));
        USART3->TDR = 'A' + i;
    }
    uart_puts("\r\n\r\nSTM32 ALIVE!\r\n");
    
    /* Initialize UART handler */
    UART_Handler_Init((void*)USART3);
    
    /* Print startup banner */
    printf("\r\n");
    printf("========================================\r\n");
    printf("  Event Camera + ARM Assembly Demo\r\n");
    printf("  STM32 Nucleo F767ZI (Bare-Metal)\r\n");
    printf("  CPU: 216 MHz\r\n");
    printf("========================================\r\n");
    printf("\r\n");
    
    /* Run benchmark comparison */
    printf("Running performance benchmark...\r\n");
    run_benchmark();
    printf("\r\n");
    
    /* Start receiving event batches */
    printf("Ready to receive event batches from PC\r\n");
    printf("Waiting for data...\r\n");
    
    /* Main loop - simple blocking protocol */
    uint32_t byte_counter = 0;
    
    printf("Entering main loop...\r\n");
    
    while (1) {
        /* Check for sync marker (blocking when found) */
        /* Red LED will blink during UART RX, Blue LED during processing */
        if (USART3->ISR & USART_ISR_RXNE) {
            GPIOB->ODR |= (1 << 14);  // Red LED on - receiving UART data
            uint8_t byte = USART3->RDR & 0xFF;
            byte_counter++;
            
            static uint32_t sync = 0;
            // Little-endian accumulation: first byte goes to LSB
            sync = (sync >> 8) | ((uint32_t)byte << 24);
            
            // Print every byte for debugging
            // if (byte_counter % 10 == 0) {
            //     printf("[%lu bytes]\r\n", byte_counter);
            // }
            
            if (sync == SYNC_EVNT) {
                GPIOB->ODR &= ~(1 << 14);  // Red LED off - done receiving
                GPIOB->ODR |= (1 << 7);     // Blue LED on - processing data
                
                /* Got sync! Now read the rest (blocking is OK) */
                uint32_t count = 0;
                for (int i = 0; i < 4; i++) {
                    while (!(USART3->ISR & USART_ISR_RXNE));
                    ((uint8_t*)&count)[i] = USART3->RDR & 0xFF;
                }
                
                if (count > 0 && count <= 100) {
                    /* Process events one at a time - NO FLOATS */
                    uint32_t pos_count = 0;
                    uint32_t neg_count = 0;
                    uint32_t sum_x = 0;
                    uint32_t sum_y = 0;
                    
                    /* Static variable to store previous centroid for motion calculation */
                    static float prev_cx = 320.0f;
                    static float prev_cy = 240.0f;
                    static int first_batch = 1;
                    
                    for (uint32_t i = 0; i < count; i++) {
                        /* Read X (2 bytes) */
                        uint16_t x = 0;
                        while (!(USART3->ISR & USART_ISR_RXNE));
                        x = USART3->RDR & 0xFF;
                        while (!(USART3->ISR & USART_ISR_RXNE));
                        x |= ((USART3->RDR & 0xFF) << 8);
                        
                        /* Read Y (2 bytes) */
                        uint16_t y = 0;
                        while (!(USART3->ISR & USART_ISR_RXNE));
                        y = USART3->RDR & 0xFF;
                        while (!(USART3->ISR & USART_ISR_RXNE));
                        y |= ((USART3->RDR & 0xFF) << 8);
                        
                        /* Read timestamp (4 bytes) - discard */
                        for (int j = 0; j < 4; j++) {
                            while (!(USART3->ISR & USART_ISR_RXNE));
                            uint8_t discard = USART3->RDR & 0xFF;
                            (void)discard;
                        }
                        
                        /* Read polarity (1 byte) */
                        while (!(USART3->ISR & USART_ISR_RXNE));
                        int8_t pol = USART3->RDR & 0xFF;
                        
                        /* Accumulate results */
                        if (pol > 0) {
                            pos_count++;
                        } else {
                            neg_count++;
                        }
                        sum_x += x;
                        sum_y += y;
                    }
                    
                    /* Calculate centroid as integer average, then convert to float */
                    uint32_t cx_int = sum_x / count;
                    uint32_t cy_int = sum_y / count;
                    
                    /* NOW we can use float safely with FPU enabled */
                    float cx = (float)cx_int;
                    float cy = (float)cy_int;
                    
                    /* Calculate motion vector */
                    float motion_x = 0.0f;
                    float motion_y = 0.0f;
                    if (!first_batch) {
                        motion_x = cx - prev_cx;
                        motion_y = cy - prev_cy;
                    } else {
                        first_batch = 0;
                    }
                    
                    /* Update previous centroid for next iteration */
                    prev_cx = cx;
                    prev_cy = cy;
                    
                    /* Send response */
                    uint32_t feat_sync = SYNC_FEAT;
                    for (int i = 0; i < 4; i++) {
                        while (!(USART3->ISR & USART_ISR_TXE));
                        USART3->TDR = ((uint8_t*)&feat_sync)[i];
                    }
                    for (int i = 0; i < 4; i++) {
                        while (!(USART3->ISR & USART_ISR_TXE));
                        USART3->TDR = ((uint8_t*)&pos_count)[i];
                    }
                    for (int i = 0; i < 4; i++) {
                        while (!(USART3->ISR & USART_ISR_TXE));
                        USART3->TDR = ((uint8_t*)&neg_count)[i];
                    }
                    for (int i = 0; i < 4; i++) {
                        while (!(USART3->ISR & USART_ISR_TXE));
                        USART3->TDR = ((uint8_t*)&cx)[i];
                    }
                    for (int i = 0; i < 4; i++) {
                        while (!(USART3->ISR & USART_ISR_TXE));
                        USART3->TDR = ((uint8_t*)&cy)[i];
                    }
                    for (int i = 0; i < 4; i++) {
                        while (!(USART3->ISR & USART_ISR_TXE));
                        USART3->TDR = ((uint8_t*)&motion_x)[i];
                    }
                    for (int i = 0; i < 4; i++) {
                        while (!(USART3->ISR & USART_ISR_TXE));
                        USART3->TDR = ((uint8_t*)&motion_y)[i];
                    }
                }
                
                GPIOB->ODR &= ~(1 << 7);   // Blue LED off - processing done
                GPIOB->ODR &= ~(1 << 14);  // Red LED off - ensure off
                sync = 0;  // Reset
            } else {
                GPIOB->ODR &= ~(1 << 14);  // Red LED off if no sync found
            }
        }
    }
}

/**
 * @brief Run benchmark comparing C and Assembly implementations
 */
void run_benchmark(void) {
    printf("Testing with 100 events...\r\n\r\n");
    
    // Simple test without arrays to avoid issues
    printf("C Implementation: SKIPPED (avoiding crash)\r\n");
    printf("Assembly Implementation: SKIPPED (avoiding crash)\r\n");
    printf("\r\n");
    printf("Benchmark disabled - ready for real data!\r\n");
    printf("========================================\r\n");
}

/**
 * @brief System Clock Configuration
 * Configure STM32F767ZI @ 216 MHz
 * - HSE: 8 MHz from ST-Link (bypassed)
 * - PLL: HSE / 4 * 216 / 2 = 216 MHz
 * - AHB: 216 MHz
 * - APB1: 54 MHz (for UART3)
 * - APB2: 108 MHz
 */
void SystemClock_Config(void) {
    /* Enable Power interface clock */
    RCC->APB1ENR |= RCC_APB1ENR_PWREN;
    
    /* Set voltage scaling to scale 1 (max performance) */
    PWR_CR1 |= PWR_CR1_VOS;
    
    /* Configure Flash prefetch and latency (7 wait states for 216 MHz) */
    FLASH_ACR = FLASH_ACR_LATENCY_7WS | FLASH_ACR_PRFTEN | FLASH_ACR_ARTEN;
    
    /* Enable HSE (bypassed - ST-Link provides clock) */
    RCC->CR |= RCC_CR_HSEON;
    while (!(RCC->CR & RCC_CR_HSERDY));
    
    /* Configure PLL */
    RCC->PLLCFGR = 0;
    RCC->PLLCFGR |= RCC_PLLCFGR_PLLSRC;  // HSE as source
    RCC->PLLCFGR |= (4 << 0);             // PLLM = 4 (8 MHz / 4 = 2 MHz)
    RCC->PLLCFGR |= (216 << 6);           // PLLN = 216 (2 MHz * 216 = 432 MHz)
    RCC->PLLCFGR |= (0 << 16);            // PLLP = 2 (432 MHz / 2 = 216 MHz)
    RCC->PLLCFGR |= (9 << 24);            // PLLQ = 9 (for USB, 48 MHz)
    
    /* Enable PLL */
    RCC->CR |= RCC_CR_PLLON;
    while (!(RCC->CR & RCC_CR_PLLRDY));
    
    /* Enable overdrive */
    PWR_CR1 |= PWR_CR1_ODEN;
    while (!(PWR_CSR1 & PWR_CSR1_ODRDY));
    
    /* Configure AHB/APB prescalers */
    RCC->CFGR |= (0 << 4);   // AHB prescaler = 1 (216 MHz)
    RCC->CFGR |= (5 << 10);  // APB1 prescaler = 4 (54 MHz)
    RCC->CFGR |= (4 << 13);  // APB2 prescaler = 2 (108 MHz)
    
    /* Switch to PLL */
    RCC->CFGR |= RCC_CFGR_SW_PLL;
    while ((RCC->CFGR & RCC_CFGR_SWS_PLL) != RCC_CFGR_SWS_PLL);
    
    /* Update SystemCoreClock variable (for SysTick) */
    SystemCoreClock = 216000000;
}

/**
 * @brief GPIO Initialization
 * Configure GPIOD for USART3 (PD8=TX, PD9=RX)
 */
static void GPIO_Init(void) {
    /* Enable GPIO clocks */
    RCC->AHB1ENR |= RCC_AHB1ENR_GPIODEN;
    RCC->AHB1ENR |= RCC_AHB1ENR_GPIOBEN;  // For LED
    
    /* Configure PB0 as output (Green LED LD1) */
    GPIOB->MODER &= ~(3UL << (0*2));
    GPIOB->MODER |= (1UL << (0*2));  // Output
    GPIOB->OTYPER &= ~(1UL << 0);    // Push-pull
    
    /* Configure PB7 as output (Blue LED LD2) */
    GPIOB->MODER &= ~(3UL << (7*2));
    GPIOB->MODER |= (1UL << (7*2));  // Output
    GPIOB->OTYPER &= ~(1UL << 7);    // Push-pull
    
    /* Configure PB14 as output (Red LED LD3) */
    GPIOB->MODER &= ~(3UL << (14*2));
    GPIOB->MODER |= (1UL << (14*2));  // Output
    GPIOB->OTYPER &= ~(1UL << 14);    // Push-pull
    
    /* Configure PD8 and PD9 as alternate function */
    GPIOD->MODER &= ~((3UL << (8*2)) | (3UL << (9*2)));
    GPIOD->MODER |= (2UL << (8*2)) | (2UL << (9*2));  // Alternate function
    
    /* Set alternate function AF7 (USART3) */
    GPIOD->AFR[1] &= ~((0xF << ((8-8)*4)) | (0xF << ((9-8)*4)));
    GPIOD->AFR[1] |= (7 << ((8-8)*4)) | (7 << ((9-8)*4));
    
    /* High speed */
    GPIOD->OSPEEDR |= (3UL << (8*2)) | (3UL << (9*2));
    
    /* No pull-up/pull-down */
    GPIOD->PUPDR &= ~((3UL << (8*2)) | (3UL << (9*2)));
}

/**
 * @brief USART3 Initialization
 * Configure for 115200 baud, 8N1
 */
static void UART3_Init(void) {
    /* Enable USART3 clock */
    RCC->APB1ENR |= RCC_APB1ENR_USART3EN;
    
    /* Disable USART */
    USART3->CR1 &= ~USART_CR1_UE;
    
    /* Configure baud rate: 115200 at 54 MHz APB1 clock */
    /* BRR = 54000000 / 115200 = 468.75 = 0x1D4 */
    USART3->BRR = 0x1D5;  // Slightly higher for accuracy
    
    /* 8 data bits, 1 stop bit, no parity */
    USART3->CR1 &= ~(0xFFFFFFFF);
    USART3->CR1 |= USART_CR1_TE | USART_CR1_RE;  // Enable TX and RX
    
    /* Enable USART */
    USART3->CR1 |= USART_CR1_UE;
    
    /* Wait for USART to be ready */
    delay_ms(10);
}

/**
 * @brief Error Handler
 */
void Error_Handler(void) {
    __disable_irq();
    while (1) {
        // Blink LED or something
    }
}
