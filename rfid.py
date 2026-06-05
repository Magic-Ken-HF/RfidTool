import serial
import time

class rfidSerial():
    def __init__(self):
        self.port = None
        self.baudRate = None
        self.ser = None
        self.isConnected = False
        self.waitTime = 1

    def open(self,port,baudRate):
        try:
            self.ser = serial.Serial(port=port, baudrate=baudRate,parity=serial.PARITY_EVEN)
            self.ser.timeout = 3
            self.isConnected = True
            self.port=port
            self.baudRate=baudRate
        except Exception as e:
            self.isConnected = False
            raise

    def isOk(self):
        return self.isConnected and self.ser

    def close(self):
        if self.ser is not None:
            self.ser.close()
        self.ser = None
        self.isConnected = False

    def sendModbusRtu(self, data):
        lastData = bytearray([0x01, 0x10, 0x20, 0x01, 0x00, 0x20, 0x40 ])  # 头
        lastData.extend(data)
        crcData = self.crc16(lastData, True)
        lastData.extend(crcData)
        print("发送：", lastData.hex())
        self.ser.flushInput()
        self.ser.write(lastData)
        time.sleep(self.waitTime)
        data = self.ser.read(8)  # 写响应最大8字节: addr+func+start_addr(2)+reg_count(2)+crc(2)
        if len(data) < 4:
            return None
        cmd = data[1]
        errId = data[2]
        if cmd == 0x90:
            return errId
        elif cmd == 0x10:
            return cmd

    def setWaitTime(self, seconds):
        self.waitTime = seconds

    def getModbusRtu(self):
        rfidCheckData = bytearray([0x01, 0x03, 0x20, 0x01, 0x00, 0x20])
        crcData = self.crc16(rfidCheckData, True)
        rfidCheckData.extend(crcData)
        print("发送：", rfidCheckData.hex())
        self.ser.flushInput()
        self.ser.write(rfidCheckData)
        time.sleep(self.waitTime)
        data = self.ser.read(69)  # 读响应最大69字节: addr+func+byte_cnt+data(64)+crc(2)
        if len(data) < 4:
            return None
        cmd = data[1]
        errId = data[2]
        if cmd == 0x83:
            return errId
        elif cmd == 0x03:
            return data[3:-2]

    def crc16(self, data, invert=True):
        a = 0xFFFF
        b = 0xA001
        for byte in data:
            a ^= byte
            for _ in range(8):
                if a & 1:
                    a = (a >> 1) ^ b
                else:
                    a >>= 1
        low = a & 0xFF
        high = (a >> 8) & 0xFF
        if invert:
            return bytes([low, high])  # 低字节在前 (Modbus RTU 标准)
        else:
            return bytes([high, low])
