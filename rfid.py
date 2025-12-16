import serial
import time
from aes import myAes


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
    def rfidCheck(self, data):
        result = 0x0000
        for _data in data:
            result ^= _data
        return result

    def isOk(self):
        return self.isConnected and self.ser

    def close(self):
        if self.ser is not None:
            self.ser.close()
        self.ser = None
        self.isConnected = False

    def send(self, data):#老版
        rfidCheckData = bytearray([0x00, 0x28, 0x12, 0x02, 0x00, 0x10])
        rfidCheckData.extend(data)
        crcData = self.rfidCheck(rfidCheckData)
        lastData = bytearray([0x02]) # 头
        lastData.extend(rfidCheckData) # 数据
        lastData.extend(crcData.to_bytes(1, 'little', signed=False)) # CRC
        lastData.extend(bytearray([0x03])) # 尾
        return self.ser.write(lastData)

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
        if data is b'':
            return None
        cmd = data[1]
        errId = data[2]
        if cmd == 0x90:
            return errId
        elif cmd == 0x10:
            return cmd

    def setWaitTime(self, seconds):
        self.waitTime = seconds

    def get(self):
        rfidCheckData = bytearray([0x00, 0x04, 0x11, 0x02, 0x00, 0x15])  # 起始地址，cmd+data长度，cmd（读），读块，起始块，块数量(0x21*int,84bytes)
        crcData = self.rfidCheck(rfidCheckData)
        getCmd = bytearray([0x02])
        getCmd.extend(rfidCheckData)
        getCmd.extend(crcData.to_bytes(1, 'little', signed=False))
        getCmd.extend(bytearray([0x03]))  #
        self.ser.write(getCmd)
        time.sleep(self.waitTime)
        #头部前缀（6字节） + 原Base64段 + 换行符 + 状态段 + 尾部后缀（2字节）
        data = self.ser.read_all()
        if data is b'':
            return None
        cmd = data[3]
        errId = data[4]
        if cmd == 0x01:
            return errId
        elif cmd == 0x11:
            return data[5:-2]
    def getUID(self):
        #sendData = bytearray([0x01,0x03, 0x20, 0x00, 0x00, 0x04,0x4F,0xC9])
        sendData = bytearray([0x02,0x00, 0x04, 0x11, 0x02, 0x00, 0x15,0x02,0x03])
        self.ser.write(sendData)
        time.sleep(self.waitTime)
        data = self.ser.read_all()
        return data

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
        if data is b'':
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
