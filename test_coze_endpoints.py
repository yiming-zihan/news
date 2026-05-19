import requests
import json

authorization = "Bearer pat_Ngw3bHl3qpi4ndxUAiVvCwz0CWv2vlPcd5NtwcR9ULeWXEC5FISLgolvZ2lbBcF3"
bot_id = "7620644111070461961"

headers = {
    'Authorization': authorization,
    'Content-Type': 'application/json'
}

print("测试不同的Coze API端点...")

# 测试不同的API端点
endpoints = [
    "https://api.coze.cn/v3/chat",
    "https://api.coze.cn/v3/workspace/chat",
    "https://api.coze.cn/open_api/v2/chat",
    "https://api.coze.cn/api/v1/chat"
]

for endpoint in endpoints:
    print(f"\n=== 测试端点: {endpoint} ===")
    
    payload = {
        'bot_id': bot_id,
        'user_id': 'test_user',
        'query': '你好',
        'stream': False
    }
    
    try:
        response = requests.post(endpoint, headers=headers, json=payload, timeout=30)
        print(f"响应状态: {response.status_code}")
        result = response.json()
        print(f"响应: {json.dumps(result, ensure_ascii=False)[:300]}...")
        
        if result.get('code') == 0:
            status = result.get('data', {}).get('status')
            print(f"状态: {status}")
            
            if status == 'in_progress':
                # 尝试轮询获取结果
                conversation_id = result.get('data', {}).get('conversation_id')
                chat_id = result.get('data', {}).get('id')
                print(f"conversation_id: {conversation_id}")
                print(f"chat_id: {chat_id}")
                
    except Exception as e:
        print(f"错误: {str(e)}")

# 测试4: 使用API key方式认证
print("\n=== 测试4: 使用API Key认证 ===")
headers2 = {
    'Content-Type': 'application/json',
    'X-Coze-Api-Key': authorization.replace('Bearer ', '')
}

try:
    response4 = requests.post(
        "https://api.coze.cn/v3/chat",
        headers=headers2,
        json={'bot_id': bot_id, 'user_id': 'test', 'query': 'hello', 'stream': False}
    )
    print(f"响应状态: {response4.status_code}")
    print(f"响应: {json.dumps(response4.json(), ensure_ascii=False)}")
except Exception as e:
    print(f"错误: {str(e)}")