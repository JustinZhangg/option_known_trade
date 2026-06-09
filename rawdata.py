import pandas as pd
import numpy as np

# 读取最新成分股快照
latest_df = pd.read_excel('index500_content.xlsx')
latest_chg_df = pd.read_excel('latest_500chg.xlsx')

# 读取历史变动记录
changes_df = pd.read_excel('historical_500chg.xlsx')

# 将变动日期转换为日期类型
changes_df['变动日期'] = pd.to_datetime(changes_df['变动日期'])

# 将变动类型替换为数值
changes_df['纳入状态'] = changes_df['变动类型'].replace({'调入': 1, '调出': 0})

# 重塑数据，创建股票代码与变动日期的矩阵
pivot_df = changes_df.pivot_table(
    index='股票代码',
    columns='变动日期',
    values='纳入状态',
    fill_value=0
)

# 按行前向填充，确定股票在变动日期之间的状态
filled_df = pivot_df.fillna(method='ffill', axis=1)
# 将NaN替换为0（表示该股票在该日期之前尚未被纳入指数）
filled_df = filled_df.fillna(0)
# 转置矩阵，使日期成为行索引
transposed_df = filled_df.T

# 重采样为月度数据，并前向填充
monthly_matrix = transposed_df.resample('M').ffill()
# 如果需要每日数据，可将 'M' 改为 'D'

# 确保最新成分股都在矩阵中
all_stocks = latest_chg_df['股票代码'].unique()
monthly_matrix = monthly_matrix.reindex(columns=all_stocks, fill_value=0)

# 保存为Excel文件
monthly_matrix.to_excel('csi500_historical_components.xlsx', index=True)