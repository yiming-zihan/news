#!/usr/bin/env python3
"""
LLM回复验证工具 - 支持豆包API和Coze API进行验证
"""

import os
import re
import json
import time
import hashlib
import pandas as pd
from flask import Flask, request, jsonify, render_template
from datetime import datetime
from collections import Counter

# 导入飞书表格操作模块
from lark_sheets import create_sheet_with_header, append_row_to_sheet, write_all_data_to_sheet, update_cell_in_sheet, process_filename_for_sheet

app = Flask(__name__)

UPLOAD_FOLDER = '/Users/bytedance/Desktop/trae/llm_validator/uploads'
OUTPUT_FOLDER = '/Users/bytedance/Desktop/trae/llm_validator/output'
os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
app.config['OUTPUT_FOLDER'] = OUTPUT_FOLDER

doubao_validator = None
coze_validator = None

# 全局状态
should_stop = False
current_results = []
current_df = None
current_output_path = None

def init_doubao_validator():
    """初始化豆包验证器"""
    global doubao_validator
    try:
        from doubao_validator import DoubaoValidator
        doubao_validator = DoubaoValidator()
        return doubao_validator.is_api_configured()
    except Exception as e:
        print(f"初始化豆包验证器失败: {e}")
        return False

def init_coze_validator():
    """初始化Coze验证器"""
    global coze_validator
    try:
        from coze_validator import CozeValidator
        coze_validator = CozeValidator()
        return coze_validator.is_api_configured()
    except Exception as e:
        print(f"初始化Coze验证器失败: {e}")
        return False

class NewsValidator:
    """本地新闻总结验证器"""
    
    def __init__(self):
        self.keyword_patterns = {
            'time': r'(?:今天|昨日|昨日|最近|最新|刚刚|刚刚|近日|日前|近几日|近期)',
            'number': r'(?:第[一二三四五六七八九十\d]+条?|[\d]+条)',
            'title': r'(?:标题[:：]|【.*?】|《.*?》|“.*?”|".*?")',
            'summary': r'(?:总结|概括|综述|要点|摘要)'
        }
    
    def extract_news_titles(self, text):
        """从文本中提取新闻标题"""
        titles = []
        
        title_patterns = [
            r'第[\d]+条新闻[：:]?\s*标题[：:]?\s*(.*?)(?=\n|$)',
            r'【(.*?)】',
            r'《(.*?)》',
            r'“([^”]+)”',
            r'"([^"]+)"',
            r'标题[：:]\s*(.*?)(?=\n|$)'
        ]
        
        for pattern in title_patterns:
            matches = re.findall(pattern, text, re.DOTALL)
            for match in matches:
                title = match.strip()
                if title and len(title) > 5:
                    titles.append(title)
        
        return list(set(titles))
    
    def validate_relevance(self, query, reply):
        """验证回复与查询的相关性"""
        query_lower = query.lower()
        reply_lower = reply.lower()
        
        query_keywords = self._extract_keywords(query_lower)
        reply_keywords = self._extract_keywords(reply_lower)
        
        matched_count = sum(1 for kw in query_keywords if kw in reply_lower)
        match_ratio = matched_count / len(query_keywords) if query_keywords else 0
        
        return match_ratio, query_keywords, reply_keywords
    
    def _extract_keywords(self, text):
        """提取中文关键词"""
        keywords = re.findall(r'[\u4e00-\u9fa5]{2,}', text)
        return list(set(keywords))
    
    def validate_completeness(self, reply, expected_count=3):
        """验证回复的完整性（新闻数量）"""
        news_count = len(self.extract_news_titles(reply))
        return news_count >= expected_count, news_count
    
    def validate_timeliness(self, reply):
        """验证时效性"""
        time_indicators = ['今天', '昨日', '最近', '最新', '刚刚', '近日', '日前', '近几日', '近期']
        has_time_indicator = any(indicator in reply for indicator in time_indicators)
        return has_time_indicator
    
    def validate_summary(self, reply):
        """验证是否包含总结部分"""
        summary_indicators = ['总结', '概括', '综述', '要点', '摘要', '总而言之', '综上所述']
        has_summary = any(indicator in reply for indicator in summary_indicators)
        return has_summary
    
    def validate_format(self, reply):
        """验证格式正确性"""
        issues = []
        
        if len(reply) < 20:
            issues.append("回复内容过短")
        
        if not re.search(r'[\u4e00-\u9fa5]', reply):
            issues.append("缺少中文内容")
        
        return issues
    
    def score_reply(self, query, reply):
        """综合评分：Pass/Fail"""
        score = 0
        reasons = []
        errors = []
        
        if not reply or str(reply).strip() == '' or str(reply).lower() == 'nan':
            return 'Fail', '无回复内容', ['LLM未返回任何有效回复']
        
        reply_text = str(reply).strip()
        
        relevance_ratio, query_kw, reply_kw = self.validate_relevance(query, reply_text)
        if relevance_ratio >= 0.5:
            score += 1
            reasons.append(f"相关性良好（匹配度:{relevance_ratio:.2f}）")
        else:
            errors.append(f"相关性不足（匹配度:{relevance_ratio:.2f}）")
        
        is_complete, news_count = self.validate_completeness(reply_text)
        if is_complete:
            score += 1
            reasons.append(f"新闻数量充足（{news_count}条）")
        else:
            errors.append(f"新闻数量不足（仅{news_count}条，建议至少3条）")
        
        is_timely = self.validate_timeliness(reply_text)
        if is_timely:
            score += 1
            reasons.append("包含时效性标识")
        else:
            errors.append("缺乏时效性标识")
        
        has_summary = self.validate_summary(reply_text)
        if has_summary:
            score += 1
            reasons.append("包含总结内容")
        else:
            errors.append("缺少总结部分")
        
        format_issues = self.validate_format(reply_text)
        if format_issues:
            errors.extend(format_issues)
        
        news_titles = self.extract_news_titles(reply_text)
        if news_titles:
            reasons.append(f"提取到{len(news_titles)}条新闻标题")
        
        if score >= 3 and not errors:
            return 'Pass', '; '.join(reasons), errors
        elif score >= 2:
            return 'Pass', '; '.join(reasons) + ('; '.join([''] + errors) if errors else ''), errors
        else:
            return 'Fail', '; '.join(errors), errors

