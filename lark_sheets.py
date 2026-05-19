#!/usr/bin/env python3
"""
飞书电子表格操作模块
用于将验证结果写入飞书在线表格
支持实时写入：验证完成一条写入一条
"""

import json
import subprocess
import os
import re
from datetime import datetime

LARK_CLI_PATH = '/opt/homebrew/Cellar/node/26.0.0/lib/node_modules/@larksuite/cli/scripts/run.js'

# 飞书电子表格的 spreadsheet token
SPREADSHEET_TOKEN = 'RivtsihPChDjZgtbYFYcb85bnlf'
# 完整的飞书表格 URL
SPREADSHEET_URL = f'https://bytedance.larkoffice.com/sheets/{SPREADSHEET_TOKEN}'

def run_lark_cli_command(command_args):
    """执行 lark-cli 命令"""
    cmd = ['node', LARK_CLI_PATH] + command_args
    try:
        result = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=30
        )
        if result.returncode != 0:
            print(f"lark-cli 命令失败: {result.stderr}")
            return None
        return json.loads(result.stdout) if result.stdout else None
    except subprocess.TimeoutExpired:
        print("lark-cli 命令超时")
        return None
    except Exception as e:
        print(f"执行 lark-cli 命令失败: {e}")
        return None

def process_filename_for_sheet(original_filename):
    """处理文件名，将其转换为适合作为 sheet 名称的格式"""
    name = original_filename
    if name.endswith('.xlsx'):
        name = name[:-5]
    elif name.endswith('.xls'):
        name = name[:-4]
    
    current_time = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    time_patterns = [
        (r'\d{8}_\d{6}', current_time),
        (r'\d{8}-\d{6}', current_time.replace('_', '-')),
        (r'\d{14}', datetime.now().strftime('%Y%m%d%H%M%S')),
        (r'\d{10}', current_time),
        (r'\d{8}', current_time.split('_')[0]),
    ]
    
    for pattern, replacement in time_patterns:
        match = re.search(pattern, name)
        if match:
            name = name[:match.start()] + replacement + name[match.end():]
            break
    
    return name

def create_sheet_with_header(sheet_name, headers):
    """创建新的 sheet 并写入表头"""
    print(f"正在创建 sheet: {sheet_name}")
    
    result = run_lark_cli_command([
        'sheets', '+create-sheet',
        '--url', SPREADSHEET_URL,
        '--title', sheet_name
    ])
    
    if not result or not result.get('ok'):
        print(f"❌ Sheet 创建失败: {result}")
        return False, "创建 sheet 失败"
    
    sheet_id = result.get('data', {}).get('sheet_id')
    print(f"✅ Sheet 创建成功: {sheet_name} (ID: {sheet_id})")
    
    print(f"正在写入表头...")
    values_json = json.dumps([headers], ensure_ascii=False)
    
    col_count = len(headers)
    from openpyxl.utils import get_column_letter
    end_col = get_column_letter(col_count)
    range_str = f'{sheet_id}!A1:{end_col}1'
    
    write_result = run_lark_cli_command([
        'sheets', '+write',
        '--url', SPREADSHEET_URL,
        '--sheet-id', sheet_id,
        '--range', range_str,
        '--values', values_json
    ])
    
    if write_result and write_result.get('ok'):
        print(f"✅ 表头写入成功")
        return True, sheet_id
    else:
        print(f"❌ 表头写入失败: {write_result}")
        return False, "写入表头失败"

def write_all_data_to_sheet(sheet_id, df):
    """一次性写入所有数据到sheet"""
    import pandas as pd
    
    print(f"正在一次性写入所有数据到 sheet {sheet_id}...")
    print(f"DataFrame 形状: {df.shape}")
    print(f"DataFrame 列名: {list(df.columns)}")
    print(f"DataFrame 前3行数据:")
    print(df.head(3).to_string())
    
    data_rows = []
    for idx, row in df.iterrows():
        row_data = []
        for value in row:
            if pd.isna(value):
                row_data.append('')
            else:
                row_data.append(str(value))
        data_rows.append(row_data)
    
    if not data_rows:
        print("⚠️ 没有数据需要写入")
        return True
    
    print(f"准备写入 {len(data_rows)} 行数据，每行有 {len(data_rows[0])} 列")
    
    values_json = json.dumps(data_rows, ensure_ascii=False)
    
    # 计算范围：第2行开始（A2），根据数据行数确定结束列
    row_count = len(data_rows)
    if row_count > 0:
        col_count = len(data_rows[0])
        from openpyxl.utils import get_column_letter
        end_col = get_column_letter(col_count)
        range_str = f'{sheet_id}!A2:{end_col}{row_count + 1}'
    else:
        range_str = f'{sheet_id}!A2'
    
    print(f"写入范围: {range_str}")
    
    result = run_lark_cli_command([
        'sheets', '+write',
        '--url', SPREADSHEET_URL,
        '--sheet-id', sheet_id,
        '--range', range_str,
        '--values', values_json
    ])
    
    print(f"写入结果: {result}")
    
    if result and result.get('ok'):
        print(f"✅ 一次性写入 {len(data_rows)} 行数据成功")
        return True
    else:
        print(f"❌ 数据写入失败: {result}")
        return False

