import requests

# 测试简化版API
url = 'http://127.0.0.1:5001/api/validate_batch_simple'

# 创建一个简单的测试请求
files = {
    'file': open('/Users/bytedance/Downloads/LLM_master/benz新闻总结20260512133251测试结果.xlsx', 'rb')
}
data = {
    'use_doubao': 'true'
}

print("开始测试简化版API...")
try:
    response = requests.post(url, files=files, data=data)
    print(f"响应状态码: {response.status_code}")
    print(f"响应内容: {response.text}")
    
except Exception as e:
    print(f"错误: {e}")