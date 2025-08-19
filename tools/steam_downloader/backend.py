# -*- coding: utf-8 -*-

"""
Steam 评论下载器 - 后端核心逻辑模块
"""

import requests
import pandas as pd
import time
from PyQt6.QtCore import QObject, pyqtSignal

# 沿用原脚本中的常量定义
API_FIELD_AUTHOR = 'author'
API_FIELD_REVIEW = 'review'
API_FIELD_VOTES_UP = 'votes_up'
API_FIELD_PLAYTIME = 'playtime_at_review'
COL_PLAYTIME_HOURS = 'playtime_at_review_hours'
OUTPUT_COLUMN_MAP = {
    'recommendationid': 'recommendation_id', 'steamid': 'author_steamid',
    'num_games_owned': 'author_num_games_owned', 'num_reviews': 'author_num_reviews',
    COL_PLAYTIME_HOURS: 'playtime_at_review_hours', 'language': 'language',
    'review': 'review_text', 'timestamp_created': 'created_time', 'timestamp_updated': 'updated_time',
    'voted_up': 'is_recommended', 'votes_up': 'votes_helpful', 'votes_funny': 'votes_funny',
    'weighted_vote_score': 'weighted_vote_score', 'comment_count': 'comment_count',
    'steam_purchase': 'is_steam_purchase', 'received_for_free': 'is_received_for_free',
    'written_during_early_access': 'is_early_access_review'
}

