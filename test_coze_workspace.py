#!/usr/bin/env python3
"""
测试Coze API的workspace端点
"""

import requests
import json

authorization = "Bearer pat_Ngw3bHl3qpi4ndxUAiVvCwz0CWv2vlPcd5NtwcR9ULeWXEC5FISLgolvZ2lbBcF3"
bot_id = "7620644111070461961"

headers = {
    'Authorization': authorization,
    'Content-Type': 'application/json'
}

print("测试Coze Workspace API...")

# 尝试workspace端点
workspace_url = "https://api.coze.cn/v3/workspace"

# 1. 获取workspace列表
print("\n1. 获取workspace列表...")
try:
    response = requests.get(f"{workspace_url}/list", headers=headers)
    print(f"状态: {response.status_code}")
    print(f"响应: {json.dumps(response.json(), ensure_ascii=False)[:500]}...")
except Exception as e:
    print(f"错误: {str(e)}")

# 2. 尝试创建对话
print("\n2. 尝试创建对话...")
conversation_url = "https://api.coze.cn/v3/workspace/conversation/create"
payload = {
    'workspace_id': bot_id,  # 尝试使用bot_id作为workspace_id
    'bot_id': bot_id,
    'user_id': 'test_user',
    'query': '你好'
}

try:
    response = requests.post(conversation_url, headers=headers, json=payload)
    print(f"状态: {response.status_code}")
    print(f"响应: {json.dumps(response.json(), ensure_ascii=False)}")
except Exception as e:
    print(f"错误: {str(e)}")

# 3. 测试不带Bearer的认证
print("\n3. 测试不带Bearer的认证...")
headers2 = {
    'Authorization': 'pat_Ngw3bHl3qpi4ndxUAiVvCwz0CWv2vlPcd5NtwcR9ULeWXEC5FISLgolvZ2lbBcF3',
    'Content-Type': 'application/json'
}

try:
    response = requests.post(
        "https://api.coze.cn/v3/chat",
        headers=headers2,
        json={'bot_id': bot_id, 'user_id': 'test', 'query': '你好', 'stream': False}
    )
    print(f"状态: {response.status_code}")
    print(f"响应: {json.dumps(response.json(), ensure_ascii=False)}")
except Exception as e:
    print(f"错误: {str(e)}")

# 4. 尝试API key认证
print("\n4. 尝试API key认证...")
headers3 = {
    'Content-Type': 'application/json',
    'api-key': 'pat_Ngw3bHl3qpi4ndxUAiVvCwz0CWv2vlPcd5NtwcR9ULeWXEC5FISLgolvZ2lbBcF3'
}

try:
    response = requests.post(
        "https://api.coze.cn/v3/chat",
        headers=headers3,
        json={'bot_id': bot_id, 'user_id': 'test', 'query': '你好', 'stream': False}
    )
    print(f"状态: {response.status_code}")
    print(f"响应: {json.dumps(response.json(), ensure_ascii=False)}")
except Exception as e:
    print(f"错误: {str(e)}")