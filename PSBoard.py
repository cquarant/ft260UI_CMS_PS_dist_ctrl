import ft
from ft_function import FT260_I2C_FLAG, FT260_I2C_STATUS, FT260_STATUS

FT260_Vid = 0x0403
FT260_Pid = 0x6030


class PSBoard:
    def __init__(self):
        self.i2c_handle = None
        self.clock = 400
        self.slave_address = 0x7F

    def get_status(self):
        return self.i2c_handle
    
    def msg_info(self, message):
        print(f"[INFO] {message}")

    def msg_error(self, message):
        print(f"[ERROR] {message}")

    def msg_warning(self, message):
        print(f"[WARNING] {message}")

    def open(self):
        ft.open_ftlib()
        if self.i2c_handle is not None:
            raise Exception(
                "Device already opened. Action to open it twice should be disabled"
            )

        if not ft.find_device_in_paths(FT260_Vid, FT260_Pid):
            self.msg_error("No FT260 device found. Check USB connection")
            return True

        self.i2c_handle = ft.openFtAsI2c(FT260_Vid, FT260_Pid, int(self.clock))

        if self.i2c_handle is None:
            self.msg_error("Error opening I2C")
            return True

        self.msg_info("FT260 opened correctly")
        return False

    def close(self):
        if self.i2c_handle is not None:
            ft.close_device(self.i2c_handle)
            self.i2c_handle = None
            self.msg_info("FT260 closed correctly")
        else:
            raise Exception(
                "Device is not opened. Action to close it twice should be disabled."
            )

    def read_reg(self, dev_addr, reg_addr):
        if self.i2c_handle is None:
            self.msg_error("I2C device not opened")
            return None, True

        ft.ftI2cWrite(
            self.i2c_handle,
            dev_addr,
            FT260_I2C_FLAG.FT260_I2C_START,
            int.to_bytes(reg_addr, 1, "big"),
        )
        # Register address is send. Can now retrieve register data
        (ft_status, data_real_read_len, readData, status) = ft.ftI2cRead(
            self.i2c_handle, dev_addr, FT260_I2C_FLAG.FT260_I2C_START_AND_STOP, 1
        )
        error = False
        if data_real_read_len != len(readData):
            self.msg_error(
                "Read {} bytes from ft260 lib, but {} bytes are in buffer".format(
                    data_real_read_len, len(readData)
                )
            )
            error = True
        if not ft_status == FT260_STATUS.FT260_OK.value:
            self.msg_error(
                "FTLib status: {}, FT260 status: 0x{:X}".format(ft_status, status)
            )
            error = True

        if not len(readData) == 0:
            reg_val = int.from_bytes(readData, "big")
        else:
            reg_val = None
        return reg_val, error

    def write_reg(self, dev_addr, reg_addr, reg_val):
        if self.i2c_handle is None:
            return
        (ft_status, data_real_write_len, writeData, status) = ft.ftI2cWrite(
            self.i2c_handle,
            dev_addr,
            FT260_I2C_FLAG.FT260_I2C_START_AND_STOP,
            bytes(bytearray((reg_addr, reg_val))),
        )
        error = True
        if data_real_write_len != len(writeData):
            self.msg_error(
                "Wrote {} bytes from ft260 lib, but {} bytes are in buffer. ft_status {}, status 0x{:X}".format(
                    data_real_write_len, len(writeData), ft_status, status
                )
            )
        elif not ft_status == FT260_STATUS.FT260_OK.value:
            self.msg_error("Write error : %s" % ft_status)
        else:
            error = False
        return error

    def write_verify_reg(self, dev_addr, reg_addr, reg_val):
        error = self.write_reg(dev_addr, reg_addr, reg_val)
        if error:
            self.msg_error(
                "Error writing register 0x{:X} on device 0x{:X}".format(
                    reg_addr, dev_addr
                )
            )
            return True
        (reg_val_read, error) = self.read_reg(dev_addr, reg_addr)
        if error:
            self.msg_error(
                "Error reading register 0x{:X} on device 0x{:X}".format(
                    reg_addr, dev_addr
                )
            )
            return True
        else:
            if reg_val_read != reg_val:
                self.msg_error(
                    "Error verifying register 0x{:X} on device 0x{:X}. Wrote 0x{:X}. got 0x{:X}".format(
                        reg_addr, dev_addr, reg_val, reg_val_read
                    )
                )
                return True
        return False

    def ru_on_off(self, on: bool, ps: int, ru):
        if ru == 0:
            ru_str = "ALL RUs"
        else:
            ru_str = "RU{}".format(ru)
        # print(
        #     "Setting PS{} switch of {} to {}".format(ps, ru_str, "ON" if on else "OFF")
        # )
        map_dev_ps = (0x20, 0x20, 0x21)
        map_reg_ps = (0x02, 0x03, 0x02)
        dev = map_dev_ps[ps]
        reg = map_reg_ps[ps]
        (val, error) = self.read_reg(dev, reg)

        # if ru != 0:
        #     print("RU current val", (val >> ru - 1) & 0b1)

        if error:
            self.msg_error("Error while reading output register. PS{}".format(ps))
            return error
        if ru == 0:
            list_ru = range(self.ru_n)
        else:
            list_ru = range(ru - 1, ru)
        for i in list_ru:
            if on:
                val &= ~(0x1 << i)
            else:
                val |= 0x1 << i
        error = self.write_verify_reg(dev, reg, val)
        warning = False
        if error:
            self.msg_error(
                "Error during RU on/off command. PS{} {} - ON = {}".format(
                    ps, ru_str, on
                )
            )
        if ps == 2:
            (latch_val, error) = self.read_reg(dev, 0x1)
            if error:
                self.msg_error("Error reading latched value")
                return error
            if (latch_val & 0x3F) != (~val & 0x3F):
                self.msg_warning(
                    "ALDO input power supply is on, cannot change switch settings"
                )
                self.msg_warning(
                    "First switch off the input power supply, then change switch settings"
                )
                warning = True
                error = self.write_verify_reg(
                    dev, reg, val & 0xC0 | (~latch_val & 0x3F)
                )
                if error:
                    self.msg_error("Error writing back latched value")
        else:
            latch_val = ~val

        if not warning:
            self.msg_info(
                "PS{} switch of {} correctly set to {}".format(
                    ps, ru_str, "ON" if on else "OFF"
                )
            )
        return error