def process_excel_file(file_path, use_doubao=False):
    """处理Excel文件并生成验证结果，支持"换一批"多轮对话验证，支持news-slot-response类型"""
    df = pd.read_excel(file_path)
    
    if 'Query' not in df.columns or '实际LLM' not in df.columns:
        return None, "Excel文件缺少必要的列（Query或实际LLM）"
    
    validator = NewsValidator()
    results = []
    
    items_for_doubao = []
    news_count = 0
    
    # 先收集所有新闻记录，用于"换一批"时查找前一条回复
    all_news_records = []
    
    for idx, row in df.iterrows():
        final_intent = str(row.get('最终意图', '')).strip()
        
        if final_intent == 'news':
            query = str(row.get('Query', '')).strip()
            llm_reply = row.get('实际LLM', '')
            news_slot_type = row.get('news-slot-response', '')
            all_news_records.append({
                'idx': idx,
                'query': query,
                'reply': str(llm_reply) if pd.notna(llm_reply) else '',
                'news_slot_type': str(news_slot_type) if pd.notna(news_slot_type) else ''
            })
    
    # 处理验证
    refresh_keywords = ['换一批', '再换一批', '换一换']
    
    for record_idx, news_record in enumerate(all_news_records):
        news_count += 1
        idx = news_record['idx']
        query = news_record['query']
        llm_reply = news_record['reply']
        news_slot_type = news_record.get('news_slot_type', '')
        
        if not query or query == 'nan':
            continue
        
        # 查找前一条回复（用于"换一批"场景）
        prev_reply = None
        is_refresh = any(keyword in query for keyword in refresh_keywords)
        
        if is_refresh and record_idx > 0:
            prev_record = all_news_records[record_idx - 1]
            prev_reply = prev_record['reply']
            print(f"检测到换一批场景，记录{record_idx}，query: {query}")
        
        if use_doubao and doubao_validator:
            items_for_doubao.append({
                'idx': idx,
                'query': query,
                'reply': llm_reply,
                'prev_reply': prev_reply,
                'news_slot_type': news_slot_type,
                'category': df.iloc[idx].get('分类', ''),
                'car_model': df.iloc[idx].get('车型', '')
            })
        else:
            score, reason, errors = validator.score_reply(query, llm_reply)
            
            result = {
                '序号': idx + 1,
                'Query': query,
                '实际LLM': llm_reply,
                '评分结果': score,
                '评分理由': reason,
                '错误详情': '; '.join(errors) if errors else '',
                '分类': df.iloc[idx].get('分类', ''),
                '车型': df.iloc[idx].get('车型', ''),
                'news-slot-response': news_slot_type
            }
            results.append(result)
    
    if use_doubao and doubao_validator and items_for_doubao:
        print(f"开始调用豆包API验证 {len(items_for_doubao)} 条数据...")
        doubao_results = doubao_validator.validate_batch(items_for_doubao)
        
        for i, item in enumerate(items_for_doubao):
            doubao_result = doubao_results[i]
            score = doubao_result.get('score', 1)
            reason = doubao_result.get('reason', '')
            
            # 将1/2分标记为失败，3/4分标记为通过
            conclusion = 'Pass' if score >= 3 else 'Fail'
            
            result = {
                '序号': item['idx'] + 1,
                'Query': item['query'],
                '实际LLM': item['reply'],
                '评分': score,
                '评分结果': conclusion,
                '评分理由': reason if score <= 2 else '',
                '分类': item['category'],
                '车型': item['car_model'],
                'news-slot-response': item['news_slot_type'],
                '豆包原始回复': doubao_result.get('original_result', '')
            }
            results.append(result)
    
    print(f"共过滤出 {news_count} 条最终意图为 news 的记录")
    return results, None

@app.route('/')
def index():
    doubao_configured = init_doubao_validator()
    return render_template('index.html', doubao_configured=doubao_configured)

@app.route('/output/<filename>')
def download_output(filename):
    from flask import send_from_directory
    return send_from_directory(OUTPUT_FOLDER, filename)

