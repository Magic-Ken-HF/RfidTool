# -*- coding: utf-8 -*-

"""
Rfid工具
功能：Rfid工具，读写
作者：Hufei
"""

import sys
import traceback

from PyQt5.QtWidgets import QApplication
from Crypto.Cipher import AES
from writeRfidMainWindow import WrideRfidMainWindow


def main():

    global window
    try:
        """程序入口函数"""
        # 创建应用程序对象
        app = QApplication(sys.argv)
        # 创建并显示主窗口
        window = WrideRfidMainWindow()
        window.show()
        # 进入应用程序主循环
        sys.exit(app.exec_())
    except Exception as e:
        window.close()
        print(e)
        traceback.print_exc()





if __name__ == '__main__':
    main()
