import requests
import json

api_url = "https://api.coze.cn/v3/chat"
authorization = "Bearer pat_Ngw3bHl3qpi4ndxUAiVvCwz0CWv2vlPcd5NtwcR9ULeWXEC5FISLgolvZ2lbBcF3"
bot_id = "7620644111070461961"

headers = {
    'Authorization': authorization,
    'Content-Type': 'application/json'
}

print("详细测试Coze API流式响应格式...")

payload = {
    'bot_id': bot_id,
    'user_id': 'validator_user',
    'query': '你好',
    'stream': True
}

try:
    response = requests.post(api_url, headers=headers, json=payload, stream=True, timeout=60)
    print(f"\n响应状态码: {response.status_code}")
    print("响应头:")
    for key, value in response.headers.items():
        print(f"  {key}: {value}")
    
    print("\n流式响应内容:")
    line_count = 0
    for line in response.iter_lines():
        line_count += 1
        if line:
            line_str = line.decode('utf-8')
            print(f"\n第{line_count}行: {line_str}")
            
            try:
                # 尝试解析JSON
                if line_str.startswith('data:'):
                    data_str = line_str[5:].strip()
                    if data_str:
                        data = json.loads(data_str)
                        print(f"  JSON解析成功:")
                        print(f"    event: {data.get('event', 'N/A')}")
                        print(f"    type: {data.get('type', 'N/A')}")
                        print(f"    data keys: {list(data.get('data', {}).keys())}")
                        
                        # 检查是否有content字段
                        if 'content' in data.get('data', {}):
                            print(f"    content: {data.get('data', {}).get('content', '')[:100]}...")
            except json.JSONDecodeError as e:
                print(f"  JSON解析失败: {e}")
            
            if line_count > 20:
                print("\n...已显示20行，停止输出")
                break
                
except Exception as e:
    print(f"错误: {str(e)}")
    import traceback
    traceback.print_exc()