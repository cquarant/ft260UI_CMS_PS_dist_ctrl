#!/usr/bin/env python3

import ft
import struct
from ft_function import FT260_I2C_FLAG, FT260_STATUS

FT260_VID = 0x0403
FT260_PID = 0x6030

# Configuration
I2C_CLOCK_KHZ = 400
DEVICE_ADDRESS = 0x20  # Example: bPOL12V PS0
REGISTER_ADDRESS = 0x02  # Output register for PS0
RU_NUMBER = 0  # RU1–RU6 => 1–6 (use 0 to turn off all)
OPEN_SWITCH = True  # True = OFF (set bit); False = ON (clear bit)


def open_switch():
    # Open the FT260 device
    ft.open_ftlib()
    handle = ft.openFtAsI2c(FT260_VID, FT260_PID, I2C_CLOCK_KHZ)
    if handle is None:
        print("Failed to open FT260 I2C device.")
        return

    try:
        # Step 1: Read current register value
        ft.ftI2cWrite(handle, DEVICE_ADDRESS, FT260_I2C_FLAG.FT260_I2C_START,
                      bytes([REGISTER_ADDRESS]))
        (status, data_read_len, data, i2c_status) = ft.ftI2cRead(
            handle, DEVICE_ADDRESS, FT260_I2C_FLAG.FT260_I2C_START_AND_STOP, 1)

        if status != FT260_STATUS.FT260_OK.value or len(data) != 1:
            print("Failed to read output register.")
            return

        reg_val = data[0]

        # Step 2: Modify the bit for the desired RU
        if RU_NUMBER == 0:
            # Turn OFF all RUs
            reg_val |= 0x3F
        else:
            reg_val |= (1 << (RU_NUMBER - 1))  # Set bit to turn OFF

        # Step 3: Write the modified value back
        data_to_write = bytes([REGISTER_ADDRESS, reg_val])
        (status, written_len, write_buf, i2c_status) = ft.ftI2cWrite(
            handle, DEVICE_ADDRESS, FT260_I2C_FLAG.FT260_I2C_START_AND_STOP,
            data_to_write)

        if status == FT260_STATUS.FT260_OK.value:
            print(f"Successfully opened (turned OFF) RU{RU_NUMBER} on PS (device 0x{DEVICE_ADDRESS:X})")
        else:
            print("Failed to write output register.")

    finally:
        # Always close the device
        ft.close_device(handle)


if __name__ == "__main__":
    open_switch()
