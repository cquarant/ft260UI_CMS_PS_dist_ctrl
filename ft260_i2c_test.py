#!/usr/bin/env python3

from smbus2 import SMBus, i2c_msg
import sys

BUS_NUM = 13
ADDR = 0x50

def test_raw_read(register):
    print(f"\nTesting raw I2C read from reg 0x{register:02X}")

    try:
        with SMBus(BUS_NUM) as bus:
            write = i2c_msg.write(ADDR, [register])
            read = i2c_msg.read(ADDR, 1)

            bus.i2c_rdwr(write, read)

            value = list(read)[0]
            print(f"SUCCESS: Read value 0x{value:02X}")
            return True

    except Exception as e:
        print("FAILED:", e)
        return False


def test_smbus_read_byte_data(register):
    print(f"\nTesting SMBus read_byte_data from reg 0x{register:02X}")

    try:
        with SMBus(BUS_NUM) as bus:
            value = bus.read_byte_data(ADDR, register)
            print(f"SUCCESS: Read value 0x{value:02X}")
            return True

    except Exception as e:
        print("FAILED:", e)
        return False


if __name__ == "__main__":

    print("=== FT260 I2C Diagnostic Test ===")

    print("\n1) Testing SMBus read_byte_data()")
    test_smbus_read_byte_data(2)

    print("\n2) Testing RAW i2c_rdwr()")
    test_raw_read(2)

    print("\nDone.")