@app.route('/api/get_config', methods=['GET'])
def get_config():
    try:
        with open('/Users/bytedance/Desktop/trae/llm_validator/config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
        return jsonify({
            'success': True,
            'api_key': config.get('doubao_api_key', ''),
            'model': config.get('doubao_model', '')
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/get_coze_config', methods=['GET'])
def get_coze_config():
    try:
        with open('/Users/bytedance/Desktop/trae/llm_validator/config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
        return jsonify({
            'success': True,
            'api_url': config.get('coze_api_url', ''),
            'authorization': config.get('coze_authorization', ''),
            'bot_id': config.get('coze_bot_id', '')
        })
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/check_doubao')
def check_doubao():
    configured = init_doubao_validator()
    return jsonify({'configured': configured})

@app.route('/api/check_coze')
def check_coze():
    configured = init_coze_validator()
    return jsonify({'configured': configured})

@app.route('/api/validate', methods=['POST'])
def validate_file():
    if 'file' not in request.files:
        return jsonify({'error': '未上传文件'}), 400
    
    file = request.files['file']
    if file.filename == '':
        return jsonify({'error': '文件名不能为空'}), 400
    
    if not file.filename.endswith('.xlsx'):
        return jsonify({'error': '仅支持Excel文件（.xlsx）'}), 400
    
    use_doubao = request.form.get('use_doubao', 'false').lower() == 'true'
    
    if use_doubao and not (doubao_validator and doubao_validator.is_api_configured()):
        return jsonify({'error': '豆包API未配置，请先在config.json中配置API Key和Secret'}), 400
    
    filename = hashlib.md5(f"{file.filename}_{time.time()}".encode()).hexdigest()[:16] + '.xlsx'
    file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(file_path)
    
    try:
        results, error = process_excel_file(file_path, use_doubao=use_doubao)
        if error:
            return jsonify({'error': error}), 400
        
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        suffix = '_豆包验证' if use_doubao else ''
        output_filename = f'验证结果{suffix}_{timestamp}.xlsx'
        output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
        
        results_df = pd.DataFrame(results)
        results_df.to_excel(output_path, index=False)
        
        pass_count = sum(1 for r in results if r['评分结果'] == 'Pass')
        fail_count = len(results) - pass_count
        
        stats = {
            'total': len(results),
            'pass': pass_count,
            'fail': fail_count,
            'pass_rate': round(pass_count / len(results) * 100, 2) if results else 0
        }
        
        return jsonify({
            'success': True,
            'results': results[:10],
            'stats': stats,
            'output_path': output_filename,
            'total_count': len(results),
            'use_doubao': use_doubao
        })
    
    except Exception as e:
        return jsonify({'error': str(e)}), 500

def generate_validation_stream(filename, saved_file_path, use_api=False, api_type='doubao'):
    """生成验证流数据，支持实时写入飞书表格（验证完成一条写入一条）"""
    global should_stop, current_results, current_df, current_output_path
    
    # 导入需要的模块
    import json
    
    # 评分映射
    score_map = {
        1: '1分：完全错误',
        2: '2分：部分正确部分错误',
        3: '3分：正确但不全面',
        4: '4分：完全正确'
    }
    
    # 重置停止标志
    should_stop = False
    
    # 飞书表格相关变量
    lark_sheet_id = None
    lark_sheet_name = None
    lark_headers = None
    
    print("="*80)
    print("🚀 [SSE] 开始流式验证流程")
    print(f"🔧 使用API验证: {use_api}, API类型: {api_type}")
    print("="*80)
    
    try:
        yield f'data: {json.dumps({"type": "info", "message": "🚀 开始批量验证..."})}\n\n'
        
        if not filename or not filename.endswith('.xlsx'):
            yield f'data: {json.dumps({"type": "error", "message": "❌ 仅支持Excel文件（.xlsx）"})}\n\n'
            return
        
        yield f'data: {json.dumps({"type": "info", "message": f"✅ 文件检查通过: {filename}"})}\n\n'
        
        api_name = '豆包API' if api_type == 'doubao' else 'Coze API'
        yield f'data: {json.dumps({"type": "info", "message": f"📝 使用{api_name}验证: {use_api}"})}\n\n'
        
        if use_api:
            if api_type == 'doubao' and not (doubao_validator and doubao_validator.is_api_configured()):
                yield f'data: {json.dumps({"type": "error", "message": "❌ 豆包API未配置"})}\n\n'
                return
            elif api_type == 'coze' and not (coze_validator and coze_validator.is_api_configured()):
                yield f'data: {json.dumps({"type": "error", "message": "❌ Coze API未配置"})}\n\n'
                return
        
        yield f'data: {json.dumps({"type": "info", "message": f"💾 文件已保存"})}\n\n'
        
        df = pd.read_excel(saved_file_path)
        current_df = df.copy()
        yield f'data: {json.dumps({"type": "info", "message": f"📊 读取Excel文件完成，总行数: {len(df)}"})}\n\n'
        
        # 使用原始表头（不新增列）
        lark_headers = list(df.columns)
        
        # 创建飞书表格
        lark_sheet_name = process_filename_for_sheet(filename)
        lark_sheet_id = None
        
        try:
            yield f'data: {json.dumps({"type": "info", "message": f"☁️ 步骤1/3: 创建飞书在线表格..."})}\n\n'
            success, sheet_result = create_sheet_with_header(lark_sheet_name, lark_headers)
            
            if success:
                lark_sheet_id = sheet_result
                yield f'data: {json.dumps({"type": "info", "message": f"✅ Sheet创建成功 (ID: {lark_sheet_id})"})}\n\n'
                
                # 步骤2: 先写入所有原始数据到飞书
                yield f'data: {json.dumps({"type": "info", "message": f"📝 步骤2/3: 写入所有原始数据到飞书..."})}\n\n'
                yield f'data: {json.dumps({"type": "info", "message": f"📊 当前DataFrame: {len(current_df)}行 x {len(current_df.columns)}列"})}\n\n'
                
                # 打印前3行数据
                sample_data = current_df.head(3).to_string()
                yield f'data: {json.dumps({"type": "info", "message": f"📋 前3行数据:\\n{sample_data}"})}\n\n'
                
                # 分批写入数据（避免参数过长）
                yield f'data: {json.dumps({"type": "info", "message": f"🔄 开始分批写入..."})}\n\n'
                
                import json
                from openpyxl.utils import get_column_letter
                
                # 准备数据
                data_rows = []
                for idx, row in current_df.iterrows():
                    row_data = []
                    for value in row:
                        if pd.isna(value):
                            row_data.append('')
                        else:
                            row_data.append(str(value))
                    data_rows.append(row_data)
                
                total_rows = len(data_rows)
                batch_size = 50  # 每批写入50行
                batches = (total_rows + batch_size - 1) // batch_size
                
                yield f'data: {json.dumps({"type": "info", "message": f"📦 共 {total_rows} 行数据，将分成 {batches} 批写入"})}\n\n'
                
                from lark_sheets import run_lark_cli_command, SPREADSHEET_URL
                
                for batch_idx in range(batches):
                    start_row = batch_idx * batch_size
                    end_row = min(start_row + batch_size, total_rows)
                    batch_data = data_rows[start_row:end_row]
                    
                    if not batch_data:
                        continue
                    
                    values_json = json.dumps(batch_data, ensure_ascii=False)
                    col_count = len(batch_data[0])
                    end_col = get_column_letter(col_count)
                    
                    # 计算写入范围（第2行开始）
                    range_start_row = start_row + 2
                    range_end_row = end_row + 1
                    range_str = f'{lark_sheet_id}!A{range_start_row}:{end_col}{range_end_row}'
                    
                    yield f'data: {json.dumps({"type": "info", "message": f"📍 第 {batch_idx+1}/{batches} 批: 写入范围 {range_str} ({len(batch_data)}行)"})}\n\n'
                    
                    result = run_lark_cli_command([
                        'sheets', '+write',
                        '--url', SPREADSHEET_URL,
                        '--sheet-id', lark_sheet_id,
                        '--range', range_str,
                        '--values', values_json
                    ])
                    
                    if result and result.get('ok'):
                        yield f'data: {json.dumps({"type": "info", "message": f"✅ 第 {batch_idx+1}/{batches} 批写入成功"})}\n\n'
                    else:
                        yield f'data: {json.dumps({"type": "error", "message": f"❌ 第 {batch_idx+1}/{batches} 批写入失败: {result}"})}\n\n'
                
                yield f'data: {json.dumps({"type": "info", "message": f"✅ 所有原始数据已写入飞书！"})}\n\n'
                
            else:
                yield f'data: {json.dumps({"type": "warning", "message": f"⚠️ 飞书表格创建失败: {sheet_result}"})}\n\n'
        except Exception as e:
            yield f'data: {json.dumps({"type": "error", "message": f"❌ 飞书操作异常: {str(e)}"})}\n\n'
            import traceback
            yield f'data: {json.dumps({"type": "error", "message": f"❌ 详细错误: {traceback.format_exc()}"})}\n\n'
        
        # 查找原始表格中"评分结果"和"评分理由"列的位置
        from openpyxl.utils import get_column_letter
        result_col_index = None
        reason_col_index = None
        for idx, col in enumerate(df.columns):
            if '评分结果' in str(col):
                result_col_index = idx + 1  # 1-based
            if '评分理由' in str(col):
                reason_col_index = idx + 1  # 1-based
        
        result_col_letter = get_column_letter(result_col_index) if result_col_index else None
        reason_col_letter = get_column_letter(reason_col_index) if reason_col_index else None
        
        yield f'data: {json.dumps({"type": "info", "message": f"🔍 步骤3/3: 开始验证并更新评分列..."})}\n\n'
        yield f'data: {json.dumps({"type": "info", "message": f"   评分结果列: {result_col_letter}列, 评分理由列: {reason_col_letter}列"})}\n\n'
        
        # 处理所有记录，news的进行验证，非news的标记为NA
        all_records = []
        news_count = 0
        non_news_count = 0
        
        for idx, row in df.iterrows():
            final_intent = str(row.get('最终意图', '')).strip()
            query = str(row.get('Query', '')).strip()
            llm_reply = row.get('实际LLM', '')
            
            if final_intent == 'news':
                if query and query != 'nan':
                    all_records.append({
                        'idx': idx,
                        'query': query,
                        'reply': str(llm_reply) if pd.notna(llm_reply) else '',
                        'news_slot_type': str(row.get('news-slot-response', '')) if pd.notna(row.get('news-slot-response')) else '',
                        'is_news': True
                    })
                    news_count += 1
                else:
                    all_records.append({
                        'idx': idx,
                        'query': query,
                        'reply': str(llm_reply) if pd.notna(llm_reply) else '',
                        'news_slot_type': str(row.get('news-slot-response', '')) if pd.notna(row.get('news-slot-response')) else '',
                        'is_news': True,
                        'empty_query': True
                    })
                    news_count += 1
            else:
                all_records.append({
                    'idx': idx,
                    'query': query,
                    'reply': str(llm_reply) if pd.notna(llm_reply) else '',
                    'news_slot_type': str(row.get('news-slot-response', '')) if pd.notna(row.get('news-slot-response')) else '',
                    'final_intent': final_intent,
                    'is_news': False
                })
                non_news_count += 1
        
        yield f'data: {json.dumps({"type": "info", "message": f"✅ 处理完成，共 {len(all_records)} 条记录"})}\n\n'
        yield f'data: {json.dumps({"type": "info", "message": f"   - news记录: {news_count} 条（需要验证）"})}\n\n'
        yield f'data: {json.dumps({"type": "info", "message": f"   - 非news记录: {non_news_count} 条（标记为NA）"})}\n\n'
        
        if news_count == 0:
            yield f'data: {json.dumps({"type": "error", "message": "⚠️ 没有找到最终意图为news的记录"})}\n\n'
            return
        
        yield f'data: {json.dumps({"type": "info", "message": "🔗 正在处理多轮对话（前一条回复）..."})}\n\n'
        
        # 添加前一条回复
        news_records_for_refresh = [r for r in all_records if r.get('is_news') and not r.get('empty_query')]
        for i, record in enumerate(news_records_for_refresh):
            if i > 0:
                record['prev_reply'] = news_records_for_refresh[i-1]['reply']
        
        yield f'data: {json.dumps({"type": "info", "message": "✅ 多轮对话处理完成"})}\n\n'
        
        yield f'data: {json.dumps({"type": "info", "message": f"\n{'='*80}"})}\n\n'
        yield f'data: {json.dumps({"type": "info", "message": f"🔄 开始验证（共 {news_count} 条news记录）"})}\n\n'
        yield f'data: {json.dumps({"type": "info", "message": f"{'='*80}\n"})}\n\n'
        
        results = []
        total = news_count
        current_news_idx = 0
        pass_count = 0
        fail_count = 0
        
        # 评分结果和理由的映射
        score_reason_map = {
            1: '1分：完全错误',
            2: '2分：部分正确部分错误',
            3: '3分：正确但不全面',
            4: '4分：完全正确'
        }
        
        # 按照从头到尾的顺序处理所有记录
        for i, record in enumerate(all_records):
            # 检查是否停止
            if should_stop:
                yield f'data: {json.dumps({"type": "info", "message": "⏹️ 收到停止指令，停止验证..."})}\n\n'
                break
            
            row_num = record['idx'] + 2
            
            if not record.get('is_news'):
                # 处理非news记录
                result_val = 'NA'
                reason_val = f'主意图错误（实际意图：{record.get("final_intent", "未知")}）'
                
                # 更新DataFrame
                if '评分结果' in current_df.columns:
                    current_df.at[record['idx'], '评分结果'] = result_val
                if '评分理由' in current_df.columns:
                    current_df.at[record['idx'], '评分理由'] = reason_val
                
                # 更新飞书表格
                if lark_sheet_id and result_col_index and reason_col_index:
                    update_cell_in_sheet(lark_sheet_id, row_num, result_col_letter, result_val)
                    update_cell_in_sheet(lark_sheet_id, row_num, reason_col_letter, reason_val)
                    yield f'data: {json.dumps({"type": "info", "message": f"☁️ 非news记录已更新 (行{record['idx']+1})"})}\n\n'
                
                results.append({
                    'idx': record['idx'],
                    '评分结果': result_val,
                    '评分理由': reason_val,
                    'is_news': False
                })
            else:
                # 处理news记录
                if record.get('empty_query'):
                    result_val = 'NA'
                    reason_val = 'Query为空'
                    
                    # 更新DataFrame
                    if '评分结果' in current_df.columns:
                        current_df.at[record['idx'], '评分结果'] = result_val
                    if '评分理由' in current_df.columns:
                        current_df.at[record['idx'], '评分理由'] = reason_val
                    
                    # 更新飞书表格
                    if lark_sheet_id and result_col_index and reason_col_index:
                        update_cell_in_sheet(lark_sheet_id, row_num, result_col_letter, result_val)
                        update_cell_in_sheet(lark_sheet_id, row_num, reason_col_letter, reason_val)
                        yield f'data: {json.dumps({"type": "info", "message": f"☁️ 空Query记录已更新 (行{record['idx']+1})"})}\n\n'
                    
                    results.append({
                        'idx': record['idx'],
                        '评分结果': result_val,
                        '评分理由': reason_val,
                        'is_news': True
                    })
                    continue
                
                # 正常的news记录，需要调用API验证
                current_news_idx += 1
                case_num = current_news_idx
                
                yield f'data: {json.dumps({"type": "info", "message": f"\n📝 {'='*60}"})}\n\n'
                yield f'data: {json.dumps({"type": "info", "message": f"处理第 {case_num}/{total} 条记录（总第{record['idx']+1}行）"})}\n\n'
                yield f'data: {json.dumps({"type": "info", "message": f"{'='*60}"})}\n\n'
                yield f'data: {json.dumps({"type": "info", "message": f"Query: {record['query'][:80]}{'...' if len(record['query']) > 80 else ''}"})}\n\n'
                yield f'data: {json.dumps({"type": "info", "message": f"LLM回复: {record['reply'][:100]}{'...' if len(record['reply']) > 100 else ''}"})}\n\n'
                yield f'data: {json.dumps({"type": "info", "message": f"news-slot-type: {record['news_slot_type']}"})}\n\n'
                
                if record.get('prev_reply'):
                    yield f'data: {json.dumps({"type": "info", "message": f"前一条回复: {record['prev_reply'][:80]}{'...' if len(record['prev_reply']) > 80 else ''}"})}\n\n'
                
                try:
                    validation_source = 'local'
                    
                    if use_api and api_type == 'doubao' and doubao_validator:
                        validation_source = 'doubao'
                        yield f'data: {json.dumps({"type": "info", "message": f"🤖 正在调用豆包API验证..."})}\n\n'
                        
                        validation_result = doubao_validator.validate_with_doubao(
                            record['query'],
                            record['reply'],
                            record.get('prev_reply'),
                            record['news_slot_type']
                        )
                        parsed = doubao_validator._parse_validation_result(validation_result)
                        score = parsed.get('score', 1)
                        reason = parsed.get('reason', '')
                        conclusion = 'Pass' if score >= 3 else 'Fail'
                        
                        yield f'data: {json.dumps({"type": "info", "message": f"✅ 豆包API调用成功"})}\n\n'
                        yield f'data: {json.dumps({"type": "info", "message": f"评分: {score}分 ({conclusion})"})}\n\n'
                        yield f'data: {json.dumps({"type": "info", "message": f"评分理由: {reason[:200] if reason else '无'}"})}\n\n'
                    elif use_api and api_type == 'coze' and coze_validator and coze_validator.is_api_configured():
                        validation_source = 'coze'
                        yield f'data: {json.dumps({"type": "info", "message": f"🤖 正在调用Coze API验证..."})}\n\n'
                        
                        validation_result = coze_validator.validate_with_coze(
                            record['query'],
                            record['reply'],
                            record.get('prev_reply'),
                            record['news_slot_type']
                        )
                        parsed = coze_validator._parse_validation_result(validation_result)
                        score = parsed.get('score', 1)
                        reason = parsed.get('reason', '')
                        conclusion = 'Pass' if score >= 3 else 'Fail'
                        
                        yield f'data: {json.dumps({"type": "info", "message": f"✅ Coze API调用成功"})}\n\n'
                        yield f'data: {json.dumps({"type": "info", "message": f"评分: {score}分 ({conclusion})"})}\n\n'
                        yield f'data: {json.dumps({"type": "info", "message": f"评分理由: {reason[:200] if reason else '无'}"})}\n\n'
                    else:
                        score = 3
                        reason = ''
                        conclusion = 'Pass'
                        validation_result = ''
                        yield f'data: {json.dumps({"type": "info", "message": f"⚠️ 使用本地验证（默认3分）"})}\n\n'
                    
                    # 评分结果使用完整格式："3分：正确但不全面"
                    result_val = score_reason_map.get(score, f'{score}分：未知')
                    # 如果score<=2，评分理由列显示具体原因，否则留空
                    reason_val = reason if score <= 2 else ''
                    
                    # 更新DataFrame（只更新原始表格中已有的列）
                    if '评分结果' in current_df.columns:
                        current_df.at[record['idx'], '评分结果'] = result_val
                    if '评分理由' in current_df.columns:
                        current_df.at[record['idx'], '评分理由'] = reason_val
                    if validation_source != 'local' and validation_result:
                        if validation_source == 'doubao' and '豆包原始回复' in current_df.columns:
                            current_df.at[record['idx'], '豆包原始回复'] = validation_result
                        elif validation_source == 'coze' and 'Coze原始回复' in current_df.columns:
                            current_df.at[record['idx'], 'Coze原始回复'] = validation_result
                    
                    # 更新飞书表格
                    if lark_sheet_id and result_col_index and reason_col_index:
                        update_cell_in_sheet(lark_sheet_id, row_num, result_col_letter, result_val)
                        update_cell_in_sheet(lark_sheet_id, row_num, reason_col_letter, reason_val)
                        yield f'data: {json.dumps({"type": "info", "message": f"☁️ 验证结果已更新飞书 (行{record['idx']+1})"})}\n\n'
                    
                    results.append({
                        'idx': record['idx'],
                        '评分结果': result_val,
                        '评分理由': reason_val,
                        '原始回复': validation_result if use_api else '',
                        'is_news': True
                    })
                    
                    if score >= 3:
                        pass_count += 1
                    else:
                        fail_count += 1
                    
                    progress = int(current_news_idx / total * 100)
                    score_text = score_map.get(score, f'{score}分')
                    yield f'data: {json.dumps({"type": "progress", "current": current_news_idx, "total": total, "progress": progress, "query": record["query"][:30] + "...", "score": score_text, "pass_count": pass_count, "fail_count": fail_count})}\n\n'
                    yield f'data: {json.dumps({"type": "info", "message": f"✅ 第 {case_num}/{total} 条处理完成\n"})}\n\n'
                    
                except Exception as e:
                    yield f'data: {json.dumps({"type": "error", "message": f"❌ 第 {case_num} 条验证失败: {str(e)}"})}\n\n'
                    
                    # 更新DataFrame（只更新原始表格中已有的列）
                    if '评分结果' in current_df.columns:
                        current_df.at[record['idx'], '评分结果'] = score_reason_map.get(1, '1分：完全错误')
                    if '评分理由' in current_df.columns:
                        current_df.at[record['idx'], '评分理由'] = str(e)
                    
                    # 更新飞书表格
                    if lark_sheet_id and result_col_index and reason_col_index:
                        update_cell_in_sheet(lark_sheet_id, row_num, result_col_letter, score_reason_map.get(1, '1分：完全错误'))
                        update_cell_in_sheet(lark_sheet_id, row_num, reason_col_letter, str(e))
                    
                    results.append({
                        'idx': record['idx'],
                        '评分结果': score_reason_map.get(1, '1分：完全错误'),
                        '评分理由': str(e),
                        '豆包原始回复': '',
                        'is_news': True
                    })
            
            time.sleep(0.1)
        
        yield f'data: {json.dumps({"type": "info", "message": f"\n{'='*80}"})}\n\n'
        yield f'data: {json.dumps({"type": "info", "message": "💾 正在保存本地Excel文件..."})}\n\n'
        
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        stopped_suffix = '_已停止' if should_stop else ''
        suffix = '_豆包验证' if use_doubao else ''
        output_filename = f'验证结果{suffix}{stopped_suffix}_{timestamp}.xlsx'
        output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
        
        yield f'data: {json.dumps({"type": "info", "message": f"💾 保存文件到: {output_filename}"})}\n\n'
        current_df.to_excel(output_path, index=False)
        current_results = results
        current_output_path = output_filename
        
        # 统计结果（排除NA）
        pass_count = sum(1 for r in results if r['评分结果'] == 'Pass')
        fail_count = sum(1 for r in results if r['评分结果'] == 'Fail')
        na_count = sum(1 for r in results if r['评分结果'] == 'NA')
        total_valid = pass_count + fail_count
        pass_rate = round(pass_count / total_valid * 100, 2) if total_valid > 0 else 0
        
        yield f'data: {json.dumps({"type": "info", "message": f"{'='*80}"})}\n\n'
        yield f'data: {json.dumps({"type": "info", "message": "🎉 验证完成！统计结果："})}\n\n'
        yield f'data: {json.dumps({"type": "info", "message": f"📊 总记录数: {len(results)}"})}\n\n'
        yield f'data: {json.dumps({"type": "info", "message": f"📊 news记录统计（实际验证）:"})}\n\n'
        yield f'data: {json.dumps({"type": "info", "message": f"   ✅ 通过: {pass_count} ({pass_rate}%)"})}\n\n'
        yield f'data: {json.dumps({"type": "info", "message": f"   ❌ 失败: {fail_count} ({round(fail_count/total_valid*100, 2) if total_valid > 0 else 0}%)"})}\n\n'
        yield f'data: {json.dumps({"type": "info", "message": f"   📋 主意图错误（NA）: {na_count} 条"})}\n\n'
        yield f'data: {json.dumps({"type": "info", "message": f"📁 输出文件: {output_filename}"})}\n\n'
        if lark_sheet_id:
            yield f'data: {json.dumps({"type": "info", "message": f"☁️ 飞书表格: {lark_sheet_name}"})}\n\n'
        if should_stop:
            yield f'data: {json.dumps({"type": "info", "message": f"⚠️ 验证已停止"})}\n\n'
        yield f'data: {json.dumps({"type": "info", "message": f"{'='*80}\n"})}\n\n'
        
        yield f'data: {json.dumps({"type": "complete", "success": True, "stats": {"total": len(results), "pass": pass_count, "fail": fail_count, "na": na_count, "pass_rate": pass_rate}, "output_path": output_filename, "lark_sheet": lark_sheet_name if lark_sheet_id else None})}\n\n'
        
    except Exception as e:
        import traceback
        print(f"❌ [SSE] 发生错误: {str(e)}")
        print(f"错误详情: {traceback.format_exc()}")
        yield f'data: {json.dumps({"type": "error", "message": f"❌ 处理失败: {str(e)}"})}\n\n'


@app.route('/api/validate_stream', methods=['POST'])
def validate_file_stream():
    """支持实时进度输出的批量验证接口"""
    from flask import Response
    
    # 在请求上下文内获取所有需要的数据
    file = None
    original_filename = ''
    saved_file_path = ''
    use_api = False
    api_type = 'doubao'
    
    if 'file' in request.files:
        file = request.files['file']
        original_filename = file.filename
        
        # 在请求上下文内保存文件
        filename = hashlib.md5(f"{file.filename}_{time.time()}".encode()).hexdigest()[:16] + '.xlsx'
        saved_file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(saved_file_path)
    
    if request.form.get('use_api', 'false').lower() == 'true':
        use_api = True
    api_type = request.form.get('api_type', 'doubao')
    
    return Response(generate_validation_stream(original_filename, saved_file_path, use_api, api_type), 
                    mimetype='text/event-stream',
                    headers={
                        'Cache-Control': 'no-cache',
                        'Connection': 'keep-alive',
                        'X-Accel-Buffering': 'no',
                        'Transfer-Encoding': 'chunked'
                    })


@app.route('/api/validate_batch_simple', methods=['POST'])
def validate_batch_simple():
    """简化版批量验证接口（非流式）"""
    global current_df, current_output_path, should_stop
    
    # 重置停止标志
    should_stop = False
    
    print("="*80)
    print("🚀 开始批量验证流程")
    print("="*80)
    
    try:
        print("📋 步骤1: 检查请求...")
        
        if 'file' not in request.files:
            print("❌ 错误: 未上传文件")
            return jsonify({'error': '未上传文件'}), 400
        
        file = request.files['file']
        if file.filename == '':
            print("❌ 错误: 文件名为空")
            return jsonify({'error': '文件名不能为空'}), 400
        
        if not file.filename.endswith('.xlsx'):
            print("❌ 错误: 文件格式不正确")
            return jsonify({'error': '仅支持Excel文件（.xlsx）'}), 400
        
        print(f"✅ 文件检查通过: {file.filename}")
        
        use_doubao = request.form.get('use_doubao', 'false').lower() == 'true'
        print(f"📝 使用豆包验证: {use_doubao}")
        
        if use_doubao and not (doubao_validator and doubao_validator.is_api_configured()):
            print("❌ 错误: 豆包API未配置")
            return jsonify({'error': '豆包API未配置'}), 400
        
        # 保存文件
        print("\n📁 步骤2: 保存上传文件...")
        filename = hashlib.md5(f"{file.filename}_{time.time()}".encode()).hexdigest()[:16] + '.xlsx'
        file_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
        file.save(file_path)
        print(f"✅ 文件已保存: {file_path}")
        
        # 读取文件
        print("\n📊 步骤3: 读取Excel文件...")
        df = pd.read_excel(file_path)
        current_df = df.copy()
        print(f"✅ 文件读取完成，总行数: {len(df)}")
        
        # 处理所有记录，news的进行验证，非news的标记为NA
        print("\n🔍 步骤4: 处理所有记录...")
        all_records = []
        news_count = 0
        non_news_count = 0
        
        for idx, row in df.iterrows():
            final_intent = str(row.get('最终意图', '')).strip()
            query = str(row.get('Query', '')).strip()
            llm_reply = row.get('实际LLM', '')
            
            if final_intent == 'news':
                if query and query != 'nan':
                    all_records.append({
                        'idx': idx,
                        'query': query,
                        'reply': str(llm_reply) if pd.notna(llm_reply) else '',
                        'news_slot_type': str(row.get('news-slot-response', '')) if pd.notna(row.get('news-slot-response')) else '',
                        'is_news': True
                    })
                    news_count += 1
                else:
                    all_records.append({
                        'idx': idx,
                        'query': query,
                        'reply': str(llm_reply) if pd.notna(llm_reply) else '',
                        'news_slot_type': str(row.get('news-slot-response', '')) if pd.notna(row.get('news-slot-response')) else '',
                        'is_news': True,
                        'empty_query': True
                    })
                    news_count += 1
            else:
                all_records.append({
                    'idx': idx,
                    'query': query,
                    'reply': str(llm_reply) if pd.notna(llm_reply) else '',
                    'news_slot_type': str(row.get('news-slot-response', '')) if pd.notna(row.get('news-slot-response')) else '',
                    'final_intent': final_intent,
                    'is_news': False
                })
                non_news_count += 1
        
        print(f"✅ 处理完成，共 {len(all_records)} 条记录")
        print(f"   - news记录: {news_count} 条（需要验证）")
        print(f"   - 非news记录: {non_news_count} 条（标记为NA）")
        
        if news_count == 0:
            print("⚠️ 警告: 没有找到最终意图为news的记录")
        
        # 添加前一条回复
        print("\n🔗 步骤5: 处理多轮对话（前一条回复）...")
        refresh_count = 0
        news_records_for_refresh = [r for r in all_records if r.get('is_news') and not r.get('empty_query')]
        for i, record in enumerate(news_records_for_refresh):
            if i > 0:
                record['prev_reply'] = news_records_for_refresh[i-1]['reply']
                if any(keyword in record['query'] for keyword in ['换一批', '再换一批', '换一换']):
                    refresh_count += 1
        print(f"✅ 处理完成，'换一批'场景: {refresh_count} 条")
        
        # 开始验证
        print("\n" + "="*80)
        print("🔄 开始验证（共 {} 条news记录）".format(news_count))
        print("="*80)
        
        results = []
        total = news_count
        current_news_idx = 0
        
        # 先处理非news记录，标记为NA
        for record in all_records:
            if not record.get('is_news'):
                results.append({
                    'idx': record['idx'],
                    '评分': 'NA',
                    '评分结果': 'NA',
                    '评分理由': f'主意图错误（实际意图：{record.get("final_intent", "未知")}）',
                    'is_news': False
                })
        
        # 处理news记录，进行验证
        for i, record in enumerate(all_records):
            if not record.get('is_news'):
                continue
                
            if record.get('empty_query'):
                results.append({
                    'idx': record['idx'],
                    '评分': 'NA',
                    '评分结果': 'NA',
                    '评分理由': 'Query为空',
                    'is_news': True
                })
                continue
            
            # 检查是否收到停止信号
            if should_stop:
                print(f"\n⏹️ 收到停止信号，停止验证")
                print(f"已验证 {current_news_idx}/{total} 条news记录")
                # 对剩余的news记录标记为NA
                for remaining_record in all_records[i+1:]:
                    if remaining_record.get('is_news') and not remaining_record.get('empty_query'):
                        results.append({
                            'idx': remaining_record['idx'],
                            '评分': 'NA',
                            '评分结果': 'NA',
                            '评分理由': '验证已停止',
                            'is_news': True
                        })
                break
            
            current_news_idx += 1
            case_num = current_news_idx
            print(f"\n{'='*80}")
            print(f"📝 处理第 {case_num}/{total} 条记录（总第{record['idx']+1}行）")
            print(f"{'='*80}")
            print(f"Query: {record['query'][:80]}{'...' if len(record['query']) > 80 else ''}")
            print(f"LLM回复: {record['reply'][:100]}{'...' if len(record['reply']) > 100 else ''}")
            print(f"news-slot-type: {record['news_slot_type']}")
            
            if record.get('prev_reply'):
                print(f"前一条回复: {record['prev_reply'][:80]}{'...' if len(record['prev_reply']) > 80 else ''}")
            
            try:
                validation_source = 'local'
                
                if use_doubao and doubao_validator:
                    validation_source = 'doubao'
                    print(f"\n🤖 正在调用豆包API验证...")
                    
                    validation_result = doubao_validator.validate_with_doubao(
                        record['query'],
                        record['reply'],
                        record.get('prev_reply'),
                        record['news_slot_type']
                    )
                    parsed = doubao_validator._parse_validation_result(validation_result)
                    score = parsed.get('score', 1)
                    reason = parsed.get('reason', '')
                    conclusion = 'Pass' if score >= 3 else 'Fail'
                    
                    print(f"✅ 豆包API调用成功")
                    print(f"评分: {score}分 ({conclusion})")
                    print(f"评分理由: {reason[:200] if reason else '无'}")
                elif coze_validator and coze_validator.is_api_configured():
                    validation_source = 'coze'
                    print(f"\n🤖 正在调用Coze API验证...")
                    
                    validation_result = coze_validator.validate_with_coze(
                        record['query'],
                        record['reply'],
                        record.get('prev_reply'),
                        record['news_slot_type']
                    )
                    parsed = coze_validator._parse_validation_result(validation_result)
                    score = parsed.get('score', 1)
                    reason = parsed.get('reason', '')
                    conclusion = 'Pass' if score >= 3 else 'Fail'
                    
                    print(f"✅ Coze API调用成功")
                    print(f"评分: {score}分 ({conclusion})")
                    print(f"评分理由: {reason[:200] if reason else '无'}")
                else:
                    score = 3
                    reason = ''
                    conclusion = 'Pass'
                    print(f"⚠️ 使用本地验证（默认3分）")
                
                results.append({
                    'idx': record['idx'],
                    '评分': score,
                    '评分结果': conclusion,
                    '评分理由': reason if score <= 2 else '',
                })
                
                print(f"✅ 第 {case_num}/{total} 条处理完成")
                
            except Exception as e:
                print(f"❌ 第 {case_num} 条验证失败: {str(e)}")
                results.append({
                    'idx': record['idx'],
                    '评分': 1,
                    '评分结果': 'Fail',
                    '评分理由': str(e),
                })
        
        # 保存结果（无论是否全部处理完成都要保存）
        print("\n" + "="*80)
        print("💾 步骤6: 保存验证结果...")
        print("="*80)
        
        # 如果没有处理任何记录，不保存文件
        if len(results) == 0:
            print("⚠️ 没有处理任何记录，不保存文件")
            should_stop = False
            return jsonify({
                'success': False,
                'error': '没有处理任何记录'
            }), 400
        
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        # 如果是停止的，文件名加标识
        stopped_suffix = '_已停止' if should_stop else ''
        suffix = '_豆包验证' if use_doubao else ''
        output_filename = f'验证结果{suffix}{stopped_suffix}_{timestamp}.xlsx'
        output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
        
        print(f"📝 更新DataFrame，添加评分列...")
        for result in results:
            idx = result['idx']
            # 确保评分列的值都是字符串类型
            current_df.at[idx, '评分'] = str(result['评分']) if result['评分'] else ''
            current_df.at[idx, '评分结果'] = str(result['评分结果']) if result['评分结果'] else ''
            current_df.at[idx, '评分理由'] = str(result['评分理由']) if result['评分理由'] else ''
        
        print(f"💾 保存文件到: {output_path}")
        current_df.to_excel(output_path, index=False)
        current_output_path = output_filename
        print(f"✅ 文件保存完成")
        
        # 重置停止标志
        should_stop = False
        
        # 统计结果（排除NA）
        pass_count = sum(1 for r in results if r['评分结果'] == 'Pass')
        fail_count = sum(1 for r in results if r['评分结果'] == 'Fail')
        na_count = sum(1 for r in results if r['评分结果'] == 'NA')
        total_valid = pass_count + fail_count
        pass_rate = round(pass_count / total_valid * 100, 2) if total_valid > 0 else 0
        
        print("\n" + "="*80)
        print("🎉 验证完成！统计结果：")
        print("="*80)
        print(f"总记录数: {len(results)}")
        print(f"📊 news记录统计（实际验证）:")
        print(f"   ✅ 通过: {pass_count} ({pass_rate}%)")
        print(f"   ❌ 失败: {fail_count} ({round(fail_count/total_valid*100, 2) if total_valid > 0 else 0}%)")
        print(f"   📋 主意图错误（NA）: {na_count} 条")
        print(f"📁 输出文件: {output_filename}")
        if should_stop:
            print(f"⚠️ 验证已停止")
        print("="*80)
        
        return jsonify({
            'success': True,
            'stats': {
                'total': len(results), 
                'pass': pass_count, 
                'fail': fail_count,
                'na': na_count,
                'pass_rate': pass_rate
            },
            'output_path': output_filename,
            'stopped': should_stop
        })
        
    except Exception as e:
        import traceback
        print(f"\n❌ 发生错误: {str(e)}")
        print(f"错误详情: {traceback.format_exc()}")
        return jsonify({'error': str(e)}), 500


@app.route('/api/stop_validation', methods=['POST'])
def stop_validation():
    """停止验证接口"""
    global should_stop, current_results, current_df, current_output_path
    
    should_stop = True
    
    # 如果有已验证的结果，立即保存
    if current_df is not None and len(current_results) > 0:
        timestamp = datetime.now().strftime('%Y%m%d%H%M%S')
        output_filename = f'验证结果_已停止_{timestamp}.xlsx'
        output_path = os.path.join(app.config['OUTPUT_FOLDER'], output_filename)
        
        for result in current_results:
            idx = result['idx']
            current_df.at[idx, '评分'] = result['评分']
            current_df.at[idx, '评分结果'] = result['评分结果']
            current_df.at[idx, '评分理由'] = result['评分理由']
            if '豆包原始回复' in result:
                current_df.at[idx, '豆包原始回复'] = result['豆包原始回复']
        
        current_df.to_excel(output_path, index=False)
        
        return jsonify({
            'success': True,
            'output_path': output_filename
        })
    else:
        return jsonify({
            'success': True,
            'output_path': None
        })

@app.route('/api/validate_single', methods=['POST'])
def validate_single():
    data = request.json
    query = data.get('query', '').strip()
    reply = data.get('reply', '')
    use_api = data.get('use_api', False)
    api_type = data.get('api_type', 'doubao')
    
    if not query:
        return jsonify({'error': 'Query不能为空'}), 400
    
    if use_api:
        if api_type == 'doubao' and doubao_validator and doubao_validator.is_api_configured():
            try:
                result = doubao_validator.validate_with_doubao(query, reply)
                parsed = doubao_validator._parse_validation_result(result)
                
                score = parsed.get('score', 1)
                reason = parsed.get('reason', '')
                conclusion = 'Pass' if score >= 3 else 'Fail'
                
                return jsonify({
                    'query': query,
                    'reply': str(reply) if pd.notna(reply) else '',
                    'score': score,
                    'result': conclusion,
                    'reason': reason,
                    'original_result': result,
                    'method': 'doubao'
                })
            except Exception as e:
                return jsonify({'error': f'调用豆包API失败: {str(e)}'}), 500
        elif api_type == 'coze' and coze_validator and coze_validator.is_api_configured():
            try:
                result = coze_validator.validate_with_coze(query, reply)
                parsed = coze_validator._parse_validation_result(result)
                
                score = parsed.get('score', 1)
                reason = parsed.get('reason', '')
                conclusion = 'Pass' if score >= 3 else 'Fail'
                
                return jsonify({
                    'query': query,
                    'reply': str(reply) if pd.notna(reply) else '',
                    'score': score,
                    'result': conclusion,
                    'reason': reason,
                    'original_result': result,
                    'method': 'coze'
                })
            except Exception as e:
                return jsonify({'error': f'调用Coze API失败: {str(e)}'}), 500
        else:
            return jsonify({'error': f'{api_type.upper()} API未配置，请先配置API'}), 400
    else:
        validator = NewsValidator()
        score, reason, errors = validator.score_reply(query, reply)
        news_titles = validator.extract_news_titles(str(reply))
        
        return jsonify({
            'query': query,
            'reply': str(reply) if pd.notna(reply) else '',
            'score': score,
            'reason': reason,
            'news_titles': news_titles,
            'method': 'local'
        })

@app.route('/api/get_history', methods=['GET'])
def get_history():
    files = []
    for f in os.listdir(app.config['OUTPUT_FOLDER']):
        if f.endswith('.xlsx'):
            files.append({
                'name': f,
                'path': f,
                'time': os.path.getmtime(os.path.join(app.config['OUTPUT_FOLDER'], f))
            })
    
    files.sort(key=lambda x: x['time'], reverse=True)
    return jsonify({'files': files[:20]})

@app.route('/api/config_doubao', methods=['POST'])
def config_doubao():
    data = request.json
    api_key = data.get('api_key', '').strip()
    model = data.get('model', 'ep-20260515112510-dh4gk').strip()
    
    config = {
        'doubao_api_key': api_key,
        'doubao_model': model,
        'doubao_base_url': 'https://ark.cn-beijing.volces.com/api/v3/chat/completions'
    }
    
    with open('/Users/bytedance/Desktop/trae/llm_validator/config.json', 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    
    global doubao_validator
    try:
        from doubao_validator import DoubaoValidator
        doubao_validator = DoubaoValidator()
        return jsonify({'success': True, 'configured': doubao_validator.is_api_configured()})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

@app.route('/api/config_coze', methods=['POST'])
def config_coze():
    data = request.json
    api_url = data.get('api_url', 'https://api.coze.cn/v3/chat').strip()
    authorization = data.get('authorization', '').strip()
    bot_id = data.get('bot_id', '').strip()
    
    config = {}
    
    # 先读取现有配置
    try:
        with open('/Users/bytedance/Desktop/trae/llm_validator/config.json', 'r', encoding='utf-8') as f:
            config = json.load(f)
    except Exception:
        pass
    
    # 更新Coze配置
    if api_url:
        config['coze_api_url'] = api_url
    if authorization:
        config['coze_authorization'] = authorization
    if bot_id:
        config['coze_bot_id'] = bot_id
    
    with open('/Users/bytedance/Desktop/trae/llm_validator/config.json', 'w', encoding='utf-8') as f:
        json.dump(config, f, indent=2, ensure_ascii=False)
    
    global coze_validator
    try:
        from coze_validator import CozeValidator
        coze_validator = CozeValidator()
        return jsonify({'success': True, 'configured': coze_validator.is_api_configured()})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)})

if __name__ == '__main__':
    init_doubao_validator()
    init_coze_validator()
    
    # 支持Railway等云平台的环境变量
    port = int(os.environ.get('PORT', 5001))
    debug = os.environ.get('FLASK_DEBUG', 'False').lower() == 'true'
    
    app.run(host='0.0.0.0', port=port, debug=debug)