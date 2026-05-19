#!/usr/bin/env python3
"""
测试正确的Coze API流式请求
"""

import requests
import json
import time

# 使用您提供的参数
url = "https://api.coze.cn/v3/chat"
authorization = "Bearer pat_Ngw3bHl3qpi4ndxUAiVvCwz0CWv2vlPcd5NtwcR9ULeWXEC5FISLgolvZ2lbBcF3"
bot_id = "7620644111070461961"

headers = {
    'Authorization': authorization,
    'Content-Type': 'application/json'
}

params = {
    'bot_id': bot_id,
    'user_id': 'test_user',
    'query': '你好',
    'stream': True
}

print("测试Coze API流式请求...")
print(f"URL: {url}")
print(f"Bot ID: {bot_id}")

try:
    response = requests.post(
        url,
        json=params,
        headers=headers,
        timeout=30,
        verify=False,
        stream=True  # 启用流式响应
    )
    
    print(f"\n响应状态: {response.status_code}")
    print(f"响应头: {dict(response.headers)}")
    
    # 处理流式响应
    full_content = ""
    buffer = ""
    
    for chunk in response.iter_content(chunk_size=1024):
        if chunk:
            buffer += chunk.decode('utf-8')
            
            # 处理事件
            while '\n\n' in buffer:
                event_str, buffer = buffer.split('\n\n', 1)
                
                lines = event_str.split('\n')
                event_type = None
                event_data = None
                
                for line in lines:
                    if line.startswith('event:'):
                        event_type = line[6:].strip()
                    elif line.startswith('data:'):
                        data_str = line[5:].strip()
                        if data_str:
                            try:
                                event_data = json.loads(data_str)
                            except:
                                pass
                
                if event_type and event_data:
                    print(f"\n事件: {event_type}")
                    print(f"数据: {json.dumps(event_data, ensure_ascii=False)[:300]}...")
                    
                    # 检查是否有消息内容
                    if event_type == 'conversation.message.delta':
                        content = event_data.get('content', '')
                        full_content += content
                        print(f"内容: {content}")
                    
                    # 检查错误
                    if event_type == 'conversation.chat.failed':
                        error = event_data.get('last_error', {})
                        print(f"错误代码: {error.get('code')}")
                        print(f"错误消息: {error.get('msg')}")
                    
                    # 检查完成
                    if event_type == 'conversation.chat.completed' or event_type == 'done':
                        print(f"\n✅ 完成！")
                        print(f"完整内容: {full_content}")
                        break
                
except Exception as e:
    print(f"错误: {str(e)}")
    import traceback
    traceback.print_exc()