#!/usr/bin/env python3
"""
测试Coze Open API
"""

import requests
import json

# 尝试不同的API端点和参数
endpoints = [
    "https://api.coze.cn/open_api/v2/chat",
    "https://api.coze.cn/api/text/chat",
    "https://api.coze.cn/v1/chat/completions"
]

authorization = "Bearer pat_Ngw3bHl3qpi4ndxUAiVvCwz0CWv2vlPcd5NtwcR9ULeWXEC5FISLgolvZ2lbBcF3"
bot_id = "7620644111070461961"

print("测试不同的Coze API端点...")

for endpoint in endpoints:
    print(f"\n=== 测试端点: {endpoint} ===")
    
    headers = {
        'Authorization': authorization,
        'Content-Type': 'application/json'
    }
    
    # 尝试不同的参数格式
    payloads = [
        {
            'bot_id': bot_id,
            'user_id': 'test_user',
            'query': '你好',
            'stream': False
        },
        {
            'bot_id': bot_id,
            'user_id': 'test_user',
            'query': '你好'
        },
        {
            'model': 'gpt-4o-mini',
            'messages': [{'role': 'user', 'content': '你好'}]
        }
    ]
    
    for i, payload in enumerate(payloads):
        print(f"\n  参数格式 {i+1}:")
        try:
            response = requests.post(endpoint, headers=headers, json=payload, timeout=30)
            print(f"    状态: {response.status_code}")
            
            if response.status_code == 200:
                try:
                    result = response.json()
                    print(f"    响应: {json.dumps(result, ensure_ascii=False)[:300]}...")
                except:
                    print(f"    响应内容: {response.text[:300]}...")
            else:
                print(f"    错误: {response.text[:200]}")
                
        except Exception as e:
            print(f"    异常: {str(e)}")

# 尝试使用API key方式
print("\n=== 测试使用API Key方式 ===")
headers2 = {
    'Content-Type': 'application/json',
    'X-Coze-Api-Key': 'pat_Ngw3bHl3qpi4ndxUAiVvCwz0CWv2vlPcd5NtwcR9ULeWXEC5FISLgolvZ2lbBcF3'
}

try:
    response = requests.post(
        "https://api.coze.cn/v3/chat",
        headers=headers2,
        json={'bot_id': bot_id, 'user_id': 'test', 'query': 'hello', 'stream': False}
    )
    print(f"状态: {response.status_code}")
    print(f"响应: {json.dumps(response.json(), ensure_ascii=False)}")
except Exception as e:
    print(f"错误: {str(e)}")