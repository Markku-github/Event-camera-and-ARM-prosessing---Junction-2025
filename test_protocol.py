#!/usr/bin/env python3
"""
Simple test to send a few batches to STM32 and verify response.
"""

import serial
import struct
import time
import sys

def test_stm32_protocol(port='COM9', num_batches=5):
    """Send test batches and verify STM32 responds."""
    
    print("=" * 60)
    print("STM32 Protocol Test")
    print("=" * 60)
    print(f"\nPort: {port}")
    print(f"Batches to send: {num_batches}\n")
    
    try:
        # Connect
        ser = serial.Serial(port, 115200, timeout=1)
        time.sleep(2)  # Wait for STM32 reset
        print("✓ Connected")
        
        # Flush startup messages
        ser.reset_input_buffer()
        ser.reset_output_buffer()
        time.sleep(0.5)
        
        # Read any startup text
        startup = ser.read(ser.in_waiting)
        if startup:
            print(f"\nStartup message:\n{startup.decode('utf-8', errors='ignore')}")
        
        print("\n" + "=" * 60)
        print("Sending test batches...")
        print("=" * 60)
        
        success_count = 0
        
        for batch_num in range(1, num_batches + 1):
            print(f"\nBatch {batch_num}:")
            
            # Create dummy event data (10 events)
            count = 10
            
            # Send SYNC marker (little-endian 0x544E5645)
            sync = struct.pack('<I', 0x544E5645)
            ser.write(sync)
            print(f"  Sent SYNC: 0x544E5645")
            
            # Send count
            count_bytes = struct.pack('<I', count)
            ser.write(count_bytes)
            print(f"  Sent COUNT: {count}")
            
            # Send dummy data (X, Y, T, P for each event)
            # X coords (uint16)
            for i in range(count):
                ser.write(struct.pack('<H', 100 + i * 10))
            
            # Y coords (uint16)
            for i in range(count):
                ser.write(struct.pack('<H', 200 + i * 5))
            
            # Timestamps (uint32)
            for i in range(count):
                ser.write(struct.pack('<I', i * 1000))
            
            # Polarities (int8)
            for i in range(count):
                ser.write(struct.pack('b', 1 if i % 2 == 0 else 0))
            
            print(f"  Sent {count} events ({count * 9} bytes)")
            
            # Wait for processing
            time.sleep(0.1)
            
            # Try to receive response
            available = ser.in_waiting
            if available > 0:
                print(f"  ✓ Response available: {available} bytes")
                
                # Read sync
                sync_bytes = ser.read(4)
                if len(sync_bytes) == 4:
                    sync_val = struct.unpack('<I', sync_bytes)[0]
                    if sync_val == 0x54414546:
                        print(f"  ✓ Got FEAT sync")
                        
                        # Read features (24 bytes)
                        data = ser.read(24)
                        if len(data) == 24:
                            pos, neg, cx, cy, mx, my = struct.unpack('<IIffff', data)
                            print(f"  ✓ Features: pos={pos}, neg={neg}")
                            print(f"    Centroid: ({cx:.1f}, {cy:.1f})")
                            print(f"    Motion: ({mx:.1f}, {my:.1f})")
                            success_count += 1
                        else:
                            print(f"  ✗ Incomplete data: {len(data)} bytes")
                    else:
                        print(f"  ✗ Wrong sync: 0x{sync_val:08X}")
                else:
                    print(f"  ✗ Incomplete sync: {len(sync_bytes)} bytes")
            else:
                print(f"  ✗ No response")
        
        print("\n" + "=" * 60)
        print(f"Results: {success_count}/{num_batches} batches successful")
        print("=" * 60)
        
        ser.close()
        
        if success_count == num_batches:
            print("\n✓✓✓ ALL TESTS PASSED! ✓✓✓")
            print("\nSTM32 protocol is working correctly!")
            print("You can now run the full demo:")
            print("  python pc/demo.py --port COM9 --data ../data/fan/fan_const_rpm.dat --batch-size 20")
            return True
        else:
            print(f"\n✗ Only {success_count} batches succeeded")
            return False
            
    except Exception as e:
        print(f"\n✗ Error: {e}")
        import traceback
        traceback.print_exc()
        return False

if __name__ == "__main__":
    port = sys.argv[1] if len(sys.argv) > 1 else 'COM9'
    test_stm32_protocol(port, num_batches=5)
