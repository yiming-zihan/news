#!/usr/bin/env python3
"""
测试Coze Open API的返回格式
"""

import requests
import json
import warnings
warnings.filterwarnings('ignore', message='Unverified HTTPS request')

url = "https://api.coze.cn/open_api/v2/chat"
authorization = "Bearer pat_Ngw3bHl3qpi4ndxUAiVvCwz0CWv2vlPcd5NtwcR9ULeWXEC5FISLgolvZ2lbBcF3"
bot_id = "7620644111070461961"

headers = {
    'Authorization': authorization,
    'Content-Type': 'application/json'
}

prompt = """请验证问题和回答是否匹配：
问题: 今天有什么科技新闻？
回答: 今天有三条科技新闻：1. 苹果发布新产品 2. 谷歌AI取得新进展 3. 特斯拉股价上涨

评分标准：
1分 = 完全错误，回答与问题完全不相关
2分 = 部分正确，有相关但有错误
3分 = 正确但不全面
4分 = 完全正确

请给出评分和理由，格式如下：
评分: [1-4]
理由: [理由内容]"""

params = {
    'bot_id': bot_id,
    'user': 'test_user',
    'query': prompt,
    'stream': False
}

print("调用Coze Open API...")
try:
    response = requests.post(
        url,
        json=params,
        headers=headers,
        timeout=60,
        verify=False
    )
    
    print(f"状态码: {response.status_code}")
    
    result = response.json()
    print(f"完整响应: {json.dumps(result, ensure_ascii=False, indent=2)}")
    
except Exception as e:
    print(f"错误: {str(e)}")
    import traceback
    traceback.print_exc()
