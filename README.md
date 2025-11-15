# Event Camera + ARM Tech Challenge

This project combines Sensofusion's Event Camera challenge with the ARM Tech Challenge into a single hybrid system demonstrating real-time event processing with ARM Assembly optimization.

## System Overview

The system consists of two main components:

### PC-Side Pipeline (Python)
- Loads event-camera data using the `evio` library
- Streams event batches to STM32 via UART
- Receives processed features from STM32
- Provides real-time visualization of results

### STM32-Side Pipeline (C + ARM Assembly)
- Receives event batches via UART
- Processes events in real-time:
  - Time-window filtering
  - Polarity histogram (ARM Assembly optimized)
  - Simple motion estimation
- Returns compact feature summaries
- **ARM Assembly optimization** for performance-critical polarity counting

## Quick Start

### Prerequisites

1. **Python 3.8+** with pip
2. **STM32F401RE** board
3. **evio library** (included as submodule or clone from https://github.com/ahtihelminen/evio)

### Running the Demo

1. Install Python dependencies:
```bash
pip install -r requirements.txt
```

2. Flash the STM32 firmware (see `stm32/README.md`)

3. Connect STM32 board via USB

4. Run the demo:
```bash
python pc/demo.py --port COM3 --data data/fan/fan_const_rpm.dat
```

The demo will immediately start streaming event data and displaying real-time results.

## ARM Assembly Optimization

The polarity histogram counting function is implemented in pure ARM Assembly following APCS conventions. On startup, the STM32 prints cycle-count benchmarks comparing:
- C implementation
- Assembly implementation

This demonstrates significant performance improvement for the hot-path operation.

## Data Format

Event data is loaded from `.dat` files using the evio library. Each event contains:
- `x_coords` (uint16)
- `y_coords` (uint16)
- `timestamps` (int64, microseconds)
- `polarities` (int8, 0=OFF, 1=ON)

## Project Structure

```
├── pc/                 # Python PC-side code
│   ├── event_loader.py
│   ├── uart_comm.py
│   ├── visualizer.py
│   └── demo.py
├── stm32/              # STM32 firmware
│   ├── Core/
│   ├── Src/
│   └── Inc/
├── data/               # Event camera datasets
│   └── fan/
├── requirements.txt
└── README.md
```

## Dependencies

- Python: numpy, pyserial, matplotlib, evio
- STM32: STM32CubeIDE, HAL drivers

## License

MIT

## Authors

Junction 2025 Hackathon Team
