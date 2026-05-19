import requests
import json
import time

# Coze API配置
api_url = "https://api.coze.cn/v3/chat"
authorization = "Bearer pat_Ngw3bHl3qpi4ndxUAiVvCwz0CWv2vlPcd5NtwcR9ULeWXEC5FISLgolvZ2lbBcF3"
bot_id = "7620644111070461961"

headers = {
    'Authorization': authorization,
    'Content-Type': 'application/json'
}

# 1. 创建chat
print("1. 创建chat...")
payload = {
    'bot_id': bot_id,
    'user_id': 'test_user',
    'query': '你好',
    'stream': False
}

response = requests.post(api_url, headers=headers, json=payload)
result = response.json()
print(f"创建chat响应: {json.dumps(result, ensure_ascii=False)[:200]}...")

if result.get('code') == 0:
    chat_data = result.get('data', {})
    conversation_id = chat_data.get('conversation_id')
    chat_code = chat_data.get('id')
    status = chat_data.get('status')
    
    print(f"\n2. 获取的信息:")
    print(f"   chat_code: {chat_code}")
    print(f"   conversation_id: {conversation_id}")
    print(f"   status: {status}")
    
    # 2. 轮询retrieve接口
    if status == 'in_progress':
        print(f"\n3. 开始轮询retrieve接口...")
        retrieve_url = "https://api.coze.cn/v3/chat/retrieve"
        
        for i in range(10):
            time.sleep(2)
            
            print(f"\n轮询 {i+1}/10...")
            
            # 尝试不同的参数格式
            params = {
                'chat_code': chat_code,
                'conversation_id': conversation_id
            }
            
            try:
                retrieve_response = requests.get(retrieve_url, headers=headers, params=params)
                retrieve_result = retrieve_response.json()
                
                print(f"响应状态码: {retrieve_response.status_code}")
                print(f"响应内容: {json.dumps(retrieve_result, ensure_ascii=False)[:300]}...")
                
                if retrieve_result.get('code') == 0:
                    retrieve_data = retrieve_result.get('data', {})
                    retrieve_status = retrieve_data.get('status')
                    print(f"当前状态: {retrieve_status}")
                    
                    if retrieve_status == 'completed':
                        messages = retrieve_data.get('messages', [])
                        print(f"\n✅ 获取到 {len(messages)} 条消息")
                        for msg in messages[-2:]:
                            print(f"  - role: {msg.get('role')}, type: {msg.get('type')}")
                            print(f"    content: {msg.get('content', '')[:100]}...")
                        break
                        
            except Exception as e:
                print(f"轮询异常: {str(e)}")
                import traceback
                traceback.print_exc()

