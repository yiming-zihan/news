#!/usr/bin/env python3
"""
测试流式验证API
"""

import requests
import pandas as pd
import os
import json

def test_stream_api():
    # 创建测试Excel文件
    data = {
        'Query': ['今天有什么新闻？', '换一批'],
        '实际LLM': [
            '第1条新闻：标题1\n第2条新闻：科技突破\n第3条新闻：体育新闻',
            '第1条新闻：新新闻1\n第2条新闻：新新闻2'
        ],
        '最终意图': ['news', 'news'],
        'news-slot-response': ['feed', 'feed'],
        '分类': ['新闻', '新闻'],
        '车型': ['', '']
    }
    
    df = pd.DataFrame(data)
    test_file = '/Users/bytedance/Desktop/trae/llm_validator/test_stream_input.xlsx'
    df.to_excel(test_file, index=False)
    print(f"创建测试文件: {test_file}")
    
    # 测试流式验证API
    url = 'http://localhost:5001/api/validate_stream'
    
    with open(test_file, 'rb') as f:
        files = {'file': ('test.xlsx', f, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')}
        data = {'use_doubao': 'true'}
        
        print("\n🚀 开始调用流式验证API...")
        print("-" * 80)
        response = requests.post(url, files=files, data=data, stream=True)
        
        print(f"响应状态: {response.status_code}\n")
        
        if response.status_code == 200:
            for line in response.iter_lines():
                if line:
                    line_str = line.decode('utf-8')
                    if line_str.startswith('data: '):
                        try:
                            json_data = json.loads(line_str[6:])
                            msg_type = json_data.get('type', 'unknown')
                            
                            if msg_type == 'info':
                                print(f"ℹ️ {json_data['message']}")
                            elif msg_type == 'progress':
                                print(f"📝 第{json_data['current']}条验证开始：{json_data['query']} | 验证结果：{json_data['score']}")
                                if 'pass_count' in json_data and 'fail_count' in json_data:
                                    print(f"   📊 实时统计: 通过={json_data['pass_count']}, 失败={json_data['fail_count']}, 进度={json_data['progress']}%")
                            elif msg_type == 'error':
                                print(f"❌ {json_data['message']}")
                            elif msg_type == 'complete':
                                print(f"\n✅ 验证完成！")
                                print(f"📊 统计: 总计={json_data['stats']['total']}, 通过={json_data['stats']['pass']}, 失败={json_data['stats']['fail']}, 通过率={json_data['stats']['pass_rate']}%")
                                print(f"📁 输出文件: {json_data['output_path']}")
                        except json.JSONDecodeError:
                            pass
    
    # 清理测试文件
    os.remove(test_file)

if __name__ == "__main__":
    test_stream_api()