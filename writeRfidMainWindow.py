import base64
import sys
from logging import exception

from PyQt5 import QtWidgets
from PyQt5.QtWidgets import QMessageBox, QApplication, QListView

from rfid import rfidSerial
from writeRfidMainWindow_ui import Ui_WrideRfidMainWindow
import json
import os
from pathlib import Path
'''
从0字节开始，RFID芯片内容，前26字节是加密内容，26 27字节是省份，28 29字节是拨片类型，0表示cd3，1表示cd4，2表示cd8，第52字节开始是写入的样本码。注意读写长度要2字节单位，注意大小端区别。你改完了记得对比一下旧的拨片。
'''
provinces=[]
code=[]
glassType=[]
class WrideRfidMainWindow(QtWidgets.QMainWindow, Ui_WrideRfidMainWindow):
    def __init__(self):
        """初始化主窗口"""
        super().__init__()
        self.setupUi(self)
        self.jHandler = JsonFileHandler(self.get_config_path())
        self.switch=False
        self.writeData=None
        self.wrIsOk=False
        self.config = {}
        self.glass_id=0
        self.init_ui()
        self.init_signal()
        self.rfid=rfidSerial()
        self.connectRfid()

    def init_ui(self):
        if not self.jHandler.read_data():
            self.config={
                'provinces':'0',
                'code':'0',
                'port':'0',
                'b_rate':'0',
                'delay':'0',
                'glass_id':'0',
            }
            self.jHandler.write_data(self.config)
        try:
            self.config = self.jHandler.read_data()
            self.glass_id = int(self.config['glass_id'])
        except Exception as e:
            self.config = {
                'provinces': '0',
                'code': '0',
                'port': '0',
                'b_rate': '0',
                'delay': '0',
                'glass_id': '0',
            }
            self.jHandler.write_data(self.config)



        # 省份列表（可从数据库/文件中读取）
        global provinces
        provinces = [
            "北京市", "上海市", "天津市", "重庆市",
            "河北省", "山西省", "辽宁省", "吉林省", "黑龙江省",
            "江苏省", "浙江省", "安徽省", "福建省", "江西省", "山东省",
            "河南省", "湖北省", "湖南省", "广东省", "海南省",
            "四川省", "贵州省", "云南省", "陕西省", "甘肃省", "青海省", "台湾省",
            "内蒙古自治区", "广西壮族自治区", "宁夏回族自治区", "新疆维吾尔自治区", "西藏自治区",
            "香港特别行政区", "澳门特别行政区"
        ]
        global code
        code =["CD3","CD4","CD8"]
        global glassType
        glassType = ["正常玻片", "质控片"]
        port = ["COM1","COM2","COM3","COM4","COM5","COM6","COM7","COM8"]
        b_rate=["9600","19200","38400","57600","115200","230400","460800","96000"]
        delay=["1","2","3","4","5","6","7","8","9"]

        # 清空并添加数据到下拉框
        self.comboBoxProvince.clear()
        self.comboBoxProvince.addItems(provinces)
        self.comboBoxProvince.setCurrentIndex(int(self.config.get("provinces")))

        self.comboBoxCode.clear()
        self.comboBoxCode.addItems(code)
        self.comboBoxCode.setCurrentIndex(int(self.config.get("code")))

        self.comboBoxGlassType.clear()
        self.comboBoxGlassType.addItems(glassType)
        self.comboBoxGlassType.setCurrentIndex(0)

        self.comboBoxPort.clear()
        self.comboBoxPort.addItems(port)
        self.comboBoxPort.setCurrentIndex(int(self.config.get("port")))

        self.comboBoxBRate.clear()
        self.comboBoxBRate.addItems(b_rate)
        self.comboBoxBRate.setCurrentIndex(int(self.config.get("b_rate")))

        self.comboBoxDelay.clear()
        self.comboBoxDelay.addItems(delay)
        self.comboBoxDelay.setCurrentIndex(int(self.config.get("delay")))

        self.textBrowserShow.setStyleSheet('font-size: 15px ')

        self.comboBoxGlassTypeCheck.clear()
        self.comboBoxGlassTypeCheck.addItems(code)

        bigComboBox = [self.comboBoxProvince, self.comboBoxCode, self.comboBoxGlassType,
                       self.comboBoxPort, self.comboBoxBRate, self.comboBoxDelay,self.comboBoxGlassTypeCheck]
        for comboBox in bigComboBox:
            comboBox.setView(QListView())
            comboBox.setStyleSheet('font-size: 25px ')
    def init_signal(self):
        self.pushButtonConnect.clicked.connect(self.connectRfid)
        self.pushButtonCreate.clicked.connect(self.createRfid)
        self.pushButtonWrite.clicked.connect(self.write2Rfid)
        self.pushButtonRead.clicked.connect(self.readRfid)
        self.pushButtonOneButton.clicked.connect(self.OneButton)
        self.pushButtonCheckType.clicked.connect(self.checkType)
    def connectRfid(self):
        try:
            if self.switch:
                self.switch=False
                self.rfid.close()
                self.labelState.setText("关")
                self.labelState.setStyleSheet("background-color: rgb(255, 0, 0);")
            else:
                self.switch=True
                self.rfid.open(self.comboBoxPort.currentText(), int(self.comboBoxBRate.currentText()))
                self.labelState.setText("开")
                self.labelState.setStyleSheet("background-color: rgb(0, 255, 0);")
                self.textBrowserShow.append(f'已打开设备，端口：{self.comboBoxPort.currentText()}。波特率：{self.comboBoxBRate.currentText()}')
        except Exception as e:
            QMessageBox.critical(self,"错误",f"连接失败！请重试。错误：{e}",QMessageBox.Ok)
    def createRfid(self):
        try:

            #fill_prefix = base64.b64encode(os.urandom(16)).decode() + '\n' # 数据长度64字节.24个加密字节，一字节省份，两字节项目ID(CD3,CD4,CD8=0,1,2),两字节机器编号，两字节玻片编号
            #fill_prefix_bytes = fill_prefix.encode('utf-8')  # 确保是字节串（长度25）
            fill_prefix = b'\x00' * 23 + b'\x0A' #26字节前缀+2省份+2玻片类型+2机器编号+2玻片编号+2空
            fill_prefix_bytes = fill_prefix  # 确保是字节串（长度25）

            # 原始数据
            Province_bytes = self.comboBoxProvince.currentIndex().to_bytes(2, byteorder='little')
            code_bytes = self.comboBoxCode.currentIndex().to_bytes(2, byteorder='little')
            glass_bytes = self.comboBoxGlassType.currentIndex().to_bytes(2, byteorder='little')
            if int(self.glass_id) > 65532:
                self.glass_id = 0
            glass_id_bytes = self.glass_id.to_bytes(2, byteorder='little')
            self.glass_id += 1
            b_data = b''.join([Province_bytes, code_bytes, b'\x00' * 2, glass_id_bytes])#2+2+2+2=8
            perNum=self.textEditPerNum.toPlainText()
            if len(perNum)!=12 and perNum!='':
                QMessageBox.critical(self, "提示", f"输入的病理号需要为空或者12位字符。", QMessageBox.Ok)
                return
            perNum_bytes=b''
            if perNum=='':
                perNum_bytes=b'\x00'*12
            else:
                perNum_bytes = perNum.encode('utf-8')
            data = b''.join([glass_bytes,fill_prefix_bytes, b_data, b'\x00' * 18,perNum_bytes]) #2+24+2+2+2+2+30=64
            print(data)
            print(f"填充后总长度：{len(data)}")  # 输出36
            self.writeData = data
            self.wrIsOk = True
            hex_str = " ".join(b_data.hex()[i:i + 2] for i in range(0, len(b_data.hex()), 2))
            self.textEditWride.setText(hex_str)
            self.textBrowserShow.append(f'已生成内容：{hex_str}')

        except Exception as e:
            QMessageBox.critical(self, "提示", f"生成数据失败！请重试。错误：{e}。", QMessageBox.Ok)

    def write2Rfid(self):
        try :
            if self.rfid.isOk():
                if not self.wrIsOk:
                    QMessageBox.critical(self, "提示", "该数据已经写过一次了", QMessageBox.Ok)
                    return None

                self.textBrowserShow.append("写入中")
                QApplication.processEvents()
                for i in range(1):
                    retData = hex(self.rfid.sendModbusRtu(self.writeData))
                    #self.textBrowserShow.append(f"写入数据响应：{retData}")
                    if retData == '0x10':
                        glassid = int.from_bytes(self.writeData[32:34], byteorder='little')
                        self.textBrowserShow.append(f'执行成功。玻片ID:{glassid}')
                    else:
                        self.textBrowserShow.append(f'执行失败：{retData}')
                    self.wrIsOk = False
                    return retData
            else:
                QMessageBox.critical(self, "提示", "请检查是否连接异常", QMessageBox.Ok)
                return None
        except Exception as e:
            self.textBrowserShow.append(f"写入发生错误，错误：{e}")


    def readRfid(self):
        try:
            if self.rfid.isOk():
                self.textBrowserShow.append("读取中")
                QApplication.processEvents()
                for i in range(1):
                    getData = self.rfid.getModbusRtu()
                    if getData is None:
                        if 1 == i:
                            self.textBrowserShow.append(f"读取失败：{getData}")
                        else:
                            continue
                    elif type(getData) is int:
                        self.textBrowserShow.append(f"操作失败，错误代码：{getData}")
                    else:
                        #self.textBrowserShow.append(f"读取到数据：{getData}")
                        byte = getData[26:34]
                        hex_str = " ".join(byte.hex()[i:i + 2] for i in range(0, len(byte.hex()), 2))
                        self.textEditRead.setText(hex_str)

                        # 省份，项目编号，机器编号，玻璃编号,样本1(12)，项目1，样本2(12)，项目2，样本3，项目3
                        # _, itemId, _, _, sample0, item0, sample1, item1, sample2, item2 = r
                        deData = self.analysisRfidData(getData, False)
                        global provinces
                        global code
                        global glassType
                        self.textBrowserShow.append(
                            f'读取成功:省份：{provinces[int(deData[0])]}。项目编号：{code[int(deData[1])]}。玻片ID:{int(deData[3])}。玻片类型:{int(deData[4])}。病理号:{deData[7]}')
                        return deData
            else:
                QMessageBox.critical(self, "提示", "请检查是否连接异常", QMessageBox.Ok)
                return None
        except Exception as e:
            self.textBrowserShow.append(f"读取发生错误，错误：{e}")

    def OneButton(self):
        try:
            self.createRfid()
            self.write2Rfid()
            self.readRfid()
        except Exception as e:
            self.textBrowserShow.append(f"读取发生错误，检查连接并重试，错误：{e}")
            QMessageBox.critical(self, "提示", "请检查是否连接异常,并重试！", QMessageBox.Ok)



    def checkType(self):
        try:
            data = self.readRfid()
            index = self.comboBoxGlassTypeCheck.currentIndex()
            global code
            if int(data[1]) == index:
                self.textBrowserShow.append(f'检查{code[index]}通过。')
            else:
                QMessageBox.critical(self, "警告", f"检查{code[index]}不通过!!!!!!!", QMessageBox.Ok)
                self.textBrowserShow.append(f"检查{code[index]}不通过!!!!!!!!!!!!!")
        except Exception as e:
            self.textBrowserShow.append(f"读取发生错误，检查连接并重试，错误：{e}")
            QMessageBox.critical(self, "提示", "请检查是否连接异常,并重试！", QMessageBox.Ok)


    '''************************************以下是封装方法********************************************************'''
    def analysisRfidData(self,data=b'',isBP=True):
        if True:
            if isBP:
                ret =[int.from_bytes(data[26:28],byteorder='little'),
                      int.from_bytes(data[28:30],byteorder='little'),
                      int.from_bytes(data[30:32],byteorder='little'),
                      int.from_bytes(data[32:34],byteorder='little'),
                      int.from_bytes(data[0:2],byteorder='little'),
                      ]
            else:
                ret = [int.from_bytes(data[26:28],byteorder='little'),
                      int.from_bytes(data[28:30],byteorder='little'),
                      int.from_bytes(data[30:32],byteorder='little'),
                      int.from_bytes(data[32:34],byteorder='little'),
                      int.from_bytes(data[0:2],byteorder='little'),

                       data[34:46],
                       int.from_bytes(data[46:48],byteorder='little'),
                       data[52:64].decode('utf-8'), #病理号
                       int.from_bytes(data[64:66], byteorder='little'),
                       data[66:78],
                       int.from_bytes(data[78:80], byteorder='little'),
                       ]
            return ret

    def save_config(self):
        self.config['provinces'] = self.comboBoxProvince.currentIndex()
        self.config['code'] = self.comboBoxCode.currentIndex()
        self.config['port'] = self.comboBoxPort.currentIndex()
        self.config['b_rate'] = self.comboBoxBRate.currentIndex()
        self.config['delay'] = self.comboBoxDelay.currentIndex()
        self.config['glass_id'] = self.glass_id
        self.jHandler.write_data(self.config)
    def closeEvent(self, event):
        """重写关闭事件处理函数"""
        # 执行关闭前的操作（例如保存配置文件）
        self.save_config()
        # 允许窗口关闭（如果需要询问用户，可在此处添加确认逻辑）
        event.accept()  # 接受关闭事件
    def get_config_path(self,config_filename="config.json"):
        app_name = "RfidTool"

        # 根据操作系统获取配置目录
        if sys.platform.startswith("win"):
            # Windows：%APPDATA%\AppName
            config_dir = Path(os.environ.get("APPDATA")) / app_name
        elif sys.platform.startswith("darwin"):
            # macOS：~/Library/Application Support/AppName
            config_dir = Path.home() / "Library" / "Application Support" / app_name
        else:
            # Linux：~/.config/AppName（遵循 XDG 规范）
            config_dir = Path.home() / ".config" / app_name

        # 确保配置目录存在（不存在则创建）
        config_dir.mkdir(parents=True, exist_ok=True)
        # 返回配置文件的完整路径
        return config_dir / config_filename
class JsonFileHandler:
    def __init__(self, file_path):
        """初始化JSON文件处理器，指定文件路径"""
        self.file_path = file_path
        # 如果文件不存在，创建空文件
        if not os.path.exists(file_path):
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump({}, f, ensure_ascii=False, indent=2)

    def write_data(self, data):
        """写入数据到JSON文件（覆盖原有内容）"""
        try:
            with open(self.file_path, 'w', encoding='utf-8') as f:
                # ensure_ascii=False：支持中文显示；indent=2：格式化输出，更易读
                json.dump(data, f, ensure_ascii=False, indent=2)
            print(f"数据已成功写入 {self.file_path}")
        except Exception as e:
            print(f"写入失败：{e}")

    def read_data(self):
        """从JSON文件读取数据"""
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            print(f"已从 {self.file_path} 读取数据")
            return data
        except Exception as e:
            print(f"读取失败：{e}")
            return None

    def update_data(self, key, value):
        """更新JSON文件中的指定键值对（若键不存在则新增）"""
        # 先读取现有数据
        current_data = self.read_data()
        if current_data is None:
            current_data = {}

        # 更新数据
        current_data[key] = value

        # 写回文件
        self.write_data(current_data)

