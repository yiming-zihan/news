import requests
import json

api_url = "https://api.coze.cn/v3/chat"
authorization = "Bearer pat_Ngw3bHl3qpi4ndxUAiVvCwz0CWv2vlPcd5NtwcR9ULeWXEC5FISLgolvZ2lbBcF3"
bot_id = "7620644111070461961"

headers = {
    'Authorization': authorization,
    'Content-Type': 'application/json'
}

print("测试Coze API流式响应...")

# 尝试使用stream=True
payload = {
    'bot_id': bot_id,
    'user_id': 'test_user',
    'query': '你好，请简单介绍一下自己',
    'stream': True
}

print("\n1. 使用stream=True...")
response = requests.post(api_url, headers=headers, json=payload, stream=True)
print(f"响应状态: {response.status_code}")

try:
    result_text = ""
    for line in response.iter_lines():
        if line:
            line_str = line.decode('utf-8')
            print(f"收到数据: {line_str[:200]}...")
            result_text += line_str
            
            # 解析数据
            if line_str.startswith('data:'):
                try:
                    data_str = line_str[5:].strip()
                    if data_str:
                        data = json.loads(data_str)
                        if data.get('type') == 'done':
                            print("\n✅ 流式响应完成")
                            break
                        elif data.get('type') == 'answer':
                            print(f"\n获取到答案: {data.get('content', '')[:200]}...")
                except:
                    pass
except KeyboardInterrupt:
    print("\n手动中断")
except Exception as e:
    print(f"处理流式响应时出错: {str(e)}")

print("\n2. 尝试使用workspace API...")
# Coze可能需要使用workspace API
workspace_url = "https://api.coze.cn/open_api/v2/chat"
payload2 = {
    'bot_id': bot_id,
    'user_id': 'test_user',
    'query': '你好',
    'stream': False
}

try:
    r2 = requests.post(workspace_url, headers=headers, json=payload2)
    print(f"workspace API响应: {r2.json()}")
except Exception as e:
    print(f"workspace API错误: {str(e)}")
