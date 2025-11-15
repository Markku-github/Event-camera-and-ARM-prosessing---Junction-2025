/**
 * @file stm32f767xx_baremetal.h
 * @brief Minimal bare-metal definitions for STM32F767ZI
 * 
 * This is a lightweight alternative to HAL for hackathon demo.
 * Includes only what we need: UART3, DMA, RCC, GPIO
 */

#ifndef STM32F767XX_BAREMETAL_H
#define STM32F767XX_BAREMETAL_H

#include <stdint.h>
#include <stddef.h>

/* Disable IRQs */
static inline void __disable_irq(void) {
    __asm__ volatile ("cpsid i" : : : "memory");
}

static inline void __enable_irq(void) {
    __asm__ volatile ("cpsie i" : : : "memory");
}

/* Memory map */
#define PERIPH_BASE           0x40000000UL
#define APB1PERIPH_BASE       PERIPH_BASE
#define APB2PERIPH_BASE       (PERIPH_BASE + 0x00010000UL)
#define AHB1PERIPH_BASE       (PERIPH_BASE + 0x00020000UL)

/* RCC - Reset and Clock Control */
#define RCC_BASE              (AHB1PERIPH_BASE + 0x3800UL)
typedef struct {
    volatile uint32_t CR;            /* 0x00 */
    volatile uint32_t PLLCFGR;       /* 0x04 */
    volatile uint32_t CFGR;          /* 0x08 */
    volatile uint32_t CIR;           /* 0x0C */
    volatile uint32_t AHB1RSTR;      /* 0x10 */
    volatile uint32_t AHB2RSTR;      /* 0x14 */
    volatile uint32_t AHB3RSTR;      /* 0x18 */
    uint32_t RESERVED0;              /* 0x1C */
    volatile uint32_t APB1RSTR;      /* 0x20 */
    volatile uint32_t APB2RSTR;      /* 0x24 */
    uint32_t RESERVED1[2];           /* 0x28-0x2C */
    volatile uint32_t AHB1ENR;       /* 0x30 */
    volatile uint32_t AHB2ENR;       /* 0x34 */
    volatile uint32_t AHB3ENR;       /* 0x38 */
    uint32_t RESERVED2;              /* 0x3C */
    volatile uint32_t APB1ENR;       /* 0x40 */
    volatile uint32_t APB2ENR;       /* 0x44 */
} RCC_TypeDef;

#define RCC ((RCC_TypeDef *) RCC_BASE)

/* RCC bits */
#define RCC_CR_HSEON          (1UL << 16)
#define RCC_CR_HSERDY         (1UL << 17)
#define RCC_CR_PLLON          (1UL << 24)
#define RCC_CR_PLLRDY         (1UL << 25)

#define RCC_PLLCFGR_PLLSRC    (1UL << 22)

#define RCC_CFGR_SW_PLL       (2UL << 0)
#define RCC_CFGR_SWS_PLL      (2UL << 2)

#define RCC_AHB1ENR_GPIOBEN   (1UL << 1)
#define RCC_AHB1ENR_GPIODEN   (1UL << 3)
#define RCC_AHB1ENR_DMA1EN    (1UL << 21)

#define RCC_APB1ENR_USART3EN  (1UL << 18)
#define RCC_APB1ENR_PWREN     (1UL << 28)

/* GPIO */
#define GPIOB_BASE            (AHB1PERIPH_BASE + 0x0400UL)
#define GPIOD_BASE            (AHB1PERIPH_BASE + 0x0C00UL)

typedef struct {
    volatile uint32_t MODER;    /* 0x00 */
    volatile uint32_t OTYPER;   /* 0x04 */
    volatile uint32_t OSPEEDR;  /* 0x08 */
    volatile uint32_t PUPDR;    /* 0x0C */
    volatile uint32_t IDR;      /* 0x10 */
    volatile uint32_t ODR;      /* 0x14 */
    volatile uint32_t BSRR;     /* 0x18 */
    volatile uint32_t LCKR;     /* 0x1C */
    volatile uint32_t AFR[2];   /* 0x20-0x24 */
} GPIO_TypeDef;

#define GPIOB ((GPIO_TypeDef *) GPIOB_BASE)
#define GPIOD ((GPIO_TypeDef *) GPIOD_BASE)

/* USART3 on PD8 (TX) and PD9 (RX) */
#define USART3_BASE           (APB1PERIPH_BASE + 0x4800UL)

typedef struct {
    volatile uint32_t CR1;      /* 0x00 */
    volatile uint32_t CR2;      /* 0x04 */
    volatile uint32_t CR3;      /* 0x08 */
    volatile uint32_t BRR;      /* 0x0C */
    volatile uint32_t GTPR;     /* 0x10 */
    volatile uint32_t RTOR;     /* 0x14 */
    volatile uint32_t RQR;      /* 0x18 */
    volatile uint32_t ISR;      /* 0x1C */
    volatile uint32_t ICR;      /* 0x20 */
    volatile uint32_t RDR;      /* 0x24 */
    volatile uint32_t TDR;      /* 0x28 */
} USART_TypeDef;