def update_cell_in_sheet(sheet_id, row_index, col_letter, value):
    """更新单个单元格"""
    print(f"正在更新单元格 {sheet_id}!{col_letter}{row_index} = {value}")
    
    values_json = json.dumps([[str(value)]], ensure_ascii=False)
    
    result = run_lark_cli_command([
        'sheets', '+write',
        '--url', SPREADSHEET_URL,
        '--sheet-id', sheet_id,
        '--range', f'{sheet_id}!{col_letter}{row_index}',
        '--values', values_json
    ])
    
    if result and result.get('ok'):
        print(f"✅ 单元格更新成功")
        return True
    else:
        print(f"❌ 单元格更新失败: {result}")
        return False

def append_row_to_sheet(sheet_id, row_data, row_index):
    """追加一行数据到 sheet"""
    print(f"正在追加数据到 sheet {sheet_id}...")
    
    values_json = json.dumps([row_data], ensure_ascii=False)
    
    col_count = len(row_data)
    from openpyxl.utils import get_column_letter
    end_col = get_column_letter(col_count)
    range_str = f'{sheet_id}!A{row_index}:{end_col}{row_index}'
    
    result = run_lark_cli_command([
        'sheets', '+write',
        '--url', SPREADSHEET_URL,
        '--sheet-id', sheet_id,
        '--range', range_str,
        '--values', values_json
    ])
    
    if result and result.get('ok'):
        print(f"✅ 数据追加成功")
        return True
    else:
        print(f"❌ 数据追加失败: {result}")
        return False

def save_to_lark_sheet(df, original_filename):
    """将 DataFrame 保存到飞书电子表格"""
    sheet_name = process_filename_for_sheet(original_filename)
    
    print(f"\n{'='*80}")
    print(f"🚀 开始保存到飞书在线表格...")
    print(f"📝 原始文件名: {original_filename}")
    print(f"📋 Sheet 名称: {sheet_name}")
    print(f"{'='*80}\n")
    
    success, sheet_id = create_sheet_with_header(sheet_name, list(df.columns))
    if not success:
        return False, sheet_id
    
    if write_all_data_to_sheet(sheet_id, df):
        print(f"\n{'='*80}")
        print(f"✅ 验证结果已保存到飞书在线表格!")
        print(f"🔗 表格地址: {SPREADSHEET_URL}")
        print(f"📋 Sheet 名称: {sheet_name}")
        print(f"{'='*80}\n")
        return True, SPREADSHEET_URL
    else:
        return False, "写入数据失败"

if __name__ == "__main__":
    print("飞书电子表格操作模块")
    print(f"配置的电子表格 URL: {SPREADSHEET_URL}")
    
    test_filenames = [
        "验证结果_豆包验证_20260518_143000.xlsx",
        "验证结果_20260518143049.xlsx",
        "测试文件.xlsx"
    ]
    
    print("\n文件名处理测试:")
    for filename in test_filenames:
        processed = process_filename_for_sheet(filename)
        print(f"  {filename} -> {processed}")
    
    result = run_lark_cli_command(['sheets', '+info', '--url', SPREADSHEET_URL])
    if result and result.get('ok'):
        print(f"\n✅ 成功连接到飞书电子表格")
        print(f"📄 表格标题: {result['data']['spreadsheet']['spreadsheet']['title']}")
        print(f"📊 当前包含 {len(result['data']['sheets']['sheets'])} 个 sheets:")
        for sheet in result['data']['sheets']['sheets']:
            print(f"   - {sheet['title']} (ID: {sheet['sheet_id']})")
    else:
        print(f"❌ 无法连接到飞书电子表格")
