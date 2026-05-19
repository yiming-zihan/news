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

print("测试Coze API消息轮询...")

payload = {
    'bot_id': bot_id,
    'user_id': 'test_user',
    'query': '今天有什么新闻？',
    'stream': False
}

response = requests.post(api_url, headers=headers, json=payload)
result = response.json()
print(f"POST响应: {json.dumps(result, ensure_ascii=False)[:300]}...")

if result.get('code') == 0:
    chat_data = result.get('data', {})
    conversation_id = chat_data.get('conversation_id')
    chat_code = chat_data.get('id')
    print(f"\nconversation_id: {conversation_id}")
    print(f"chat_code/id: {chat_code}")

    print(f"\n尝试不同的retrieve方式...")

    # 方式1: 使用 /retrieve 接口
    time.sleep(3)
    retrieve_url = f"https://api.coze.cn/v3/chat/retrieve?chat_code={chat_code}&conversation_id={conversation_id}"
    print(f"\n方式1 - URL参数: {retrieve_url}")
    r1 = requests.get(retrieve_url, headers=headers)
    print(f"响应: {r1.json()}")

    # 方式2: 使用 messages 接口
    time.sleep(3)
    messages_url = f"https://api.coze.cn/v3/chat/message/list?chat_code={chat_code}&conversation_id={conversation_id}"
    print(f"\n方式2 - messages接口: {messages_url}")
    r2 = requests.get(messages_url, headers=headers)
    print(f"响应: {json.dumps(r2.json(), ensure_ascii=False)[:500]}...")

    # 方式3: 直接在创建chat时获取完整响应
    time.sleep(3)
    retrieve_url2 = "https://api.coze.cn/v3/chat/retrieve"
    print(f"\n方式3 - 单独retrieve接口...")
    r3 = requests.get(
        retrieve_url2,
        headers=headers,
        params={
            'chat_code': chat_code,
            'conversation_id': conversation_id
        }
    )
    print(f"响应: {json.dumps(r3.json(), ensure_ascii=False)[:500]}...")

    # 方式4: 多次轮询原始POST的响应
    print(f"\n方式4 - 等待完成后再查询...")
    for i in range(5):
        time.sleep(2)
        # 重新创建chat
        r_new = requests.post(api_url, headers=headers, json=payload)
        new_result = r_new.json()
        if new_result.get('code') == 0:
            new_data = new_result.get('data', {})
            new_conversation_id = new_data.get('conversation_id')
            new_chat_code = new_data.get('id')

            print(f"\n第{i+1}次查询:")
            r_query = requests.get(
                "https://api.coze.cn/v3/chat/retrieve",
                headers=headers,
                params={
                    'chat_code': new_chat_code,
                    'conversation_id': new_conversation_id
                }
            )
            query_result = r_query.json()
            if query_result.get('code') == 0:
                status = query_result.get('data', {}).get('status')
                print(f"  status: {status}")
                if status == 'completed':
                    messages = query_result.get('data', {}).get('messages', [])
                    print(f"  消息数: {len(messages)}")
                    if messages:
                        for msg in messages[-2:]:
                            print(f"    {msg.get('role')}: {msg.get('content', '')[:100]}...")
                    break
