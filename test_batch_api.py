#!/usr/bin/env python3
"""
测试批量验证API
"""

import requests

def test_batch_api():
    # 使用现有的上传文件测试
    import pandas as pd
    import os
    
    # 创建测试Excel文件
    data = {
        'Query': ['今天有什么新闻？', '换一批', '我想听第二条', '今天科技新闻'],
        '实际LLM': [
            '第1条新闻：标题1\n第2条新闻：科技突破\n第3条新闻：体育新闻',
            '第1条新闻：新新闻1\n第2条新闻：新新闻2',
            '第二条新闻是关于科技方面的重要进展，今天科技公司发布了新产品',
            '不好意思，没有为您找到相关新闻'
        ],
        '最终意图': ['news', 'news', 'news', 'news'],
        'news-slot-response': ['feed', 'feed', '', ''],
        '分类': ['新闻', '新闻', '新闻', '新闻'],
        '车型': ['', '', '', '']
    }
    
    df = pd.DataFrame(data)
    test_file = '/Users/bytedance/Desktop/trae/llm_validator/test_input.xlsx'
    df.to_excel(test_file, index=False)
    print(f"创建测试文件: {test_file}")
    
    # 测试批量验证API
    url = 'http://localhost:5001/api/validate_batch_simple'
    
    with open(test_file, 'rb') as f:
        files = {'file': ('test.xlsx', f, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')}
        data = {'use_doubao': 'true'}
        
        print("开始调用批量验证API...")
        response = requests.post(url, files=files, data=data)
        
        print(f"响应状态: {response.status_code}")
        print(f"响应内容: {response.text}")
        
        if response.status_code == 200:
            result = response.json()
            print("\n验证结果:")
            print(f"总记录数: {result['stats']['total']}")
            print(f"通过: {result['stats']['pass']}")
            print(f"失败: {result['stats']['fail']}")
            print(f"通过率: {result['stats']['pass_rate']}%")
            print(f"输出文件: {result['output_path']}")
    
    # 清理测试文件
    os.remove(test_file)

if __name__ == "__main__":
    test_batch_api()