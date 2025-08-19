# -*- coding: utf-8 -*-

"""
应用程序主入口
"""
import sys
from PyQt6.QtWidgets import QApplication

# 从 gui 包中导入主窗口类
from gui.main_window import MainWindow

def main():
    """
    主函数：
    1. 创建一个 QApplication 实例。
    2. 创建并显示主窗口。
    3. 启动应用程序的事件循环。
    """
    # 每个 PyQt 应用都必须有一个 QApplication 实例
    app = QApplication(sys.argv)

    # 创建主窗口实例
    main_window = MainWindow()
    
    # 显示主窗口
    main_window.show()

    # 启动事件循环，并等待应用退出。
    # sys.exit() 确保了程序可以干净地退出。
    sys.exit(app.exec())


# Python 的标准入口点检查
if __name__ == '__main__':
    main()