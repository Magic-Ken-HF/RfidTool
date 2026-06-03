import base64
import sys
from logging import exception

from PyQt5 import QtWidgets, QtCore, QtGui
from PyQt5.QtWidgets import QMessageBox, QApplication, QListView, QLineEdit
from PyQt5.QtGui import QRegularExpressionValidator

from rfid import rfidSerial
from writeRfidMainWindow_ui import Ui_WrideRfidMainWindow
import json
import os
from pathlib import Path
'''
从0字节开始，RFID芯片内容，26 27字节是省份，28 29字节是玻片类型，0表示cd3，1表示cd4，2表示cd8，第52字节开始是写入的样本码。注意读写长度要2字节单位，注意大小端区别。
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

        # 玻片批号输入框
        self.labelSlideSerial = QtWidgets.QLabel(self.verticalLayoutWidget)
        self.labelSlideSerial.setMinimumSize(QtCore.QSize(0, 50))
        font = QtGui.QFont()
        font.setPointSize(18)
        self.labelSlideSerial.setFont(font)
        self.labelSlideSerial.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignTrailing | QtCore.Qt.AlignVCenter)
        self.labelSlideSerial.setObjectName("labelSlideSerial")
        self.labelSlideSerial.setText("玻片批号：")
        self.gridLayout_3.addWidget(self.labelSlideSerial, 6, 0, 1, 1)

        self.lineEditSlideSerial = QLineEdit(self.verticalLayoutWidget)
        self.lineEditSlideSerial.setMinimumSize(QtCore.QSize(0, 50))
        font = QtGui.QFont()
        font.setPointSize(15)
        self.lineEditSlideSerial.setFont(font)
        self.lineEditSlideSerial.setValidator(QRegularExpressionValidator(QtCore.QRegularExpression(r"^\d{0,12}$"), self))
        self.lineEditSlideSerial.setObjectName("lineEditSlideSerial")
        self.gridLayout_3.addWidget(self.lineEditSlideSerial, 6, 1, 1, 1)

        # 修正参数输入框
        self.labelCorrection = QtWidgets.QLabel(self.verticalLayoutWidget)
        self.labelCorrection.setMinimumSize(QtCore.QSize(0, 50))
        font = QtGui.QFont()
        font.setPointSize(18)
        self.labelCorrection.setFont(font)
        self.labelCorrection.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignTrailing | QtCore.Qt.AlignVCenter)
        self.labelCorrection.setObjectName("labelCorrection")
        self.labelCorrection.setText("修正参数：")
        self.gridLayout_3.addWidget(self.labelCorrection, 7, 0, 1, 1)

        self.lineEditCorrection = QLineEdit(self.verticalLayoutWidget)
        self.lineEditCorrection.setMinimumSize(QtCore.QSize(0, 50))
        font = QtGui.QFont()
        font.setPointSize(15)
        self.lineEditCorrection.setFont(font)
        self.lineEditCorrection.setValidator(QRegularExpressionValidator(QtCore.QRegularExpression(r"^\d+(\.\d{1,2})?$"), self))
        self.lineEditCorrection.setObjectName("lineEditCorrection")
        self.gridLayout_3.addWidget(self.lineEditCorrection, 7, 1, 1, 1)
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

            # 按偏移顺序定义各字段 (64 字节)
            glass_bytes      = self.comboBoxGlassType.currentIndex().to_bytes(2, byteorder='little')   # 0-1   玻片类型

            slideSerialText  = self.lineEditSlideSerial.text().strip()
            if slideSerialText == '':
                QMessageBox.critical(self, "提示", "请输入玻片批号，或输入0。", QMessageBox.Ok)
                return
            if not slideSerialText.isdigit():
                QMessageBox.critical(self, "提示", "玻片批号只能输入数字。", QMessageBox.Ok)
                return
            if len(slideSerialText) > 12:
                QMessageBox.critical(self, "提示", "玻片批号不能超过12位数字。", QMessageBox.Ok)
                return
            slide_serial_int = int(slideSerialText)
            slide_serial_bytes = slide_serial_int.to_bytes(6, byteorder='little')                      # 2-7   玻片批号

            correctionText  = self.lineEditCorrection.text().strip()
            if correctionText == '':
                QMessageBox.critical(self, "提示", "请输入修正参数。", QMessageBox.Ok)
                return
            try:
                correction_val = float(correctionText)
            except ValueError:
                QMessageBox.critical(self, "提示", "修正参数格式错误，请输入数字。", QMessageBox.Ok)
                return
            if correction_val == 0:
                QMessageBox.critical(self, "提示", "修正参数不能为0。", QMessageBox.Ok)
                return
            if '.' in correctionText and len(correctionText.split('.')[1]) > 2:
                QMessageBox.critical(self, "提示", "修正参数最多两位小数。", QMessageBox.Ok)
                return
            if correction_val * 100 > 65535:
                QMessageBox.critical(self, "提示", "修正参数超出范围(最大655.35)。", QMessageBox.Ok)
                return
            correction_bytes = int(round(correction_val * 100)).to_bytes(2, byteorder='little')        # 8-9   修正参数

            fill_zeros       = b'\x00' * 14                                                             # 10-23 填充(全0)
            separator        = b'\x00\x0A'                                                             # 24-25 分隔符
            province_bytes   = self.comboBoxProvince.currentIndex().to_bytes(2, byteorder='little')    # 26-27 省份
            code_bytes       = self.comboBoxCode.currentIndex().to_bytes(2, byteorder='little')        # 28-29 项目类型(CD3/CD4/CD8)
            reserved_30_31   = b'\x00' * 2                                                             # 30-31 保留
            if self.glass_id > 65532:
                self.glass_id = 0
            glass_id_bytes   = self.glass_id.to_bytes(2, byteorder='little')                           # 32-33 玻片编号
            self.glass_id += 1
            reserved_34_51   = b'\x00' * 18                                                            # 34-51 保留

            perNum = self.textEditPerNum.toPlainText()
            if len(perNum) != 12 and perNum != '':
                QMessageBox.critical(self, "提示", f"输入的病理号需要为空或者12位字符。", QMessageBox.Ok)
                return
            perNum_bytes = b'\x00' * 12 if perNum == '' else perNum.encode('utf-8')                    # 52-63 病理号

            # ============================================
            # RFID 芯片 64 字节数据布局 (写入格式)
            # 偏移   长度  字段
            # ----   ----  ------
            # 0-1     2B   玻片类型 (0=正常, 1=质控)
            # 2-7     6B   玻片批号
            # 8-9     2B   修正参数 (值×100, little-endian)
            # 10-23  14B   填充(全0)
            # 24-25   2B   分隔符 (\x00\x0A)
            # 26-27   2B   省份索引
            # 28-29   2B   项目类型 (0=CD3, 1=CD4, 2=CD8)
            # 30-31   2B   保留
            # 32-33   2B   玻片编号 (自增)
            # 34-51  18B   保留
            # 52-63  12B   病理号 (UTF-8 或全零)
            # ============================================
            data = b''.join([
                glass_bytes,          # 0-1
                slide_serial_bytes,   # 2-7
                correction_bytes,     # 8-9
                fill_zeros,           # 10-23
                separator,            # 24-25
                province_bytes,       # 26-27
                code_bytes,           # 28-29
                reserved_30_31,       # 30-31
                glass_id_bytes,       # 32-33
                reserved_34_51,       # 34-51
                perNum_bytes,         # 52-63
            ])
            print(data)
            print(f"填充后总长度：{len(data)}")
            self.writeData = data
            self.wrIsOk = True
            hex_str = " ".join(data[26:34].hex()[i:i + 2] for i in range(0, len(data[26:34].hex()), 2))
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
                        deData = self.analysisRfidData(getData)
                        global provinces
                        global code
                        global glassType
                        # deData[0]=玻片类型, [1]=批号, [2]=修正参数, [3]=省份, [4]=项目, [5]=玻片编号, [6]=病理号
                        self.textBrowserShow.append(
                            f'读取成功:玻片类型:{glassType[int(deData[0])]}。玻片批号:{deData[1]}。修正参数:{deData[2]/100:.2f}。省份：{provinces[int(deData[3])]}。项目编号：{code[int(deData[4])]}。玻片ID:{int(deData[5])}。病理号:{deData[6]}')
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
            if int(data[4]) == index:
                self.textBrowserShow.append(f'检查{code[index]}通过。')
            else:
                QMessageBox.critical(self, "警告", f"检查{code[index]}不通过!!!!!!!", QMessageBox.Ok)
                self.textBrowserShow.append(f"检查{code[index]}不通过!!!!!!!!!!!!!")
        except Exception as e:
            self.textBrowserShow.append(f"读取发生错误，检查连接并重试，错误：{e}")
            QMessageBox.critical(self, "提示", "请检查是否连接异常,并重试！", QMessageBox.Ok)


    '''************************************以下是封装方法********************************************************'''
    def analysisRfidData(self,data=b''):
        # ============================================
        # RFID 芯片读取解析 (与写入格式一致)
        # 偏移   长度  返回值索引  字段
        # ----   ----  ---------  ------
        # 0-1     2B    [0]       玻片类型
        # 2-7     6B    [1]       玻片批号
        # 8-9     2B    [2]       修正参数 (值×100)
        # 26-27   2B    [3]       省份
        # 28-29   2B    [4]       项目类型
        # 32-33   2B    [5]       玻片编号
        # 52-63  12B    [6]       病理号
        # ============================================
        ret = [
            int.from_bytes(data[0:2],   byteorder='little'),  # [0] 玻片类型    0-1
            int.from_bytes(data[2:8],   byteorder='little'),  # [1] 玻片批号    2-7
            int.from_bytes(data[8:10],  byteorder='little'),  # [2] 修正参数    8-9
            int.from_bytes(data[26:28], byteorder='little'),  # [3] 省份         26-27
            int.from_bytes(data[28:30], byteorder='little'),  # [4] 项目类型    28-29
            int.from_bytes(data[32:34], byteorder='little'),  # [5] 玻片编号    32-33
            data[52:64].decode('utf-8'),                      # [6] 病理号       52-63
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

