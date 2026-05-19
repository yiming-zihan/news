import requests

# 测试流式API
url = 'http://127.0.0.1:5001/api/validate_stream'

# 创建一个简单的测试请求
files = {
    'file': open('/Users/bytedance/Downloads/LLM_master/benz新闻总结20260512133251测试结果.xlsx', 'rb')
}
data = {
    'use_doubao': 'true'
}

print("开始测试流式API...")
try:
    response = requests.post(url, files=files, data=data, stream=True)
    print(f"响应状态码: {response.status_code}")
    
    for chunk in response.iter_content(chunk_size=1024):
        if chunk:
            print(f"收到数据: {chunk.decode('utf-8')}")
            
except Exception as e:
    print(f"错误: {e}")