class SteamDownloaderBackend(QObject):
    """
    封装了 Steam 评论下载和处理的核心业务逻辑。
    此类将在一个独立的工作线程中运行，并通过信号与 GUI 线程进行通信。
    """

    # --- 自定义信号 ---
    # 信号1: 进度更新信号
    # 参数: 当前值 (int), 最大值 (int), 消息 (str)
    progress_updated = pyqtSignal(int, int, str)

    # 信号2: 日志消息信号
    # 参数: 消息 (str)
    log_message = pyqtSignal(str)

    # 信号3: 任务完成信号
    # 参数: 成功状态 (bool), 结果 (pandas.DataFrame 或 错误信息 str)
    finished = pyqtSignal(bool, object)

    def __init__(self, config: dict):
        """
        初始化后端处理器。

        Args:
            config (dict): 包含所有从 GUI 界面收集的参数的字典。
        """
        super().__init__()
        self.config = config
        self.session = self._create_session()
        self._is_cancelled = False

    def _create_session(self) -> requests.Session:
        """创建一个配置好请求头的 Session 对象。"""
        session = requests.Session()
        session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        })
        return session

    def run(self):
        """
        主执行函数，由 Worker 线程调用。
        """
        try:
            # --- 1. 下载评论 ---
            raw_reviews = self._get_reviews()
            if not raw_reviews:
                if not self._is_cancelled:
                    self.log_message.emit("未能下载到任何评论，或任务被提前终止。")
                self.finished.emit(True, pd.DataFrame()) # 即使没有数据，也算成功完成
                return

            df = pd.DataFrame(raw_reviews)

            # --- 2. 处理和筛选 ---
            self.log_message.emit("下载完成，开始进行数据处理和筛选...")
            filtered_df = self._process_and_filter(df)
            
            # --- 3. 排序 ---
            sorted_df = self._sort_reviews(filtered_df)

            self.log_message.emit("所有处理步骤完成！")
            self.finished.emit(True, sorted_df)

        except Exception as e:
            self.log_message.emit(f"发生严重错误: {e}")
            self.finished.emit(False, str(e))

    def cancel(self):
        """从外部请求取消任务。"""
        self.log_message.emit("收到取消请求...将在当前网络请求完成后停止。")
        self._is_cancelled = True

    def _get_reviews(self) -> list:
        """从 Steam API 分页获取评论。"""
        app_id = self.config['app_id']
        max_reviews = self.config['limit']
        
        # 从配置字典中构建API参数
        api_params = {
            'json': 1,
            'language': self.config['lang'],
            'day_range': self.config['day_range'],
            'review_type': self.config['review_type'],
            'purchase_type': self.config['purchase_type'],
            'num_per_page': 100,
            'filter': 'all'
        }
        
        base_url = f"https://store.steampowered.com/appreviews/{app_id}"
        all_reviews = []
        cursor = '*'
        retry_wait = 5

        # 发射初始进度信号
        self.progress_updated.emit(0, max_reviews, f"准备下载 App ID: {app_id}")

        while len(all_reviews) < max_reviews and not self._is_cancelled:
            api_params['cursor'] = cursor
            try:
                response = self.session.get(url=base_url, params=api_params, timeout=20)
                response.raise_for_status()
                data = response.json()
                
                if data.get('success') != 1:
                    error_msg = data.get('error', '未知API错误')
                    self.log_message.emit(f"API 请求失败: {error_msg}")
                    break

                reviews = data.get('reviews', [])
                if not reviews:
                    self.log_message.emit("API 返回了空的评论列表，可能已获取完所有可用评论。")
                    break

                num_to_add = min(len(reviews), max_reviews - len(all_reviews))
                all_reviews.extend(reviews[:num_to_add])
                
                # 发射进度更新信号
                self.progress_updated.emit(len(all_reviews), max_reviews, "正在下载...")
                
                new_cursor = data.get('cursor')
                if not new_cursor or new_cursor == cursor:
                    self.log_message.emit("已到达最后一页评论，下载结束。")
                    break
                cursor = new_cursor
                time.sleep(0.5)

            except requests.exceptions.RequestException as e:
                self.log_message.emit(f"网络错误: {e}，将在 {retry_wait} 秒后重试...")
                time.sleep(retry_wait)
                retry_wait = min(retry_wait * 2, 60)
                continue
        
        if self._is_cancelled:
            self.log_message.emit("任务已被取消。")

        return all_reviews

    def _process_and_filter(self, df: pd.DataFrame) -> pd.DataFrame:
        """对原始 DataFrame 进行数据清洗、格式转换和条件筛选。"""
        if df.empty:
            return df

        # 省略了原脚本中的一些打印语句，只保留核心逻辑
        df.drop_duplicates(subset=['recommendationid'], keep='first', inplace=True)
        if API_FIELD_AUTHOR in df.columns:
            author_df = pd.json_normalize(df[API_FIELD_AUTHOR].to_list())
            df = pd.concat([df.drop(columns=[API_FIELD_AUTHOR]), author_df], axis=1)

        df[API_FIELD_REVIEW] = df[API_FIELD_REVIEW].astype(str).str.strip()
        df['timestamp_created'] = pd.to_datetime(df['timestamp_created'], unit='s', errors='coerce')
        df['timestamp_updated'] = pd.to_datetime(df['timestamp_updated'], unit='s', errors='coerce')
        df[COL_PLAYTIME_HOURS] = (df.get(API_FIELD_PLAYTIME, 0) / 60).round(2)

        conditions = []
        if self.config['min_len'] > 0:
            conditions.append(df[API_FIELD_REVIEW].str.len() >= self.config['min_len'])
        if self.config['min_votes'] > 0:
            conditions.append(df[API_FIELD_VOTES_UP] >= self.config['min_votes'])
        if self.config['min_playtime'] > 0:
            conditions.append(df[COL_PLAYTIME_HOURS] >= self.config['min_playtime'])
        
        if not conditions:
            return df

        if self.config['filter_mode'] == 'and':
            final_mask = pd.concat(conditions, axis=1).all(axis=1)
        else:
            final_mask = pd.concat(conditions, axis=1).any(axis=1)
        
        filtered_df = df[final_mask].copy()
        self.log_message.emit(f"筛选完成，剩余 {len(filtered_df)} 条评论。")
        return filtered_df
        
    def _sort_reviews(self, df: pd.DataFrame) -> pd.DataFrame:
        """根据配置对 DataFrame 进行排序。"""
        sort_by = self.config.get('sort_by')
        if df.empty or not sort_by:
            return df
        
        sort_key_map = {'time': 'timestamp_created', 'playtime': COL_PLAYTIME_HOURS,
                        'votes': API_FIELD_VOTES_UP, 'score': 'weighted_vote_score'}
        sort_col = sort_key_map.get(sort_by)
        is_ascending = (self.config['sort_order'] == 'asc')

        if sort_col and sort_col in df.columns:
            self.log_message.emit(f"正在按 '{sort_by}' ({'升序' if is_ascending else '降序'}) 排序...")
            return df.sort_values(by=sort_col, ascending=is_ascending)
        else:
            self.log_message.emit(f"警告: 无效的排序键 '{sort_by}'，跳过排序。")
            return df