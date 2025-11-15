#!/usr/bin/env python3
"""Test STM32 serial output after firmware flash."""

import serial
import time
import sys

port = 'COM9'
baudrate = 115200

print("Testing STM32 serial output...")
print(f"Port: {port}, Baud: {baudrate}\n")

try:
    with serial.Serial(port, baudrate, timeout=0.5) as ser:
        print("✓ Connected")
        print("\nWaiting for data (10 seconds)...\n")
        print("=" * 60)
        
        start = time.time()
        data_received = False
        
        while (time.time() - start) < 10:
            if ser.in_waiting > 0:
                try:
                    data = ser.read(ser.in_waiting)
                    print(data.decode('utf-8', errors='replace'), end='', flush=True)
                    data_received = True
                except:
                    print(f"[Raw: {data.hex()}]", end='', flush=True)
            time.sleep(0.05)
        
        print("\n" + "=" * 60)
        
        if data_received:
            print("\n✓ SUCCESS! Data received from STM32")
            print("\nNext: Run full demo with:")
            print("  python pc/demo.py --port COM9 --data data/fan/fan_const_rpm.dat")
        else:
            print("\n✗ No data received")
            print("\nTroubleshooting:")
            print("1. Check that green LED (PB0) is blinking on board")
            print("2. Press black RESET button and run test again")
            print("3. Verify flash was successful")
            
except Exception as e:
    print(f"\n✗ Error: {e}")
    sys.exit(1)