def stream_reader(stream, buffer, prefix=""):
    for line in iter(stream.readline, b""):
        decoded_line = line.decode(errors="replace")
        print(prefix + decoded_line, end="")  # Stampa a schermo
        buffer.append(decoded_line)  # Salva in lista
    stream.close()


def turn_lv_on():
    proc = subprocess.Popen(
        f"cd {HV_script_path}; ./setLV.py --on; cd -",
        shell=True,
    )
    proc.wait()


def turn_lv_off():
    proc = subprocess.Popen(
        f"cd {HV_script_path}; ./setLV.py --off; cd -",
        shell=True,
    )
    proc.wait()


def turn_hv_on():
    proc = subprocess.Popen(
        f"cd {HV_script_path}; ./setHV.py --on; cd -",
        shell=True,
    )
    proc.wait()


def turn_hv_off():
    proc = subprocess.Popen(
        f"cd {HV_script_path}; ./setHV.py --off; cd -",
        shell=True,
    )
    proc.wait()


def turn_tecs_on():
    proc = subprocess.Popen(
        f"cd {HV_script_path}; ./setTEC.py --on; cd -",
        shell=True,
    )
    proc.wait()


def turn_tecs_off():
    proc = subprocess.Popen(
        f"cd {HV_script_path}; ./setTEC.py --off; cd -",
        shell=True,
    )
    proc.wait()


def turn_led_on():
    proc = subprocess.Popen(
        f"cd {HV_script_path}; ./setLED.py --on; cd -",
        shell=True,
    )
    proc.wait()


def turn_led_off():
    proc = subprocess.Popen(
        f"cd {HV_script_path}; ./setLED.py --off; cd -",
        shell=True,
    )
    proc.wait()


def turn_pb_tecs_on(RU):
    psboard.ru_on_off(True, 1, RU + 1)  # Turn on PS (TECs) for RU


def turn_pb_tecs_off(RU):
    psboard.ru_on_off(False, 1, RU + 1)  # Turn on PS (TECs) for RU


def turn_pb_lv_on(RU):
    psboard.ru_on_off(True, 0, RU + 1)  # Turn on PS (low voltage) for RU


def turn_pb_lv_off(RU):
    psboard.ru_on_off(False, 0, RU + 1)  # Turn off PS (low voltage) for RU


def turn_pb_hv_on(RU):
    psboard.ru_on_off(True, 2, RU + 1)  # Turn on PS (high voltage) for RU


def turn_pb_hv_off(RU):
    psboard.ru_on_off(False, 2, RU + 1)  # Turn off PS (high voltage) for RU
