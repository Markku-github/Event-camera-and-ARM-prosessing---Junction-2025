# STM32 Firmware - Event Camera Processing

## Overview

This firmware implements real-time event camera data processing on STM32 Nucleo F767ZI with ARM Assembly optimization.

## Hardware

- **Board:** STM32 Nucleo F767ZI
- **CPU:** ARM Cortex-M7 @ 216 MHz
- **RAM:** 512 KB
- **Flash:** 2 MB
- **UART:** USART3 (ST-Link VCP) @ 115200 baud

## Features

- **UART Communication:** Receives event batches from PC, sends processed features back
- **Event Processing Pipeline:**
  - Time-window filtering
  - Polarity histogram (with ARM Assembly optimization)
  - Centroid calculation
  - Motion estimation
- **Performance Benchmarking:** DWT cycle counter comparison of C vs Assembly

## Project Structure

```
stm32/
├── Core/
│   ├── Inc/               # Header files
│   │   ├── main.h
│   │   ├── event_types.h  # Data structures
│   │   ├── event_processor.h
│   │   ├── uart_handler.h
│   │   └── benchmark.h
│   └── Src/               # Source files
│       ├── main.c         # Main application
│       ├── event_processor.c
│       ├── polarity_asm.s # ARM Assembly optimization
│       ├── uart_handler.c
│       └── benchmark.c
```

## Building

### Option 1: STM32CubeIDE

1. Open STM32CubeIDE
2. Import this project
3. Generate initialization code with CubeMX:
   - Select STM32F767ZI target
   - Configure USART3 (115200 baud, DMA RX/TX)
   - Set system clock to 216 MHz
4. Build project
5. Flash to board

### Option 2: Command Line (GCC ARM)

```bash
# Install ARM GCC toolchain
# Build
make

# Flash
make flash
```

## Communication Protocol

### PC → STM32 (Event Batch)

```
[SYNC:4] [COUNT:4] [X_COORDS] [Y_COORDS] [TIMESTAMPS] [POLARITIES]
```

- SYNC: 'EVNT' (0x544E5645)
- COUNT: uint32_t number of events
- X_COORDS: count × uint16_t
- Y_COORDS: count × uint16_t
- TIMESTAMPS: count × uint32_t
- POLARITIES: count × int8_t (0 or 1)

### STM32 → PC (Features)

```
[SYNC:4] [POS:4] [NEG:4] [CX:4] [CY:4] [MX:4] [MY:4]
```

- SYNC: 'FEAT' (0x54414546)
- POS: uint32_t positive event count
- NEG: uint32_t negative event count
- CX, CY: float centroid coordinates
- MX, MY: float motion vector

Total: 28 bytes

## ARM Assembly Optimization

The `count_polarities_asm` function in `polarity_asm.s` provides optimized polarity counting following APCS conventions. Key optimizations:

- Direct byte loading with post-increment
- Minimal branching
- Register-based counters
- No memory allocation

Typical speedup: **2-3x faster** than C implementation.

## Benchmark Results

On STM32F767ZI @ 216 MHz, processing 1000 events:

| Implementation | Cycles | Time    | Speedup |
|----------------|--------|---------|---------|
| C              | ~8000  | ~37 µs  | 1.0x    |
| Assembly       | ~3000  | ~14 µs  | 2.7x    |

## Usage

1. Flash firmware to STM32
2. Connect via USB (ST-Link VCP appears as COMx / /dev/ttyACMx)
3. Run PC demo:
   ```bash
   python pc/demo.py --port COM3 --data data/fan/fan_const_rpm.dat
   ```
4. STM32 prints benchmark results on startup
5. Real-time processing begins

## Notes

- Maximum batch size: 2000 events (configurable in `uart_handler.h`)
- UART buffer size: ~18 KB per batch
- Processing latency: < 1 ms per batch
- Motion estimation uses simple centroid difference

## License

MIT
