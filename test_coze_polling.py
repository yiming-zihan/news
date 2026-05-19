import requests
import json
import time

api_url = "https://api.coze.cn/v3/chat"
authorization = "Bearer pat_Ngw3bHl3qpi4ndxUAiVvCwz0CWv2vlPcd5NtwcR9ULeWXEC5FISLgolvZ2lbBcF3"
bot_id = "7620644111070461961"

headers = {
    'Authorization': authorization,
    'Content-Type': 'application/json'
}

print("测试异步查询Coze API...")

# 步骤1: 创建chat
print("\n1. 创建chat...")
payload = {
    'bot_id': bot_id,
    'user_id': 'test_user',
    'query': '你好',
    'stream': False
}

response = requests.post(api_url, headers=headers, json=payload)
result = response.json()
print(f"响应: {json.dumps(result, ensure_ascii=False)}")

if result.get('code') == 0:
    chat_data = result.get('data', {})
    conversation_id = chat_data.get('conversation_id')
    chat_id = chat_data.get('id')
    status = chat_data.get('status')
    
    print(f"\nconversation_id: {conversation_id}")
    print(f"chat_id: {chat_id}")
    print(f"当前状态: {status}")
    
    # 步骤2: 等待并轮询获取结果
    print("\n2. 等待并轮询获取结果...")
    max_wait = 60
    wait_interval = 2
    
    for i in range(int(max_wait / wait_interval)):
        time.sleep(wait_interval)
        
        # 尝试不同的retrieve方式
        print(f"\n轮询 {i+1}:")
        
        # 方式1: 使用chat_id作为chat_code
        retrieve_url = f"{api_url}/retrieve"
        params1 = {
            'chat_code': chat_id,
            'conversation_id': conversation_id
        }
        
        try:
            r1 = requests.get(retrieve_url, headers=headers, params=params1)
            r1_result = r1.json()
            print(f"方式1 (chat_code=chat_id): {json.dumps(r1_result, ensure_ascii=False)[:200]}...")
        except Exception as e:
            print(f"方式1错误: {str(e)}")
        
        # 方式2: 使用conversation_id作为chat_code
        params2 = {
            'chat_code': conversation_id,
            'conversation_id': conversation_id
        }
        
        try:
            r2 = requests.get(retrieve_url, headers=headers, params=params2)
            r2_result = r2.json()
            print(f"方式2 (chat_code=conversation_id): {json.dumps(r2_result, ensure_ascii=False)[:200]}...")
        except Exception as e:
            print(f"方式2错误: {str(e)}")
        
        # 方式3: 尝试直接获取消息列表
        messages_url = f"{api_url}/message/list"
        
        try:
            r3 = requests.get(messages_url, headers=headers, params=params1)
            r3_result = r3.json()
            print(f"方式3 (messages/list): {json.dumps(r3_result, ensure_ascii=False)[:200]}...")
        except Exception as e:
            print(f"方式3错误: {str(e)}")

print("\n3. 测试使用conversation_id重新查询...")
new_payload = {
    'bot_id': bot_id,
    'user_id': 'test_user',
    'query': '你好',
    'stream': False,
    'conversation_id': conversation_id
}

try:
    r4 = requests.post(api_url, headers=headers, json=new_payload)
    r4_result = r4.json()
    print(f"响应: {json.dumps(r4_result, ensure_ascii=False)}")
except Exception as e:
    print(f"错误: {str(e)}")