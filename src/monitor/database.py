"""
数据库模块 - 处理API调用记录的存储和查询
"""
import sqlite3
import json
from datetime import datetime, date
from typing import Dict, List, Optional, Tuple
from pathlib import Path


class APICallDatabase:
    """API调用数据库管理类"""

    def __init__(self, db_path: str = "data/api_monitoring.db"):
        """初始化数据库连接"""
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row  # 使查询结果可以通过列名访问
        self._create_tables()

    def _create_tables(self):
        """创建数据库表"""
        # API调用记录表
        self.conn.execute('''
            CREATE TABLE IF NOT EXISTS api_calls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                endpoint TEXT NOT NULL,
                model TEXT,
                input_tokens INTEGER DEFAULT 0,
                output_tokens INTEGER DEFAULT 0,
                total_tokens INTEGER GENERATED ALWAYS AS (input_tokens + output_tokens) STORED,
                cost DECIMAL(10, 4) DEFAULT 0,
                status_code INTEGER,
                response_time REAL,
                error_message TEXT,
                request_id TEXT,
                raw_response TEXT
            )
        ''')

        # 每日统计表
        self.conn.execute('''
            CREATE TABLE IF NOT EXISTS daily_stats (
                date DATE PRIMARY KEY,
                total_calls INTEGER DEFAULT 0,
                total_tokens INTEGER DEFAULT 0,
                total_cost DECIMAL(10, 2) DEFAULT 0,
                success_rate REAL DEFAULT 0,
                avg_response_time REAL DEFAULT 0,
                error_count INTEGER DEFAULT 0,
                last_updated DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        ''')

        # 模型使用统计表
        self.conn.execute('''
            CREATE TABLE IF NOT EXISTS model_stats (
                model TEXT PRIMARY KEY,
                total_calls INTEGER DEFAULT 0,
                total_tokens INTEGER DEFAULT 0,
                total_cost DECIMAL(10, 2) DEFAULT 0,
                avg_response_time REAL DEFAULT 0,
                first_used DATETIME,
                last_used DATETIME
            )
        ''')

        # 创建索引以提高查询性能
        self.conn.execute('CREATE INDEX IF NOT EXISTS idx_timestamp ON api_calls(timestamp)')
        self.conn.execute('CREATE INDEX IF NOT EXISTS idx_model ON api_calls(model)')
        self.conn.execute('CREATE INDEX IF NOT EXISTS idx_date ON daily_stats(date)')

        self.conn.commit()

    def insert_api_call(self, call_data: Dict):
        """插入一条API调用记录"""
        cursor = self.conn.cursor()
        cursor.execute('''
            INSERT INTO api_calls (
                endpoint, model, input_tokens, output_tokens, cost,
                status_code, response_time, error_message, request_id, raw_response
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ''', (
            call_data.get('endpoint'),
            call_data.get('model'),
            call_data.get('input_tokens', 0),
            call_data.get('output_tokens', 0),
            call_data.get('cost', 0),
            call_data.get('status_code'),
            call_data.get('response_time'),
            call_data.get('error_message'),
            call_data.get('request_id'),
            json.dumps(call_data.get('raw_response', {})) if call_data.get('raw_response') else None
        ))

        # 更新每日统计
        self._update_daily_stats(call_data)

        # 更新模型统计
        self._update_model_stats(call_data)

        self.conn.commit()

    def _update_daily_stats(self, call_data: Dict):
        """更新每日统计数据"""
        today = date.today()
        cursor = self.conn.cursor()

        # 获取今日当前统计
        cursor.execute('SELECT * FROM daily_stats WHERE date = ?', (today,))
        stats = cursor.fetchone()

        if stats:
            # 更新现有记录
            new_calls = stats['total_calls'] + 1
            new_tokens = stats['total_tokens'] + call_data.get('input_tokens', 0) + call_data.get('output_tokens', 0)
            new_cost = stats['total_cost'] + call_data.get('cost', 0)

            # 计算成功率和平均响应时间
            cursor.execute('SELECT COUNT(*) FROM api_calls WHERE DATE(timestamp) = ?', (today,))
            total_calls_today = cursor.fetchone()[0]

            is_success = call_data.get('status_code', 0) == 200
            cursor.execute('''
                SELECT COUNT(*) FROM api_calls
                WHERE DATE(timestamp) = ? AND status_code = 200
            ''', (today,))
            success_calls = cursor.fetchone()[0]

            success_rate = (success_calls / total_calls_today * 100) if total_calls_today > 0 else 0

            cursor.execute('''
                UPDATE daily_stats
                SET total_calls = ?, total_tokens = ?, total_cost = ?,
                    success_rate = ?, last_updated = CURRENT_TIMESTAMP,
                    error_count = total_calls - success_calls
                WHERE date = ?
            ''', (new_calls, new_tokens, new_cost, success_rate, today))
        else:
            # 创建新记录
            is_success = call_data.get('status_code', 0) == 200
            cursor.execute('''
                INSERT INTO daily_stats (
                    date, total_calls, total_tokens, total_cost,
                    success_rate, avg_response_time, error_count
                ) VALUES (?, 1, ?, ?, ?, ?, ?)
            ''', (
                today,
                call_data.get('input_tokens', 0) + call_data.get('output_tokens', 0),
                call_data.get('cost', 0),
                100 if is_success else 0,
                call_data.get('response_time', 0),
                0 if is_success else 1
            ))

    def _update_model_stats(self, call_data: Dict):
        """更新模型使用统计"""
        model = call_data.get('model')
        if not model:
            return

        cursor = self.conn.cursor()

        # 获取模型当前统计
        cursor.execute('SELECT * FROM model_stats WHERE model = ?', (model,))
        stats = cursor.fetchone()

        now = datetime.now()

        if stats:
            # 更新现有记录
            new_calls = stats['total_calls'] + 1
            new_tokens = stats['total_tokens'] + call_data.get('input_tokens', 0) + call_data.get('output_tokens', 0)
            new_cost = stats['total_cost'] + call_data.get('cost', 0)

            # 计算新的平均响应时间
            total_response_time = stats['avg_response_time'] * stats['total_calls'] + call_data.get('response_time', 0)
            new_avg_response_time = total_response_time / new_calls

            cursor.execute('''
                UPDATE model_stats
                SET total_calls = ?, total_tokens = ?, total_cost = ?,
                    avg_response_time = ?, last_used = ?
                WHERE model = ?
            ''', (new_calls, new_tokens, new_cost, new_avg_response_time, now, model))
        else:
            # 创建新记录
            cursor.execute('''
                INSERT INTO model_stats (
                    model, total_calls, total_tokens, total_cost,
                    avg_response_time, first_used, last_used
                ) VALUES (?, 1, ?, ?, ?, ?, ?)
            ''', (
                model,
                call_data.get('input_tokens', 0) + call_data.get('output_tokens', 0),
                call_data.get('cost', 0),
                call_data.get('response_time', 0),
                now,
                now
            ))

    def get_daily_stats(self, days: int = 30) -> List[Dict]:
        """获取最近N天的统计数据"""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM daily_stats
            WHERE date >= date('now', '-{} days')
            ORDER BY date DESC
        '''.format(days))
        return [dict(row) for row in cursor.fetchall()]

    def get_model_stats(self) -> List[Dict]:
        """获取所有模型的使用统计"""
        cursor = self.conn.cursor()
        cursor.execute('SELECT * FROM model_stats ORDER BY total_cost DESC')
        return [dict(row) for row in cursor.fetchall()]

    def get_recent_calls(self, limit: int = 100) -> List[Dict]:
        """获取最近的API调用记录"""
        cursor = self.conn.cursor()
        cursor.execute('''
            SELECT * FROM api_calls
            ORDER BY timestamp DESC
            LIMIT ?
        ''', (limit,))
        return [dict(row) for row in cursor.fetchall()]

    def get_usage_summary(self, period: str = 'today') -> Dict:
        """获取使用情况摘要"""
        cursor = self.conn.cursor()

        if period == 'today':
            date_filter = "DATE(timestamp) = DATE('now')"
        elif period == 'week':
            date_filter = "DATE(timestamp) >= DATE('now', '-7 days')"
        elif period == 'month':
            date_filter = "DATE(timestamp) >= DATE('now', '-30 days')"
        else:
            date_filter = "1=1"  # 全部数据

        cursor.execute(f'''
            SELECT
                COUNT(*) as total_calls,
                SUM(input_tokens + output_tokens) as total_tokens,
                SUM(cost) as total_cost,
                AVG(response_time) as avg_response_time,
                COUNT(CASE WHEN status_code = 200 THEN 1 END) as success_calls,
                COUNT(CASE WHEN status_code != 200 THEN 1 END) as error_calls
            FROM api_calls
            WHERE {date_filter}
        ''')

        result = cursor.fetchone()

        return {
            'total_calls': result['total_calls'] or 0,
            'total_tokens': result['total_tokens'] or 0,
            'total_cost': float(result['total_cost'] or 0),
            'avg_response_time': round(result['avg_response_time'] or 0, 2),
            'success_calls': result['success_calls'] or 0,
            'error_calls': result['error_calls'] or 0,
            'success_rate': round((result['success_calls'] / result['total_calls'] * 100) if result['total_calls'] > 0 else 0, 2)
        }

    def export_data(self, format: str = 'csv', period: str = 'all') -> str:
        """导出数据"""
        # 这里实现数据导出功能
        # 返回导出的文件路径或数据内容
        pass

    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()

    def __enter__(self):
        """上下文管理器入口"""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """上下文管理器出口"""
        self.close()