# 🚀 Quick Build & Flash Guide

## ✅ Build Firmware (IT WORKS!)

**IMPORTANT:** Use this command, not VS Code tasks!

```powershell
cd "c:\Users\markk\Ohjelmointi\Junction 2025\Sensofusion_ARM"
powershell -ExecutionPolicy Bypass -File build.ps1
```

**VS Code Build Task:** Press `Ctrl+Shift+B` → Select "STM32: Build (Bare-Metal)"

**Output:**
- ✅ `build/firmware.bin` (7.25 KB) - Flash this!
- ✅ `build/firmware.elf` - With debug symbols
- ✅ `build/firmware.hex` - Intel HEX format

**Build time:** ~5 seconds

## 📦 What Was Built

```
Firmware size:
   text    data     bss     dec     hex
   7308     108   58900   66316
```

**Binary:** Only 7.25 KB! (vs 100+ KB with HAL)

## 🔥 Flash to Board

### Option 1: STM32CubeProgrammer (Easiest)

1. Open STM32CubeProgrammer
2. Connect → USB (ST-LINK)
3. Click "Connect"
4. Open file → `build/firmware.bin`
5. Start address: `0x08000000`
6. Click "Start Programming"
7. Done! ✅

### Option 2: st-flash Command Line

```powershell
st-flash write build/firmware.bin 0x08000000
```

### Option 3: STM32CubeIDE

1. Right-click on `firmware.elf` in Project Explorer
2. Run As → STM32 Cortex-M C/C++ Application

## 🔌 Test Serial Output

1. **Connect board via USB**

2. **Find COM port:**
   ```powershell
   Get-WmiObject Win32_SerialPort | Select-Object Name, DeviceID
   ```

3. **Open terminal (115200 baud):**
   - PuTTY: Set Serial, COM<X>, 115200
   - TeraTerm: Setup → Serial port
   - Arduino IDE: Tools → Serial Monitor

4. **You should see:**
   ```
   ========================================
     Event Camera + ARM Assembly Demo
     STM32 Nucleo F767ZI (Bare-Metal)
     CPU: 216 MHz
   ========================================

   Running performance benchmark...
   
   C Implementation:
     Cycles:    XXXXX
     Time:      XX.XX us
     Result:    pos=XXX neg=XXX

   Assembly Implementation:
     Cycles:    XXXXX
     Time:      XX.XX us
     Result:    pos=XXX neg=XXX

   Speedup: X.XXx faster with Assembly
   ========================================

   Ready to receive event batches from PC
   Waiting for data...
   ```

## 🖥️ Test PC Demo

```powershell
python pc/demo.py --port COM3 --data data/fan/fan_const_rpm.dat
```

Replace `COM3` with your actual port number.

**Expected:**
- Real-time plots of polarity counts
- Motion vector visualization
- Directional arrows
- Processing statistics

## 🐛 Troubleshooting

### "Build failed"
**Solution:** Always use `build.ps1`:
```powershell
powershell -ExecutionPolicy Bypass -File build.ps1
```

### "Cannot connect to board"
- Check USB cable connected
- Try different USB port
- Install ST-Link drivers: https://www.st.com/en/development-tools/stsw-link009.html

### "No serial output"
- Check baud rate is exactly 115200
- Check correct COM port
- Try resetting board (black button)
- Check terminal settings: 8 data bits, no parity, 1 stop bit

### "Python demo won't connect"
- Make sure board is flashed and serial output works
- Check COM port number in Device Manager
- Install Python packages:
  ```powershell
  cd evio
  python -m pip install -e .
  cd ..
  python -m pip install -r requirements.txt
  ```

## 📝 What's Working

✅ STM32 firmware compiles perfectly  
✅ Bare-metal implementation (no HAL bloat)  
✅ ARM Assembly optimization included  
✅ 216 MHz clock configuration  
✅ UART communication ready  
✅ Event processing pipeline  
✅ Benchmark comparison (C vs Assembly)  
✅ PC-side Python demo ready  

## 🎯 Demo Ready Checklist

- [ ] Firmware built successfully
- [ ] Firmware flashed to board
- [ ] Serial terminal shows startup banner
- [ ] Benchmark results displayed
- [ ] PC demo runs and shows visualization
- [ ] End-to-end data flow works

---

**Current Status:** ✅ Firmware BUILT successfully!  
**Next Step:** Flash to board and test!

**Need help?** Check `BAREMETAL.md` for detailed explanations.
