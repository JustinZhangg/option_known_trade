
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
import seaborn as sns

# 设置绘图风格
sns.set(style="darkgrid")
plt.rcParams['font.sans-serif'] = ['SimHei'] # 用来正常显示中文标签
plt.rcParams['axes.unicode_minus'] = False

class InformedTradingDetector:
    def __init__(self, start_date='2025-01-02', end_date='2026-01-01'):
        self.start_date = start_date
        self.end_date = end_date
        self.underlying_data = None
    
    def get_underlying_data(self):
        """
        第一步：获取沪深300指数历史数据
        作为验证的基准（Benchmark）
        
        
        # 获取沪深300指数日线数据
        index_df = ak.stock_zh_index_daily(symbol="sh000300")
        """
        print(f"正在获取沪深300指数数据 ({self.start_date} - {self.end_date})...")
        index_df = pd.read_excel('300index.xlsx')  # 假设你有一个本地CSV文件
        index_df.dropna(axis=1,inplace=True)
        # 数据清洗与截取
        index_df['date'] = pd.to_datetime(index_df['date'])
        mask = (index_df['date'] >= pd.to_datetime(self.start_date)) & (index_df['date'] <= pd.to_datetime(self.end_date))
        self.underlying_data = index_df.loc[mask].reset_index(drop=True)
        #print(self.underlying_data)
        print("✅ 指数数据获取完毕")
        return self.underlying_data

    def calculate_historical_volatility(self, window=20):
        """
        计算标的的历史波动率 (HV)
        如果期权隐含波动率 (IV) 远高于此值，就是知情交易的信号
        """
        df = self.underlying_data
        #print(df)
        df['log_ret'] = np.log(df['close'] / df['close'].shift(1))
        # 年化波动率
        df['HV_20'] = df['log_ret'].rolling(window=window).std() * np.sqrt(252) * 100
        
        return df

    def analyze_option_signals(self, option_df):
        """
        🔥🔥🔥 核心部分：知情交易信号计算 🔥🔥🔥
        
        由于免费接口难以获取完整的历史期权链，这里模拟了数据结构。
        如果你有期权日线数据 (CSV)，请传入 option_df。
        
        option_df 需包含: [date, type(call/put), volume, open_interest, strike_price, close_price]
        """
        
        results = []
        
        # 按日期分组计算当天的信号
        for date, group in option_df.groupby('date'):
            # 1. 计算成交量 PCR (Volume Put-Call Ratio)
            # 逻辑：一般市场大跌前 PCR 会飙升；但如果是"买入看涨"的知情交易，PCR会异常下降
            call_vol = group[group['type'] == 'call']['volume'].sum()
            put_vol = group[group['type'] == 'put']['volume'].sum()
            
            pcr_volume = put_vol / call_vol if call_vol > 0 else 0
            
            # 2. 模拟 IV 偏度 (Skew) 捕捉
            # 逻辑：计算虚值Call(OTM Call)的价格涨幅力度
            # 简单算法：看涨期权总持仓量变化 vs 看跌期权总持仓变化
            call_oi_change = group[group['type'] == 'call']['open_interest'].diff().sum()
            
            results.append({
                'date': date,
                'PCR_Volume': pcr_volume,
                'Call_OI_Change': call_oi_change
            })
            
        return pd.DataFrame(results)

    def plot_verification(self):
            """
            可视化：将指数走势与波动率/信号画在一起
            更新逻辑：包含“收盘价离最低点大幅拉升”的情况
            """
            if self.underlying_data is None:
                self.get_underlying_data()
            
            # 确保数据是数值型，避免计算报错
            df = self.calculate_historical_volatility()
            df['close'] = pd.to_numeric(df['close'])
            df['low'] = pd.to_numeric(df['low'])
            
            fig, ax1 = plt.subplots(figsize=(14, 7)) #稍微调大一点画布
            
            # 绘制指数走势
            ax1.plot(df['date'], df['close'], color='#1f77b4', label='沪深300指数', linewidth=1.2, alpha=0.8)
            ax1.set_ylabel('指数点位', color='#1f77b4', fontweight='bold')
            ax1.tick_params(axis='y', labelcolor='#1f77b4')
            
            # --- 🔥 修改核心筛选逻辑 🔥 ---
            # 条件1：单日涨幅超过 1.5%
            condition_1 = df['close'].pct_change() > 0.015
            
            # 条件2：收盘价较当日最低价拉升超过 1.5% (捕捉深V反转或长下影线)
            # 计算公式：(Close - Low) / Low
            condition_2 = (df['close'] - df['low']) / df['low'] > 0.015
            
            # 取并集：满足任一条件即判定为“大幅拉升日”
            spikes = df[condition_1 | condition_2].copy()
            
            # 打印筛选出来的日期，方便你手动核对
            print(f"共筛选出 {len(spikes)} 个大幅拉升日 (含日内反转):")
            print(spikes[['date', 'low', 'close']].tail(10)) # 只打印最后10个看看
            
            # ---------------------------
            
            # 绘制波动率
            ax2 = ax1.twinx()
            ax2.plot(df['date'], df['HV_20'], color='orange', linestyle='--', label='20日历史波动率', alpha=0.5)
            ax2.set_ylabel('波动率 (HV) %', color='orange', fontweight='bold')
            
            # 标记大幅拉升点
            # 使用 scatter 画出红点，并加大一点尺寸方便观察
            ax1.scatter(spikes['date'], spikes['close'], color='#d62728', s=50, zorder=5, label='拉升信号 (涨幅>1.5% 或 V反>1.5%)')
            
            plt.title('沪深300指数知情交易验证：价格拉升与波动率关系', fontsize=16, fontweight='bold')
            
            # 合并图例
            lines1, labels1 = ax1.get_legend_handles_labels()
            lines2, labels2 = ax2.get_legend_handles_labels()
            ax1.legend(lines1 + lines2, labels1 + labels2, loc='upper left', frameon=True, shadow=True)
            
            plt.tight_layout()
            plt.show()


# --- 执行部分 ---
if __name__ == "__main__":
    # 初始化检测器
    detector = InformedTradingDetector(start_date='20250101', end_date='20251231')
    
    # 1. 运行基础验证（查看指数与波动率）
    detector.plot_verification()
    
    print("\n💡 分析提示：")
    print("图中红点为大幅拉升日。")
    print("请观察红点前 3-5 天，橙色虚线（波动率）是否处于极低位置？")
    print("如果波动率极低，且此时你手中有期权数据看到 IV 飙升，那就是确凿的知情交易证据。")