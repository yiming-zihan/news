import requests
import json

api_url = "https://api.coze.cn/v3/chat"
authorization = "Bearer pat_Ngw3bHl3qpi4ndxUAiVvCwz0CWv2vlPcd5NtwcR9ULeWXEC5FISLgolvZ2lbBcF3"
bot_id = "7620644111070461961"

headers = {
    'Authorization': authorization,
    'Content-Type': 'application/json'
}

print("测试不同的请求参数格式...")

# 测试1: 使用stream=False获取完整响应
print("\n=== 测试1: 使用stream=False ===")
payload1 = {
    'bot_id': bot_id,
    'user_id': 'test_user_1',
    'query': '你好',
    'stream': False
}

try:
    response1 = requests.post(api_url, headers=headers, json=payload1)
    print(f"响应状态: {response1.status_code}")
    print(f"响应: {json.dumps(response1.json(), ensure_ascii=False)}")
except Exception as e:
    print(f"错误: {str(e)}")

# 测试2: 使用stream=True但检查event字段
print("\n=== 测试2: 使用stream=True ===")
payload2 = {
    'bot_id': bot_id,
    'user_id': 'test_user_2',
    'query': '你好',
    'stream': True
}

try:
    response2 = requests.post(api_url, headers=headers, json=payload2, stream=True)
    current_event = None
    
    for line in response2.iter_lines():
        if line:
            line_str = line.decode('utf-8')
            
            if line_str.startswith('event:'):
                current_event = line_str[6:].strip()
                print(f"事件: {current_event}")
            elif line_str.startswith('data:'):
                data_str = line_str[5:].strip()
                if data_str:
                    data = json.loads(data_str)
                    print(f"数据: {json.dumps(data, ensure_ascii=False)[:200]}...")
                    
                    # 检查错误
                    if current_event == 'conversation.chat.failed':
                        error = data.get('last_error', {})
                        print(f"错误代码: {error.get('code')}")
                        print(f"错误消息: {error.get('msg')}")
                        
except Exception as e:
    print(f"错误: {str(e)}")

# 测试3: 添加额外参数
print("\n=== 测试3: 添加额外参数 ===")
payload3 = {
    'bot_id': bot_id,
    'user_id': 'test_user_3',
    'query': '你好',
    'stream': False,
    'temperature': 0.7,
    'max_tokens': 1000,
    'model': 'gpt-4o-mini'  # 尝试指定模型
}

try:
    response3 = requests.post(api_url, headers=headers, json=payload3)
    print(f"响应状态: {response3.status_code}")
    print(f"响应: {json.dumps(response3.json(), ensure_ascii=False)}")
except Exception as e:
    print(f"错误: {str(e)}")