#define USART3 ((USART_TypeDef *) USART3_BASE)

/* USART bits */
#define USART_CR1_UE          (1UL << 0)
#define USART_CR1_RE          (1UL << 2)
#define USART_CR1_TE          (1UL << 3)
#define USART_CR1_RXNEIE      (1UL << 5)
#define USART_CR3_DMAR        (1UL << 6)
#define USART_CR3_DMAT        (1UL << 7)

#define USART_ISR_TXE         (1UL << 7)
#define USART_ISR_TC          (1UL << 6)
#define USART_ISR_RXNE        (1UL << 5)

/* DMA */
#define DMA1_BASE             (AHB1PERIPH_BASE + 0x6000UL)

typedef struct {
    volatile uint32_t CR;       /* 0x00 */
    volatile uint32_t NDTR;     /* 0x04 */
    volatile uint32_t PAR;      /* 0x08 */
    volatile uint32_t M0AR;     /* 0x0C */
    volatile uint32_t M1AR;     /* 0x10 */
    volatile uint32_t FCR;      /* 0x14 */
} DMA_Stream_TypeDef;

typedef struct {
    volatile uint32_t LISR;     /* 0x00 */
    volatile uint32_t HISR;     /* 0x04 */
    volatile uint32_t LIFCR;    /* 0x08 */
    volatile uint32_t HIFCR;    /* 0x0C */
    DMA_Stream_TypeDef Stream[8]; /* 0x10+ */
} DMA_TypeDef;

#define DMA1 ((DMA_TypeDef *) DMA1_BASE)

/* DMA bits */
#define DMA_CR_EN             (1UL << 0)
#define DMA_CR_TCIE           (1UL << 4)
#define DMA_CR_MINC           (1UL << 10)
#define DMA_CR_DIR_P2M        (0UL << 6)
#define DMA_CR_DIR_M2P        (1UL << 6)

/* Flash */
#define FLASH_BASE            0x08000000UL
#define FLASH_ACR             (*(volatile uint32_t *)(0x40023C00UL))
#define FLASH_ACR_LATENCY_7WS (7UL << 0)
#define FLASH_ACR_PRFTEN      (1UL << 8)
#define FLASH_ACR_ARTEN       (1UL << 9)

/* PWR */
#define PWR_BASE              (APB1PERIPH_BASE + 0x7000UL)
#define PWR_CR1               (*(volatile uint32_t *)(PWR_BASE + 0x00))
#define PWR_CR1_VOS           (3UL << 14)  /* Voltage scale 1 */
#define PWR_CR1_ODEN          (1UL << 16)  /* Over-drive enable */
#define PWR_CSR1              (*(volatile uint32_t *)(PWR_BASE + 0x04))
#define PWR_CSR1_ODRDY        (1UL << 16)

/* System Control Block */
#define SCB_BASE              0xE000ED00UL
#define SCB_VTOR              (*(volatile uint32_t *)(SCB_BASE + 0x08))

/* SysTick */
#define SYSTICK_BASE          0xE000E010UL
typedef struct {
    volatile uint32_t CTRL;
    volatile uint32_t LOAD;
    volatile uint32_t VAL;
    volatile uint32_t CALIB;
} SysTick_TypeDef;

#define SysTick ((SysTick_TypeDef *) SYSTICK_BASE)

#define SYSTICK_CTRL_ENABLE   (1UL << 0)
#define SYSTICK_CTRL_TICKINT  (1UL << 1)
#define SYSTICK_CTRL_CLKSOURCE (1UL << 2)

/* Cortex-M7 processor and core peripherals */
#define __CM7_REV             0x0001U
#define __MPU_PRESENT         1U
#define __NVIC_PRIO_BITS      4U
#define __Vendor_SysTickConfig 0U
#define __FPU_PRESENT         1U
#define __ICACHE_PRESENT      1U
#define __DCACHE_PRESENT      1U

/* Simple delay */
static inline void delay_ms(uint32_t ms) {
    volatile uint32_t count = ms * 27000;  // Rough estimate at 216 MHz
    while (count--) {
        __asm__ volatile("nop");
    }
}

/* Simple UART transmit (blocking) */
static inline void uart_putc(char c) {
    while (!(USART3->ISR & USART_ISR_TXE));
    USART3->TDR = c;
}

static inline void uart_puts(const char* str) {
    while (*str) {
        uart_putc(*str++);
    }
}

#endif /* STM32F767XX_BAREMETAL_H */
