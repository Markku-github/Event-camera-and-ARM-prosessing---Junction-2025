/**
 * @file main.c
 * @brief Main application for Event Camera + ARM Assembly Demo
 * 
 * This is a template/example main.c for STM32 Nucleo F767ZI
 * You need to generate actual HAL initialization code using STM32CubeMX
 * 
 * Configuration needed in CubeMX:
 * - USART3 (on ST-Link VCP): 115200 baud, 8N1, DMA RX/TX
 * - System Clock: 216 MHz
 * - Debug: Serial Wire
 */

/* Includes */
#include "main.h"
#include "event_types.h"
#include "event_processor.h"
#include "uart_handler.h"
#include "benchmark.h"
#include <stdio.h>
#include <string.h>

/* Private variables */
UART_HandleTypeDef huart3;  // USB VCP UART (ST-Link)
DMA_HandleTypeDef hdma_usart3_rx;
DMA_HandleTypeDef hdma_usart3_tx;

/* Private function prototypes */
void SystemClock_Config(void);
static void MX_GPIO_Init(void);
static void MX_DMA_Init(void);
static void MX_USART3_UART_Init(void);
void run_benchmark(void);

/* Printf redirect to UART */
int _write(int file, char *ptr, int len) {
    HAL_UART_Transmit(&huart3, (uint8_t*)ptr, len, HAL_MAX_DELAY);
    return len;
}

/**
 * @brief Main application entry point
 */
int main(void) {
    /* Reset of all peripherals, Initializes the Flash interface and the Systick. */
    HAL_Init();
    
    /* Configure the system clock */
    SystemClock_Config();
    
    /* Initialize all configured peripherals */
    MX_GPIO_Init();
    MX_DMA_Init();
    MX_USART3_UART_Init();
    
    /* Initialize DWT for cycle counting */
    Benchmark_Init();
    
    /* Initialize UART handler */
    UART_Handler_Init(&huart3);
    
    /* Print startup banner */
    printf("\r\n");
    printf("========================================\r\n");
    printf("  Event Camera + ARM Assembly Demo\r\n");
    printf("  STM32 Nucleo F767ZI\r\n");
    printf("  CPU: %lu MHz\r\n", HAL_RCC_GetSysClockFreq() / 1000000);
    printf("========================================\r\n");
    printf("\r\n");
    
    /* Run benchmark comparison */
    printf("Running performance benchmark...\r\n");
    run_benchmark();
    printf("\r\n");
    
    /* Start receiving event batches */
    printf("Ready to receive event batches from PC\r\n");
    printf("Waiting for data...\r\n");
    UART_Start_Receive();
    
    /* Main loop */
    while (1) {
        // Check if a batch has been received
        if (UART_Is_Batch_Ready()) {
            // Get the batch
            EventBatch_t batch;
            uint32_t count = UART_Get_Batch(&batch);
            
            if (count > 0) {
                // Process the batch (using Assembly for polarity counting)
                Features_t features = process_event_batch(&batch, 1);  // 1 = use assembly
                
                // Send features back to PC
                UART_Send_Features(&features);
                
                // Optional: print every N batches
                static uint32_t batch_counter = 0;
                batch_counter++;
                if (batch_counter % 100 == 0) {
                    printf("Processed %lu batches\r\n", batch_counter);
                }
            }
        }
        
        // Small delay to prevent tight loop
        HAL_Delay(1);
    }
}

/**
 * @brief Run benchmark comparing C vs Assembly implementation
 */
void run_benchmark(void) {
    // Create test data
    #define TEST_SIZE 1000
    static Event_t test_events[TEST_SIZE];
    static int8_t test_polarities[TEST_SIZE];
    
    // Fill with alternating polarities
    for (int i = 0; i < TEST_SIZE; i++) {
        test_events[i].polarity = (i % 3 != 0) ? 1 : 0;  // ~67% positive
        test_polarities[i] = test_events[i].polarity;
    }
    
    uint32_t cpu_freq_mhz = HAL_RCC_GetSysClockFreq() / 1000000;
    
    // Benchmark C implementation
    uint32_t cycles_c;
    PolarityCounts_t result_c;
    
    Benchmark_Start();
    result_c = count_polarities_c(test_events, TEST_SIZE);
    cycles_c = Benchmark_Stop();
    
    float time_c = Benchmark_CyclesToUs(cycles_c, cpu_freq_mhz);
    
    // Benchmark Assembly implementation
    uint32_t cycles_asm;
    PolarityCounts_t result_asm;
    
    Benchmark_Start();
    result_asm = count_polarities_asm(test_polarities, TEST_SIZE);
    cycles_asm = Benchmark_Stop();
    
    float time_asm = Benchmark_CyclesToUs(cycles_asm, cpu_freq_mhz);
    
    // Print results
    printf("========================================\r\n");
    printf("  PERFORMANCE BENCHMARK\r\n");
    printf("  Test size: %d events\r\n", TEST_SIZE);
    printf("========================================\r\n");
    printf("\r\n");
    
    printf("C Implementation:\r\n");
    printf("  Cycles:    %lu\r\n", cycles_c);
    printf("  Time:      %.2f us\r\n", time_c);
    printf("  Result:    pos=%lu neg=%lu\r\n", result_c.positive, result_c.negative);
    printf("\r\n");
    
    printf("Assembly Implementation:\r\n");
    printf("  Cycles:    %lu\r\n", cycles_asm);
    printf("  Time:      %.2f us\r\n", time_asm);
    printf("  Result:    pos=%lu neg=%lu\r\n", result_asm.positive, result_asm.negative);
    printf("\r\n");
    
    float speedup = (float)cycles_c / (float)cycles_asm;
    printf("Speedup: %.2fx faster with Assembly\r\n", speedup);
    printf("Savings: %lu cycles (%.2f us)\r\n", cycles_c - cycles_asm, time_c - time_asm);
    printf("========================================\r\n");
}

