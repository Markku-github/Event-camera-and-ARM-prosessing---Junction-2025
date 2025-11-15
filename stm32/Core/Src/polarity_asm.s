/**
 * @file polarity_asm.s
 * @brief ARM Assembly optimized polarity counting
 * 
 * Function: count_polarities_asm
 * Counts positive (ON) and negative (OFF) events from polarity array
 * 
 * ARM Procedure Call Standard (APCS):
 * - r0: pointer to polarity array (int8_t*, input)
 * - r1: count (uint32_t, input)
 * - Returns PolarityCounts_t as two uint32_t values:
 *   r0 = positive count
 *   r1 = negative count
 *   
 * Note: Struct return follows AAPCS - first two words returned in r0, r1
 */

    .syntax unified
    .cpu cortex-m7
    .thumb
    .text
    .align 2
    .global count_polarities_asm
    .type count_polarities_asm, %function

count_polarities_asm:
    // Input: r0 = polarity array pointer, r1 = count
    // Output: r0 = positive count, r1 = negative count
    
    PUSH    {r4, r5, r6, lr}        // Save registers
    
    // Initialize counters
    MOVS    r2, #0                  // r2 = positive_count = 0
    MOVS    r3, #0                  // r3 = negative_count = 0
    
    // Check if count is zero
    CMP     r1, #0
    BEQ     done                    // If count == 0, return
    
    // r0 = array pointer (input)
    // r1 = remaining count
    // r2 = positive count
    // r3 = negative count
    // r4 = temporary for loaded value
    
loop:
    LDRB    r4, [r0], #1            // Load byte from array, post-increment pointer
    
    CMP     r4, #0                  // Compare with 0
    BEQ     is_negative             // If polarity == 0, it's negative
    
is_positive:
    ADDS    r2, r2, #1              // positive_count++
    B       loop_continue
    
is_negative:
    ADDS    r3, r3, #1              // negative_count++
    
loop_continue:
    SUBS    r1, r1, #1              // count--
    BNE     loop                    // If count != 0, continue loop
    
done:
    // Prepare return values (AAPCS struct return)
    MOV     r0, r2                  // r0 = positive count
    MOV     r1, r3                  // r1 = negative count
    
    POP     {r4, r5, r6, pc}        // Restore registers and return

    .size count_polarities_asm, .-count_polarities_asm
