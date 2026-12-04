#!/usr/bin/env python3

import ft
from ft_function import FT260_STATUS, FT260_I2C_FLAG
import time

# Constants
FT260_VID = 0x0403
FT260_PID = 0x6030

# Map of devices and their status registers
PS_MAP = [
    {"name": "bPOL12V", "dev": 0x20, "reg": 0x02, "invert": True},
    {"name": "TEC",     "dev": 0x20, "reg": 0x03, "invert": True},
    {"name": "ALDO",    "dev": 0x21, "reg": 0x01, "invert": False}
]

def open_device():
    ft.open_ftlib()
    if not ft.find_device_in_paths(FT260_VID, FT260_PID):
        raise RuntimeError("No FT260 device found. Check USB connection.")
    handle = ft.openFtAsI2c(FT260_VID, FT260_PID, 400)  # 400 kbps
    if handle is None:
        raise RuntimeError("Failed to open I2C device.")
    return handle

def read_register(handle, dev_addr, reg_addr):
    ft.ftI2cWrite(handle, dev_addr, FT260_I2C_FLAG.FT260_I2C_START,
                  int.to_bytes(reg_addr, 1, 'big'))
    ft_status, read_len, read_data, status = ft.ftI2cRead(
        handle, dev_addr, FT260_I2C_FLAG.FT260_I2C_START_AND_STOP, 1)
    if ft_status != FT260_STATUS.FT260_OK.value or read_len != 1:
        return None
    return int.from_bytes(read_data, 'big')

def print_switch_status():
    handle = open_device()
    print("Reading switch status...")
    for ps in PS_MAP:
        reg_val = read_register(handle, ps["dev"], ps["reg"])
        if reg_val is None:
            print(f"[{ps['name']}] ERROR reading register 0x{ps['reg']:02X}")
            continue
        if ps["invert"]:
            reg_val = ~reg_val & 0x3F  # Only lowest 6 bits for 6 RUs
        print(f"[{ps['name']}] Status Register: 0x{reg_val:02X}")
        for i in range(6):
            state = "ON" if (reg_val >> i) & 1 else "OFF"
            print(f"  RU{i+1}: {state}")
    ft.close_device(handle)

if __name__ == "__main__":
    print_switch_status()
