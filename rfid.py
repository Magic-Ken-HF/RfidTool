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
        lastData.extend(bytearray([int(crcData[0:2], 16), int(crcData[2:4], 16)]))
        print("发送：", lastData.hex())
        self.ser.flushInput()
        sss=self.ser.write(lastData)
        aa=bin(sss)
        time.sleep(self.waitTime)
        data = self.ser.read_all()
        if data == b'':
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
        rfidCheckData = bytearray([0x01, 0x03, 0x20, 0x01, 0x00, 0x2A])
        # 设备号:0x01
        # cmd（读）:0x03
        # 寄存器地址，寄存器地址读标签块）：0x8000
        # 寄存器数量:0x002A (short长度) :84Bytes
        crcData = self.crc16(rfidCheckData, True)
        rfidCheckData.extend(bytearray([int(crcData[0:2], 16), int(crcData[2:4], 16)]))
        print("发送：", rfidCheckData.hex())
        self.ser.flushInput()
        self.ser.write(rfidCheckData)
        time.sleep(self.waitTime)
        data = self.ser.read_all()
        if data == b'':
            return None
        cmd = data[1]
        errId = data[2]
        if cmd == 0x83:
            return errId
        elif cmd == 0x03:
            return data[3:-2]

    def crc16(self,x, invert):
        """
        crc16校验， 返回4个长度的字符串
        :param x:
        :param invert:
        :return:
        """
        a = 0xFFFF
        b = 0xA001
        for byte in x:
            a ^= byte
            for i in range(8):
                last = a % 2
                a >>= 1
                if last == 1:
                    a ^= b
        s = hex(a).upper()
        s = s[0:2] + '0' * (6 - len(s)) + s[2:]
        return s[2:4] + s[4:6] if not invert else s[4:6] + s[2:4]