/**
 * @brief System Clock Configuration
 * @note STM32F767ZI @ 216 MHz
 * - HSE: 8 MHz (from ST-Link)
 * - PLL: HSE / 4 * 216 / 2 = 216 MHz
 * - AHB: 216 MHz
 * - APB1: 54 MHz (UART3 clock)
 * - APB2: 108 MHz
 */
void SystemClock_Config(void) {
    RCC_OscInitTypeDef RCC_OscInitStruct = {0};
    RCC_ClkInitTypeDef RCC_ClkInitStruct = {0};

    /** Configure the main internal regulator output voltage */
    __HAL_RCC_PWR_CLK_ENABLE();
    __HAL_PWR_VOLTAGESCALING_CONFIG(PWR_REGULATOR_VOLTAGE_SCALE1);

    /** Initializes the RCC Oscillators according to the specified parameters
     * in the RCC_OscInitTypeDef structure.
     */
    RCC_OscInitStruct.OscillatorType = RCC_OSCILLATORTYPE_HSE;
    RCC_OscInitStruct.HSEState = RCC_HSE_BYPASS;  // ST-Link provides clock
    RCC_OscInitStruct.PLL.PLLState = RCC_PLL_ON;
    RCC_OscInitStruct.PLL.PLLSource = RCC_PLLSOURCE_HSE;
    RCC_OscInitStruct.PLL.PLLM = 4;   // 8 MHz / 4 = 2 MHz
    RCC_OscInitStruct.PLL.PLLN = 216; // 2 MHz * 216 = 432 MHz
    RCC_OscInitStruct.PLL.PLLP = RCC_PLLP_DIV2; // 432 MHz / 2 = 216 MHz
    RCC_OscInitStruct.PLL.PLLQ = 9;   // 432 MHz / 9 = 48 MHz (USB)
    if (HAL_RCC_OscConfig(&RCC_OscInitStruct) != HAL_OK) {
        Error_Handler();
    }

    /** Activate the Over-Drive mode */
    if (HAL_PWREx_EnableOverDrive() != HAL_OK) {
        Error_Handler();
    }

    /** Initializes the CPU, AHB and APB buses clocks */
    RCC_ClkInitStruct.ClockType = RCC_CLOCKTYPE_HCLK | RCC_CLOCKTYPE_SYSCLK
                                | RCC_CLOCKTYPE_PCLK1 | RCC_CLOCKTYPE_PCLK2;
    RCC_ClkInitStruct.SYSCLKSource = RCC_SYSCLKSOURCE_PLLCLK;
    RCC_ClkInitStruct.AHBCLKDivider = RCC_SYSCLK_DIV1;   // 216 MHz
    RCC_ClkInitStruct.APB1CLKDivider = RCC_HCLK_DIV4;    // 54 MHz
    RCC_ClkInitStruct.APB2CLKDivider = RCC_HCLK_DIV2;    // 108 MHz

    if (HAL_RCC_ClockConfig(&RCC_ClkInitStruct, FLASH_LATENCY_7) != HAL_OK) {
        Error_Handler();
    }
}

/**
 * @brief USART3 Initialization Function (ST-Link VCP)
 */
static void MX_USART3_UART_Init(void) {
    huart3.Instance = USART3;
    huart3.Init.BaudRate = 115200;
    huart3.Init.WordLength = UART_WORDLENGTH_8B;
    huart3.Init.StopBits = UART_STOPBITS_1;
    huart3.Init.Parity = UART_PARITY_NONE;
    huart3.Init.Mode = UART_MODE_TX_RX;
    huart3.Init.HwFlowCtl = UART_HWCONTROL_NONE;
    huart3.Init.OverSampling = UART_OVERSAMPLING_16;
    
    if (HAL_UART_Init(&huart3) != HAL_OK) {
        Error_Handler();
    }
}

/**
 * @brief GPIO Initialization Function
 */
static void MX_GPIO_Init(void) {
    /* GPIO Ports Clock Enable */
    __HAL_RCC_GPIOB_CLK_ENABLE();
    __HAL_RCC_GPIOD_CLK_ENABLE();
}

/**
 * @brief DMA Initialization Function
 */
static void MX_DMA_Init(void) {
    /* DMA controller clock enable */
    __HAL_RCC_DMA1_CLK_ENABLE();
    
    /* DMA interrupt init */
    HAL_NVIC_SetPriority(DMA1_Stream1_IRQn, 0, 0);
    HAL_NVIC_EnableIRQ(DMA1_Stream1_IRQn);
    HAL_NVIC_SetPriority(DMA1_Stream3_IRQn, 0, 0);
    HAL_NVIC_EnableIRQ(DMA1_Stream3_IRQn);
}

/**
 * @brief UART RX Complete Callback
 */
void HAL_UART_RxCpltCallback(UART_HandleTypeDef *huart) {
    if (huart->Instance == USART3) {
        UART_RxCpltCallback();
    }
}

/**
 * @brief UART TX Complete Callback
 */
void HAL_UART_TxCpltCallback(UART_HandleTypeDef *huart) {
    if (huart->Instance == USART3) {
        UART_TxCpltCallback();
    }
}

/**
 * @brief Error Handler
 */
void Error_Handler(void) {
    __disable_irq();
    while (1) {
        // Error state
    }
}
