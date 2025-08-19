# -*- coding: utf-8 -*-

"""
Steam 评论下载器 - 前端 GUI 界面模块
"""
import pandas as pd
from PyQt6.QtWidgets import (QWidget, QVBoxLayout, QGridLayout, QGroupBox, QLabel, QLineEdit, 
                             QSpinBox, QDoubleSpinBox, QComboBox, QPushButton, QProgressBar, 
                             QPlainTextEdit, QMessageBox, QFileDialog)
from PyQt6.QtCore import Qt

from common.workers import Worker
from tools.steam_downloader.backend import SteamDownloaderBackend, OUTPUT_COLUMN_MAP

class SteamDownloaderWidget(QWidget):
    """
    提供 Steam 评论下载器功能的 UI 界面。
    这是一个 QWidget，可以被嵌入到任何主窗口中，例如 QMainWindow 或 QTabWidget。
    """
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Steam 评论下载器")

        # 初始化 worker 和 backend 实例，初始为 None
        self.worker = None
        self.backend = None

        self._init_ui()
        self._connect_signals()
    
    def _init_ui(self):
        """初始化用户界面布局和控件。"""
        # --- 主布局 ---
        main_layout = QVBoxLayout(self)

        # --- 1. 核心参数组 ---
        params_group = QGroupBox("核心参数")
        params_layout = QGridLayout()
        
        params_layout.addWidget(QLabel("Steam App ID:"), 0, 0)
        self.app_id_input = QLineEdit("730") # 默认 CS2 的 App ID
        params_layout.addWidget(self.app_id_input, 0, 1)

        params_layout.addWidget(QLabel("下载最大评论数:"), 0, 2)
        self.limit_input = QSpinBox()
        self.limit_input.setRange(1, 1000000)
        self.limit_input.setValue(1000)
        params_layout.addWidget(self.limit_input, 0, 3)
        
        params_layout.addWidget(QLabel("语言 (如 all, schinese):"), 1, 0)
        self.lang_input = QLineEdit("all")
        params_layout.addWidget(self.lang_input, 1, 1)

        params_layout.addWidget(QLabel("获取最近天数 (0为所有):"), 1, 2)
        self.day_range_input = QSpinBox()
        self.day_range_input.setRange(0, 36500)
        self.day_range_input.setValue(0)
        params_layout.addWidget(self.day_range_input, 1, 3)

        params_layout.addWidget(QLabel("评论类型:"), 2, 0)
        self.review_type_input = QComboBox()
        self.review_type_input.addItems(['all', 'positive', 'negative'])
        params_layout.addWidget(self.review_type_input, 2, 1)

        params_layout.addWidget(QLabel("购买类型:"), 2, 2)
        self.purchase_type_input = QComboBox()
        self.purchase_type_input.addItems(['all', 'steam', 'non_steam_purchase'])
        params_layout.addWidget(self.purchase_type_input, 2, 3)

        params_group.setLayout(params_layout)
        main_layout.addWidget(params_group)

        # --- 2. 筛选与排序组 ---
        filter_sort_group = QGroupBox("本地筛选与排序")
        fs_layout = QGridLayout()

        fs_layout.addWidget(QLabel("最短评论长度:"), 0, 0)
        self.min_len_input = QSpinBox()
        self.min_len_input.setRange(0, 9999)
        fs_layout.addWidget(self.min_len_input, 0, 1)
        
        fs_layout.addWidget(QLabel("最少“有用”票数:"), 0, 2)
        self.min_votes_input = QSpinBox()
        self.min_votes_input.setRange(0, 999999)
        fs_layout.addWidget(self.min_votes_input, 0, 3)

        fs_layout.addWidget(QLabel("最少游戏时长(小时):"), 1, 0)
        self.min_playtime_input = QDoubleSpinBox()
        self.min_playtime_input.setRange(0.0, 99999.0)
        fs_layout.addWidget(self.min_playtime_input, 1, 1)

        fs_layout.addWidget(QLabel("筛选模式:"), 1, 2)
        self.filter_mode_input = QComboBox()
        self.filter_mode_input.addItems(['and', 'or'])
        fs_layout.addWidget(self.filter_mode_input, 1, 3)

        fs_layout.addWidget(QLabel("排序字段:"), 2, 0)
        self.sort_by_input = QComboBox()
        self.sort_by_input.addItems(['无', 'time', 'playtime', 'votes', 'score'])
        fs_layout.addWidget(self.sort_by_input, 2, 1)

        fs_layout.addWidget(QLabel("排序顺序:"), 2, 2)
        self.sort_order_input = QComboBox()
        self.sort_order_input.addItems(['desc', 'asc'])
        fs_layout.addWidget(self.sort_order_input, 2, 3)
        
        filter_sort_group.setLayout(fs_layout)
        main_layout.addWidget(filter_sort_group)

        # --- 3. 操作与输出组 ---
        action_group = QGroupBox("操作与输出")
        action_layout = QVBoxLayout()
        
        # 按钮行
        button_layout = QGridLayout()
        self.start_button = QPushButton("开始下载")
        self.start_button.setStyleSheet("background-color: #4CAF50; color: white;")
        self.cancel_button = QPushButton("取消")
        self.cancel_button.setEnabled(False)
        button_layout.addWidget(self.start_button, 0, 0)
        button_layout.addWidget(self.cancel_button, 0, 1)
        
        action_layout.addLayout(button_layout)
        
        # 进度条
        action_layout.addWidget(QLabel("进度:"))
        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(True)
        self.progress_bar.setFormat("%p% - %v/%m")
        action_layout.addWidget(self.progress_bar)

        # 日志输出
        action_layout.addWidget(QLabel("日志:"))
        self.log_output = QPlainTextEdit()
        self.log_output.setReadOnly(True)
        action_layout.addWidget(self.log_output)
        
        action_group.setLayout(action_layout)
        main_layout.addWidget(action_group)

    def _connect_signals(self):
        """连接所有控件的信号到对应的槽函数。"""
        self.start_button.clicked.connect(self.on_start_button_clicked)
        self.cancel_button.clicked.connect(self.on_cancel_button_clicked)

    def _get_config_from_ui(self) -> dict:
        """从 UI 控件收集所有配置参数，返回一个字典。"""
        config = {
            'app_id': self.app_id_input.text().strip(),
            'limit': self.limit_input.value(),
            'lang': self.lang_input.text().strip(),
            'day_range': self.day_range_input.value() if self.day_range_input.value() > 0 else 9223372036854775807,
            'review_type': self.review_type_input.currentText(),
            'purchase_type': self.purchase_type_input.currentText(),
            'min_len': self.min_len_input.value(),
            'min_votes': self.min_votes_input.value(),
            'min_playtime': self.min_playtime_input.value(),
            'filter_mode': self.filter_mode_input.currentText(),
            'sort_by': self.sort_by_input.currentText() if self.sort_by_input.currentText() != '无' else None,
            'sort_order': self.sort_order_input.currentText()
        }
        return config

    def _set_ui_enabled(self, enabled: bool):
        """启用或禁用界面上的所有输入控件。"""
        self.app_id_input.setEnabled(enabled)
        self.limit_input.setEnabled(enabled)
        # ... 你可以为所有输入控件都设置一遍 ...
        
        self.start_button.setEnabled(enabled)
        self.cancel_button.setEnabled(not enabled)

    # --- 槽函数 (Slot Functions) ---
    
    def on_start_button_clicked(self):
        """“开始下载”按钮的点击事件处理函数。"""
        config = self._get_config_from_ui()

        if not config['app_id']:
            QMessageBox.warning(self, "参数错误", "App ID 不能为空！")
            return

        # 清空日志和进度条
        self.log_output.clear()
        self.progress_bar.setValue(0)
        self.append_log("任务准备开始...")

        # 创建后端和工作线程
        self.backend = SteamDownloaderBackend(config)
        self.worker = Worker(self.backend)

        # 连接后端信号到界面的槽函数
        self.backend.progress_updated.connect(self.update_progress)
        self.backend.log_message.connect(self.append_log)
        self.backend.finished.connect(self.on_task_finished)
        
        # 当线程结束后，也需要进行一些清理
        self.worker.finished.connect(self.on_thread_finished)
        
        # 禁用UI并启动线程
        self._set_ui_enabled(False)
        self.worker.start()

    def on_cancel_button_clicked(self):
        """“取消”按钮的点击事件处理函数。"""
        if self.backend:
            self.backend.cancel() # 请求后端取消任务
        self.cancel_button.setEnabled(False) # 防止重复点击
        self.append_log("正在发送取消信号...")

    def update_progress(self, current: int, total: int, message: str):
        """更新进度条的槽函数。"""
        self.progress_bar.setMaximum(total)
        self.progress_bar.setValue(current)

    def append_log(self, message: str):
        """向日志框追加消息的槽函数。"""
        self.log_output.appendPlainText(message)

    def on_task_finished(self, success: bool, result_or_error):
        """任务完成信号的槽函数。"""
        if success:
            df = result_or_error
            self.append_log(f"任务成功完成！共获取并处理了 {len(df)} 条评论。")
            if not df.empty:
                self.prompt_save_file(df)
        else:
            self.append_log(f"任务失败: {result_or_error}")
            QMessageBox.critical(self, "错误", f"任务执行失败！\n错误信息: {result_or_error}")

    def on_thread_finished(self):
        """工作线程结束时调用的槽函数。"""
        self.append_log("工作线程已退出。")
        self._set_ui_enabled(True) # 恢复UI
        # 清理资源
        self.worker = None
        self.backend = None

    def prompt_save_file(self, df: pd.DataFrame):
        """弹出文件保存对话框。"""
        app_id = self.app_id_input.text().strip()
        default_filename = f"steam_reviews_{app_id}.csv"
        
        # 弹出对话框，让用户选择保存路径和格式
        filePath, selected_filter = QFileDialog.getSaveFileName(
            self,
            "保存文件",
            default_filename,
            "CSV 文件 (*.csv);;Excel 文件 (*.xlsx);;JSON 文件 (*.json)"
        )

        if not filePath:
            self.append_log("用户取消了保存操作。")
            return

        try:
            # 重命名列
            final_df = df.reindex(columns=OUTPUT_COLUMN_MAP.keys()).rename(columns=OUTPUT_COLUMN_MAP)

            self.append_log(f"正在保存文件到: {filePath}")
            if selected_filter.startswith("CSV"):
                final_df.to_csv(filePath, index=False, encoding='utf-8-sig')
            elif selected_filter.startswith("Excel"):
                final_df.to_excel(filePath, index=False, engine='openpyxl')
            elif selected_filter.startswith("JSON"):
                final_df.to_json(filePath, orient='records', indent=4, force_ascii=False)
            
            self.append_log("文件保存成功！")
            QMessageBox.information(self, "成功", f"文件已成功保存到:\n{filePath}")
        except Exception as e:
            self.append_log(f"文件保存失败: {e}")
            QMessageBox.critical(self, "保存失败", f"保存文件时出错:\n{e}")