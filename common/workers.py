# -*- coding: utf-8 -*-

"""
通用工作线程模块
"""

from PyQt6.QtCore import QObject, QThread, pyqtSignal

class Worker(QThread):
    """
    一个通用的工作线程，设计用于执行一个继承自 QObject 的 "任务 (task)"。

    这个线程会将传入的 task 对象移动到自己所在的线程环境中，
    然后调用该 task 对象的 run() 方法来执行具体的工作。
    这样做的好处是，可以让耗时的代码 (如网络请求、文件读写) 与 GUI 主线程分离，
    避免界面冻结。

    使用方法:
    1. 创建一个包含核心逻辑的类 (如 Downloader)，该类必须继承自 QObject 且有一个 run() 方法。
    2. task = Downloader(...)
    3. worker = Worker(task)
    4. worker.start() # 线程启动后会自动调用 task.run()
    """

    def __init__(self, task: QObject, parent=None):
        """
        初始化工作线程。

        Args:
            task (QObject): 需要在子线程中运行的任务对象。该对象必须有一个名为 `run` 的方法。
            parent (QObject, optional): 父对象。默认为 None。
        """
        super().__init__(parent)
        self.task = task

    def run(self):
        """
        QThread 的核心函数，在调用 start() 后自动执行。
        """
        # 将任务对象移动到当前 (子) 线程
        self.task.moveToThread(self)
        
        # 检查任务对象是否有 run 方法，如果有则执行
        # 这样设计更加灵活，允许传入不同类型的任务对象
        if hasattr(self.task, 'run'):
            self.task.run()