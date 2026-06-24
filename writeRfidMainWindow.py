import sys
import time

from PyQt5 import QtWidgets, QtCore, QtGui
from PyQt5.QtWidgets import QMessageBox, QApplication, QListView, QLineEdit
from PyQt5.QtGui import QRegularExpressionValidator

from rfid import rfidSerial
from writeRfidMainWindow_ui import Ui_WrideRfidMainWindow
import json
import os
from pathlib import Path
'''
RFID芯片64字节数据布局：
0-1   2B  玻片类型 (0=正常玻片, 1=质控片)
2-7   6B  玻片批号
8-9   2B  修正参数 (值×100, little-endian)
10-23 14B 填充(全0)
24-25 2B  分隔符 (\x00\x0A)
26-27 2B  省份索引
28-29 2B  项目类型 (0=CD3, 1=CD4, 2=CD8)
30-31 2B  计数结果
32-33 2B  玻片编号(自增)
34-51 18B 保留(全0)
52-63 12B 病理号(UTF-8)
注意：读写长度要2字节单位，注意大小端区别。
'''
class WrideRfidMainWindow(QtWidgets.QMainWindow, Ui_WrideRfidMainWindow):
    def __init__(self):
        """初始化主窗口"""
        super().__init__()
        self.setupUi(self)
        self.jHandler = JsonFileHandler(self.get_config_path())
        self.writeData=None
        self.wrIsOk=False
        self.config = {}
        self.glass_id=0
        self.rfid=rfidSerial()
        self.init_ui()
        self.init_signal()
        self.labelState.setText("关")
        self.labelState.setStyleSheet("background-color: rgb(255, 0, 0);")

    def init_ui(self):
        try:
            self.config = self.jHandler.read_data()
            if not self.config:
                raise ValueError("empty config")
            self.glass_id = int(self.config['glass_id'])
        except Exception:
            self.config = {
                'provinces':'0', 'code':'0', 'port':'0',
                'b_rate':'0', 'delay':'0', 'glass_id':'0',
            }
            self.jHandler.write_data(self.config)

        self.provinces = [
            "北京市", "上海市", "天津市", "重庆市",
            "河北省", "山西省", "辽宁省", "吉林省", "黑龙江省",
            "江苏省", "浙江省", "安徽省", "福建省", "江西省", "山东省",
            "河南省", "湖北省", "湖南省", "广东省", "海南省",
            "四川省", "贵州省", "云南省", "陕西省", "甘肃省", "青海省", "台湾省",
            "内蒙古自治区", "广西壮族自治区", "宁夏回族自治区", "新疆维吾尔自治区", "西藏自治区",
            "香港特别行政区", "澳门特别行政区"
        ]
        self.code =["CD3","CD4","CD8"]
        self.glassType = ["正常玻片", "质控片"]
        port = ["COM1","COM2","COM3","COM4","COM5","COM6","COM7","COM8"]
        b_rate=["9600","19200","38400","57600","115200","230400","460800","96000"]
        delay=["1","2","3","4","5","6","7","8","9"]

        self.comboBoxProvince.clear()
        self.comboBoxProvince.addItems(self.provinces)
        self.comboBoxProvince.setCurrentIndex(int(self.config.get("provinces")))

        self.comboBoxCode.clear()
        self.comboBoxCode.addItems(self.code)
        self.comboBoxCode.setCurrentIndex(int(self.config.get("code")))

        self.comboBoxGlassType.clear()
        self.comboBoxGlassType.addItems(self.glassType)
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
        self.comboBoxGlassTypeCheck.addItems(self.code)

        bigComboBox = [self.comboBoxProvince, self.comboBoxCode, self.comboBoxGlassType,
                       self.comboBoxPort, self.comboBoxBRate, self.comboBoxDelay,self.comboBoxGlassTypeCheck]
        for comboBox in bigComboBox:
            comboBox.setView(QListView())
            comboBox.setStyleSheet('font-size: 25px ')

        self.lineEditSlideSerial = self._add_labeled_input(6, "玻片批号：", r"^\d{0,12}$")
        self.lineEditCorrection   = self._add_labeled_input(7, "修正参数：", r"^\d+(\.\d{1,2})?$")
        self.lineEditCountResult  = self._add_labeled_input(8, "计数结果：", r"^\d{0,5}$")

    def _add_labeled_input(self, row, label_text, validator_regex):
        label = QtWidgets.QLabel(self.verticalLayoutWidget)
        label.setMinimumSize(QtCore.QSize(0, 50))
        font = QtGui.QFont()
        font.setPointSize(18)
        label.setFont(font)
        label.setAlignment(QtCore.Qt.AlignRight | QtCore.Qt.AlignTrailing | QtCore.Qt.AlignVCenter)
        label.setText(label_text)
        self.gridLayout_3.addWidget(label, row, 0, 1, 1)

        line_edit = QLineEdit(self.verticalLayoutWidget)
        line_edit.setMinimumSize(QtCore.QSize(0, 50))
        font = QtGui.QFont()
        font.setPointSize(15)
        line_edit.setFont(font)
        line_edit.setValidator(QRegularExpressionValidator(QtCore.QRegularExpression(validator_regex), self))
        self.gridLayout_3.addWidget(line_edit, row, 1, 1, 1)
        return line_edit

    def init_signal(self):
        self.pushButtonConnect.clicked.connect(self.connectRfid)
        self.pushButtonCreate.clicked.connect(self.createRfid)
        self.pushButtonWrite.clicked.connect(self.write2Rfid)
        self.pushButtonRead.clicked.connect(self.readRfid)
        self.pushButtonOneButton.clicked.connect(self.OneButton)
        self.pushButtonCheckType.clicked.connect(self.checkType)

    def connectRfid(self):
        if self.rfid.isOk():
            self.rfid.close()
            self.labelState.setText("关")
            self.labelState.setStyleSheet("background-color: rgb(255, 0, 0);")
        else:
            try:
                self.rfid.open(self.comboBoxPort.currentText(), int(self.comboBoxBRate.currentText()))
                self.labelState.setText("开")
                self.labelState.setStyleSheet("background-color: rgb(0, 255, 0);")
                self.textBrowserShow.append(f'已打开设备，端口：{self.comboBoxPort.currentText()}。波特率：{self.comboBoxBRate.currentText()}')
            except Exception as e:
                QMessageBox.critical(self, "错误", f"连接失败！请重试。错误：{e}", QMessageBox.Ok)

    def createRfid(self):
        try:
            glass_bytes      = self.comboBoxGlassType.currentIndex().to_bytes(2, byteorder='little')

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
            slide_serial_bytes = slide_serial_int.to_bytes(6, byteorder='little')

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
            correction_bytes = int(round(correction_val * 100)).to_bytes(2, byteorder='little')

            fill_zeros       = b'\x00' * 14
            separator        = b'\x00\x0A'
            province_bytes   = self.comboBoxProvince.currentIndex().to_bytes(2, byteorder='little')
            code_bytes       = self.comboBoxCode.currentIndex().to_bytes(2, byteorder='little')

            countResultText = self.lineEditCountResult.text().strip()
            glass_type_idx = self.comboBoxGlassType.currentIndex()
            if glass_type_idx == 1:
                if countResultText == '':
                    QMessageBox.critical(self, "提示", "质控片必须输入计数结果。", QMessageBox.Ok)
                    return
                if not countResultText.isdigit():
                    QMessageBox.critical(self, "提示", "计数结果只能输入正整数。", QMessageBox.Ok)
                    return
                count_result_val = int(countResultText)
                if count_result_val <= 0:
                    QMessageBox.critical(self, "提示", "计数结果必须大于0。", QMessageBox.Ok)
                    return
            else:
                count_result_val = 0 if countResultText == '' else int(countResultText) if countResultText.isdigit() else 0
            count_result_bytes = count_result_val.to_bytes(2, byteorder='little')

            if self.glass_id > 65532:
                self.glass_id = 0
            glass_id_bytes   = self.glass_id.to_bytes(2, byteorder='little')
            reserved_34_51   = b'\x00' * 18

            perNum = self.textEditPerNum.toPlainText()
            if len(perNum) != 12 and perNum != '':
                QMessageBox.critical(self, "提示", f"输入的病理号需要为空或者12位字符。", QMessageBox.Ok)
                return
            perNum_bytes = b'\x00' * 12 if perNum == '' else perNum.encode('utf-8')

            data = b''.join([
                glass_bytes,
                slide_serial_bytes,
                correction_bytes,
                fill_zeros,
                separator,
                province_bytes,
                code_bytes,
                count_result_bytes,
                glass_id_bytes,
                reserved_34_51,
                perNum_bytes,
            ])
            self.writeData = data
            self.wrIsOk = True
            hex_str = " ".join(f"{b:02x}" for b in data[26:34])
            self.textEditWride.setText(hex_str)
            self.textBrowserShow.append(f'已生成内容：{hex_str}')
        except Exception as e:
            QMessageBox.critical(self, "提示", f"生成数据失败！请重试。错误：{e}。", QMessageBox.Ok)

    def write2Rfid(self):
        if not self.rfid.isOk():
            QMessageBox.critical(self, "提示", "请检查是否连接异常", QMessageBox.Ok)
            return
        if not self.wrIsOk:
            QMessageBox.critical(self, "提示", "该数据已经写过一次了", QMessageBox.Ok)
            return
        self.textBrowserShow.append("写入中")
        QApplication.processEvents()
        ret = self.rfid.sendModbusRtu(self.writeData)
        self.wrIsOk = False
        if ret == 0x10:
            glassid = int.from_bytes(self.writeData[32:34], byteorder='little')
            self.glass_id += 1
            self.save_config()
            self.textBrowserShow.append(f'执行成功。玻片ID:{glassid}')
        else:
            self.textBrowserShow.append(f'执行失败：{ret}')

    def readRfid(self):
        if not self.rfid.isOk():
            QMessageBox.critical(self, "提示", "请检查是否连接异常", QMessageBox.Ok)
            return
        self.textBrowserShow.append("读取中")
        QApplication.processEvents()
        getData = self.rfid.getModbusRtu()
        if getData is None:
            self.textBrowserShow.append("读取失败：None")
            return
        if isinstance(getData, int):
            self.textBrowserShow.append(f"操作失败，错误代码：{getData}")
            return
        byte = getData[26:34]
        hex_str = " ".join(f"{b:02x}" for b in byte)
        self.textEditRead.setText(hex_str)
        deData = self.analysisRfidData(getData)
        self.textBrowserShow.append(
            f'读取成功:玻片类型:{self.glassType[int(deData[0])]}。玻片批号:{deData[1]}。修正参数:{deData[2]/100:.2f}。省份：{self.provinces[int(deData[3])]}。项目编号：{self.code[int(deData[4])]}。计数结果:{deData[5]}。玻片ID:{int(deData[6])}。病理号:{deData[7]}')
        return deData

    def OneButton(self):
        if not self.rfid.isOk():
            QMessageBox.critical(self, "提示", "请检查是否连接异常,并重试！", QMessageBox.Ok)
            return
        self.createRfid()
        if not self.wrIsOk:
            return
        self.write2Rfid()
        self.readRfid()

    def checkType(self):
        if not self.rfid.isOk():
            QMessageBox.critical(self, "提示", "请检查是否连接异常,并重试！", QMessageBox.Ok)
            return
        data = self.readRfid()
        if data is None:
            return
        index = self.comboBoxGlassTypeCheck.currentIndex()
        if int(data[4]) == index:
            self.textBrowserShow.append(f'检查{self.code[index]}通过。')
        else:
            QMessageBox.critical(self, "警告", f"检查{self.code[index]}不通过!!!!!!!", QMessageBox.Ok)
            self.textBrowserShow.append(f"检查{self.code[index]}不通过!!!!!!!!!!!!!")

    def analysisRfidData(self,data=b''):
        if data[52:64] == b'\x00' * 12:
            pathologyNumber = ''
        else:            
            pathologyNumber = data[52:64].decode('utf-8')
        ret = [
            int.from_bytes(data[0:2],   byteorder='little'),
            int.from_bytes(data[2:8],   byteorder='little'),
            int.from_bytes(data[8:10],  byteorder='little'),
            int.from_bytes(data[26:28], byteorder='little'),
            int.from_bytes(data[28:30], byteorder='little'),
            int.from_bytes(data[30:32], byteorder='little'),
            int.from_bytes(data[32:34], byteorder='little'),
            pathologyNumber,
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
        self.save_config()
        self.rfid.close()
        event.accept()

    def get_config_path(self,config_filename="config.json"):
        app_name = "RfidTool"
        if sys.platform.startswith("win"):
            config_dir = Path(os.environ.get("APPDATA")) / app_name
        elif sys.platform.startswith("darwin"):
            config_dir = Path.home() / "Library" / "Application Support" / app_name
        else:
            config_dir = Path.home() / ".config" / app_name
        config_dir.mkdir(parents=True, exist_ok=True)
        return config_dir / config_filename


class JsonFileHandler:
    def __init__(self, file_path):
        self.file_path = file_path
        if not os.path.exists(file_path):
            with open(file_path, 'w', encoding='utf-8') as f:
                json.dump({}, f, ensure_ascii=False, indent=2)

    def write_data(self, data):
        try:
            with open(self.file_path, 'w', encoding='utf-8') as f:
                json.dump(data, f, ensure_ascii=False, indent=2)
            print(f"数据已成功写入 {self.file_path}")
        except Exception as e:
            print(f"写入失败：{e}")

    def read_data(self):
        try:
            with open(self.file_path, 'r', encoding='utf-8') as f:
                data = json.load(f)
            print(f"已从 {self.file_path} 读取数据")
            return data
        except Exception as e:
            print(f"读取失败：{e}")
            return None

    def update_data(self, key, value):
        current_data = self.read_data()
        if current_data is None:
            current_data = {}
        current_data[key] = value
        self.write_data(current_data)
