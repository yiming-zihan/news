#!/usr/bin/env python3
"""
修改 app.py 的指南

在验证完成后自动保存到飞书在线表格，需要进行以下修改：

1. 在文件开头添加导入（第6-12行之后添加）：

try:
    import lark_sheets
    LARK_SHEETS_AVAILABLE = True
except ImportError:
    LARK_SHEETS_AVAILABLE = False
    print("⚠️ 飞书表格模块未安装，将跳过飞书保存功能")


2. 在 generate_validation_stream 函数中，保存本地文件之后（约第610行）添加：

# 保存到飞书在线表格
if LARK_SHEETS_AVAILABLE and use_doubao:
    yield f'data: {json.dumps({"type": "info", "message": "☁️ 正在保存到飞书在线表格..."})}\n\n'
    try:
        success, sheet_url = lark_sheets.save_to_lark_sheet(current_df, output_filename.replace('.xlsx', ''))
        if success:
            yield f'data: {json.dumps({"type": "info", "message": f"✅ 已保存到飞书在线表格: {sheet_url}"})}\n\n'
        else:
            yield f'data: {json.dumps({"type": "info", "message": f"⚠️ 飞书保存失败: {sheet_url}"})}\n\n'
    except Exception as e:
        yield f'data: {json.dumps({"type": "info", "message": f"⚠️ 飞书保存出错: {str(e)}"})}\n\n'


3. 在 yield complete 消息之前添加飞书链接：

lark_sheet_url = sheet_url if LARK_SHEETS_AVAILABLE and 'sheet_url' in dir() else ''
yield f'data: {json.dumps({"type": "complete", "success": True, "stats": {"total": len(results), "pass": pass_count, "fail": fail_count, "na": na_count, "pass_rate": pass_rate}, "output_path": output_filename, "lark_sheet_url": lark_sheet_url})}\n\n'
"""

if __name__ == "__main__":
    print(__doc__)
