"""
数据分析模块 - 分析API使用数据和生成报告
"""
import json
import csv
from datetime import datetime, date, timedelta
from typing import Dict, List, Optional, Tuple
import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
from pathlib import Path

from .database import APICallDatabase
from ..config.settings import get_config


class UsageAnalyzer:
    """使用情况分析器"""

    def __init__(self, db: APICallDatabase):
        self.db = db
        self.config = get_config()

    def get_daily_usage(self, days: int = 30) -> pd.DataFrame:
        """获取最近N天的使用统计"""
        cursor = self.db.conn.cursor()
        cursor.execute('''
            SELECT
                date(timestamp) as date,
                COUNT(*) as calls,
                SUM(input_tokens + output_tokens) as tokens,
                SUM(cost) as cost,
                AVG(response_time) as avg_response_time,
                COUNT(CASE WHEN status_code = 200 THEN 1 END) as success_calls,
                COUNT(CASE WHEN status_code != 200 THEN 1 END) as error_calls
            FROM api_calls
            WHERE date(timestamp) >= date('now', '-{} days')
            GROUP BY date(timestamp)
            ORDER BY date DESC
        '''.format(days))

        data = []
        for row in cursor.fetchall():
            data.append({
                'date': row[0],
                'calls': row[1],
                'tokens': row[2],
                'cost': float(row[3] or 0),
                'avg_response_time': round(row[4] or 0, 2),
                'success_rate': round((row[5] / row[1] * 100) if row[1] > 0 else 0, 2)
            })

        return pd.DataFrame(data)

    def get_hourly_distribution(self, days: int = 7) -> pd.DataFrame:
        """获取按小时分布的使用统计"""
        cursor = self.db.conn.cursor()
        cursor.execute('''
            SELECT
                cast(strftime('%H', timestamp) as integer) as hour,
                COUNT(*) as calls,
                SUM(input_tokens + output_tokens) as tokens,
                SUM(cost) as cost
            FROM api_calls
            WHERE timestamp >= datetime('now', '-{} days')
            GROUP BY hour
            ORDER BY hour
        '''.format(days))

        data = []
        for row in cursor.fetchall():
            data.append({
                'hour': row[0],
                'calls': row[1],
                'tokens': row[2],
                'cost': float(row[3] or 0)
            })

        return pd.DataFrame(data)

    def get_model_usage(self) -> pd.DataFrame:
        """获取各模型的使用统计"""
        cursor = self.db.conn.cursor()
        cursor.execute('''
            SELECT
                model,
                COUNT(*) as calls,
                SUM(input_tokens + output_tokens) as tokens,
                SUM(cost) as cost,
                AVG(response_time) as avg_response_time,
                MIN(timestamp) as first_used,
                MAX(timestamp) as last_used
            FROM api_calls
            WHERE model IS NOT NULL AND model != ''
            GROUP BY model
            ORDER BY cost DESC
        ''')

        data = []
        for row in cursor.fetchall():
            data.append({
                'model': row[0],
                'calls': row[1],
                'tokens': row[2],
                'cost': float(row[3] or 0),
                'avg_response_time': round(row[4] or 0, 2),
                'first_used': row[5],
                'last_used': row[6]
            })

        return pd.DataFrame(data)

    def get_endpoint_usage(self) -> pd.DataFrame:
        """获取各端点的使用统计"""
        cursor = self.db.conn.cursor()
        cursor.execute('''
            SELECT
                endpoint,
                COUNT(*) as calls,
                AVG(response_time) as avg_response_time,
                COUNT(CASE WHEN status_code = 200 THEN 1 END) as success_calls,
                COUNT(CASE WHEN status_code != 200 THEN 1 END) as error_calls
            FROM api_calls
            GROUP BY endpoint
            ORDER BY calls DESC
        ''')

        data = []
        for row in cursor.fetchall():
            total_calls = row[1]
            data.append({
                'endpoint': row[0],
                'calls': total_calls,
                'avg_response_time': round(row[2] or 0, 2),
                'success_rate': round((row[3] / total_calls * 100) if total_calls > 0 else 0, 2)
            })

        return pd.DataFrame(data)

    def get_error_analysis(self) -> pd.DataFrame:
        """获取错误分析"""
        cursor = self.db.conn.cursor()
        cursor.execute('''
            SELECT
                status_code,
                error_message,
                COUNT(*) as count,
                MAX(timestamp) as last_occurrence
            FROM api_calls
            WHERE status_code != 200
            GROUP BY status_code, error_message
            ORDER BY count DESC
        ''')

        data = []
        for row in cursor.fetchall():
            data.append({
                'status_code': row[0],
                'error_message': row[1] or 'Unknown error',
                'count': row[2],
                'last_occurrence': row[3]
            })

        return pd.DataFrame(data)

    def get_cost_trend(self, days: int = 30) -> Dict:
        """获取费用趋势分析"""
        df = self.get_daily_usage(days)
        if df.empty:
            return {}

        # 计算趋势
        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')

        # 7日移动平均
        df['cost_ma7'] = df['cost'].rolling(window=7).mean()

        # 预测下个月费用（基于最近7日平均）
        recent_avg = df.tail(7)['cost'].mean()
        monthly_projection = recent_avg * 30

        return {
            'daily_data': df.to_dict('records'),
            'monthly_projection': round(monthly_projection, 2),
            'avg_daily_cost': round(df['cost'].mean(), 2),
            'peak_daily_cost': round(df['cost'].max(), 2),
            'total_cost': round(df['cost'].sum(), 2)
        }

    def generate_report(self, period: str = 'week') -> Dict:
        """生成使用报告"""
        # 确定时间范围
        if period == 'today':
            days = 1
        elif period == 'week':
            days = 7
        elif period == 'month':
            days = 30
        else:
            days = 7

        # 收集各类数据
        usage_summary = self.db.get_usage_summary('today' if days == 1 else
                                                 'week' if days == 7 else 'month')

        daily_usage = self.get_daily_usage(days)
        model_usage = self.get_model_usage()
        error_analysis = self.get_error_analysis()
        cost_trend = self.get_cost_trend(days)

        # 生成报告
        report = {
            'period': period,
            'date_range': {
                'start': (date.today() - timedelta(days=days-1)).isoformat(),
                'end': date.today().isoformat()
            },
            'summary': usage_summary,
            'daily_usage': daily_usage.to_dict('records') if not daily_usage.empty else [],
            'top_models': model_usage.head(5).to_dict('records') if not model_usage.empty else [],
            'errors': error_analysis.to_dict('records') if not error_analysis.empty else [],
            'cost_analysis': cost_trend,
            'recommendations': self._generate_recommendations(usage_summary, model_usage)
        }

        return report

    def _generate_recommendations(self, summary: Dict, model_usage: pd.DataFrame) -> List[str]:
        """生成优化建议"""
        recommendations = []

        # 基于费用建议
        if summary['total_cost'] > 50:
            recommendations.append("💰 您本月API费用较高，建议优化使用以降低成本")

        # 基于模型使用建议
        if not model_usage.empty:
            # 找出最贵的模型
            most_expensive = model_usage.loc[model_usage['cost'].idxmax()]
            if most_expensive['cost'] > summary['total_cost'] * 0.7:
                recommendations.append(f"⚙️ 大部分费用来自 {most_expensive['model']} 模型，考虑是否可以使用更经济的模型")

        # 基于错误率建议
        if summary['error_rate'] > 5:
            recommendations.append(f"❌ API错误率较高 ({summary['error_rate']:.1f}%)，建议检查网络连接和请求参数")

        # 基于响应时间建议
        if summary['avg_response_time'] > 5:
            recommendations.append(f"⏱️ 平均响应时间较长 ({summary['avg_response_time']:.1f}s)，建议优化请求以减少延迟")

        # 基于Token使用建议
        if summary['total_calls'] > 0:
            avg_tokens = summary['total_tokens'] / summary['total_calls']
            if avg_tokens > 5000:
                recommendations.append(f"📝 平均每次调用Token较多 ({avg_tokens:.0f})，建议精简请求内容")

        if not recommendations:
            recommendations.append("✅ 使用情况正常，继续保持！")

        return recommendations

    def export_to_csv(self, filepath: str, period: str = 'month'):
        """导出数据到CSV文件"""
        # 获取数据
        daily_usage = self.get_daily_usage(30 if period == 'month' else 7)
        model_usage = self.get_model_usage()

        # 写入CSV
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)

        with open(filepath, 'w', newline='', encoding='utf-8') as f:
            writer = csv.writer(f)

            # 写入每日使用统计
            writer.writerow(['=== 每日使用统计 ==='])
            writer.writerow(['日期', '调用次数', 'Token数', '费用(元)', '成功率(%)', '平均响应时间(ms)'])
            for _, row in daily_usage.iterrows():
                writer.writerow([
                    row['date'],
                    row['calls'],
                    row['tokens'],
                    row['cost'],
                    row['success_rate'],
                    row['avg_response_time']
                ])

            writer.writerow([])  # 空行

            # 写入模型使用统计
            writer.writerow(['=== 模型使用统计 ==='])
            writer.writerow(['模型', '调用次数', 'Token数', '费用(元)', '平均响应时间(ms)'])
            for _, row in model_usage.iterrows():
                writer.writerow([
                    row['model'],
                    row['calls'],
                    row['tokens'],
                    row['cost'],
                    row['avg_response_time']
                ])

    def create_usage_chart(self, filepath: str, days: int = 30):
        """创建使用情况图表"""
        # 设置中文字体
        plt.rcParams['font.sans-serif'] = ['SimHei', 'Arial Unicode MS']
        plt.rcParams['axes.unicode_minus'] = False

        # 获取数据
        df = self.get_daily_usage(days)
        if df.empty:
            print("没有数据可绘制图表")
            return

        df['date'] = pd.to_datetime(df['date'])
        df = df.sort_values('date')

        # 创建图表
        fig, ((ax1, ax2), (ax3, ax4)) = plt.subplots(2, 2, figsize=(15, 10))
        fig.suptitle(f'API使用情况统计（最近{days}天）', fontsize=16)

        # 1. 每日调用次数
        ax1.plot(df['date'], df['calls'], marker='o', color='#2E86AB')
        ax1.set_title('每日调用次数')
        ax1.set_xlabel('日期')
        ax1.set_ylabel('调用次数')
        ax1.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
        ax1.xaxis.set_major_locator(mdates.DayLocator(interval=max(1, days//10)))
        plt.setp(ax1.xaxis.get_majorticklabels(), rotation=45)

        # 2. 每日Token使用量
        ax2.plot(df['date'], df['tokens'], marker='s', color='#A23B72')
        ax2.set_title('每日Token使用量')
        ax2.set_xlabel('日期')
        ax2.set_ylabel('Token数')
        ax2.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
        ax2.xaxis.set_major_locator(mdates.DayLocator(interval=max(1, days//10)))
        plt.setp(ax2.xaxis.get_majorticklabels(), rotation=45)

        # 3. 每日费用
        ax3.plot(df['date'], df['cost'], marker='^', color='#F18F01')
        ax3.set_title('每日费用')
        ax3.set_xlabel('日期')
        ax3.set_ylabel('费用（元）')
        ax3.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
        ax3.xaxis.set_major_locator(mdates.DayLocator(interval=max(1, days//10)))
        plt.setp(ax3.xaxis.get_majorticklabels(), rotation=45)

        # 4. 成功率
        ax4.plot(df['date'], df['success_rate'], marker='d', color='#C73E1D')
        ax4.set_title('API成功率')
        ax4.set_xlabel('日期')
        ax4.set_ylabel('成功率（%）')
        ax4.set_ylim(0, 100)
        ax4.xaxis.set_major_formatter(mdates.DateFormatter('%m-%d'))
        ax4.xaxis.set_major_locator(mdates.DayLocator(interval=max(1, days//10)))
        plt.setp(ax4.xaxis.get_majorticklabels(), rotation=45)

        # 调整布局
        plt.tight_layout()

        # 保存图表
        filepath = Path(filepath)
        filepath.parent.mkdir(parents=True, exist_ok=True)
        plt.savefig(filepath, dpi=300, bbox_inches='tight')
        plt.close()

        print(f"图表已保存到: {filepath}")