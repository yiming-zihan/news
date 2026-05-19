#!/usr/bin/env python3
"""
尝试不同的Coze API参数格式
"""

import requests
import json
import warnings
warnings.filterwarnings('ignore', message='Unverified HTTPS request')

url = "https://api.coze.cn/v3/chat"
authorization = "Bearer pat_Ngw3bHl3qpi4ndxUAiVvCwz0CWv2vlPcd5NtwcR9ULeWXEC5FISLgolvZ2lbBcF3"
bot_id = "7620644111070461961"

headers = {
    'Authorization': authorization,
    'Content-Type': 'application/json'
}

# 测试不同的参数格式
test_cases = [
    # 1. 基本格式
    {
        'name': '基本格式',
        'params': {
            'bot_id': bot_id,
            'user_id': 'test_user_1',
            'query': '你好',
            'stream': True
        }
    },
    # 2. 不带stream
    {
        'name': '不带stream',
        'params': {
            'bot_id': bot_id,
            'user_id': 'test_user_2',
            'query': '你好'
        }
    },
    # 3. 带additional_messages
    {
        'name': '带additional_messages',
        'params': {
            'bot_id': bot_id,
            'user_id': 'test_user_3',
            'query': '你好',
            'stream': True,
            'additional_messages': []
        }
    },
    # 4. 带conversation_id
    {
        'name': '带conversation_id',
        'params': {
            'bot_id': bot_id,
            'user_id': 'test_user_4',
            'query': '你好',
            'stream': True,
            'conversation_id': 'test_conversation'
        }
    },
    # 5. 使用不同的API端点
    {
        'name': '使用Open API端点',
        'url': 'https://api.coze.cn/open_api/v2/chat',
        'params': {
            'bot_id': bot_id,
            'user': 'test_user_5',
            'query': '你好',
            'stream': False
        }
    }
]

for i, test_case in enumerate(test_cases):
    print(f"\n{'='*80}")
    print(f"测试 {i+1}: {test_case['name']}")
    print(f"{'='*80}")
    
    test_url = test_case.get('url', url)
    params = test_case['params']
    
    print(f"URL: {test_url}")
    print(f"参数: {json.dumps(params, ensure_ascii=False)}")
    
    try:
        response = requests.post(
            test_url,
            json=params,
            headers=headers,
            timeout=30,
            verify=False,
            stream=params.get('stream', False)
        )
        
        print(f"状态码: {response.status_code}")
        
        if response.status_code == 200:
            if params.get('stream'):
                # 处理流式响应
                print("\n流式响应:")
                for chunk in response.iter_content(chunk_size=1024):
                    if chunk:
                        print(f"  {chunk.decode('utf-8', errors='ignore')[:200]}")
            else:
                # 处理普通响应
                result = response.json()
                print(f"响应: {json.dumps(result, ensure_ascii=False)[:500]}...")
        else:
            print(f"错误: {response.text}")
            
    except Exception as e:
        print(f"异常: {str(e)}")
