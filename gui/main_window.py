# -*- coding: utf-8 -*-

"""
工具箱主窗口模块
"""
import sys
import os
from PyQt6.QtWidgets import QMainWindow, QTabWidget, QApplication
from PyQt6.QtGui import QIcon

# 使用相对导入来加载工具的 UI 组件
from tools.steam_downloader.widget import SteamDownloaderWidget
# from tools.another_tool.widget import AnotherToolWidget # 未来可以取消这行注释来加载其他工具

def resource_path(relative_path):
    """
    获取资源的绝对路径，无论是开发环境还是 PyInstaller 打包后都能适用。
    """
    try:
        # PyInstaller 创建一个临时文件夹，并将路径存储在 _MEIPASS 中
        base_path = sys._MEIPASS
    except Exception:
        base_path = os.path.abspath(".")

    return os.path.join(base_path, relative_path)

class MainWindow(QMainWindow):
    """
    应用程序的主窗口。
    使用 QTabWidget 来管理和显示不同的工具。
    """
    def __init__(self):
        super().__init__()

        # --- 窗口基本设置 ---
        self.setWindowTitle("我的 Python 工具箱")
        self.setGeometry(200, 200, 800, 700) # 设置窗口初始位置和大小 (x, y, width, height)
        
        # 设置窗口图标 (需要确保 `gui/icons/1.ico` 这个文件存在)
        # 建议使用 .ico 或 .png 格式的图标
        icon_path = resource_path("gui/icons/1.ico")
        try:
            self.setWindowIcon(QIcon(icon_path))
        except Exception as e:
            print(f"无法加载图标: {icon_path}, 错误: {e}")

        # --- 中心控件：标签页 ---
        self.tab_widget = QTabWidget()
        self.setCentralWidget(self.tab_widget)

        # --- 加载所有工具 ---
        self._load_tools()

    def _load_tools(self):
        """
        动态加载所有工具到标签页中。
        """
        # 1. 创建 Steam 下载器工具的实例
        steam_downloader = SteamDownloaderWidget()
        # 将其添加到标签页
        self.tab_widget.addTab(steam_downloader, "Steam 评论下载器")

        # 2. 未来可以创建其他工具的实例
        # another_tool = AnotherToolWidget()
        # self.tab_widget.addTab(another_tool, "另一个工具")

        # ...以此类推...```