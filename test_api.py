#!/usr/bin/env python3
"""
豆包API测试诊断脚本
用于诊断和测试豆包API调用
"""

import json
from openai import OpenAI

def load_config():
    try:
        with open('config.json', 'r', encoding='utf-8') as f:
            return json.load(f)
    except Exception as e:
        print(f"加载配置失败: {e}")
        return None

def test_api_connection():
    config = load_config()
    if not config:
        return
    
    api_key = config.get('doubao_api_key', '')
    base_url = config.get('doubao_base_url', '')
    model = config.get('doubao_model', '')
    
    print("="*60)
    print("豆包API诊断测试")
    print("="*60)
    print(f"API Key: {api_key[:20]}...")
    print(f"Base URL: {base_url}")
    print(f"Model: {model}")
    print()
    
    try:
        # 测试1: 初始化客户端
        print("测试1: 初始化OpenAI客户端...")
        client = OpenAI(
            api_key=api_key,
            base_url=base_url,
        )
        print("✓ 客户端初始化成功")
        print()
        
        # 测试2: 列出可用模型
        print("测试2: 尝试列出可用模型...")
        try:
            models = client.models.list()
            print(f"✓ 成功获取模型列表")
            print(f"  找到 {len(models.data)} 个模型:")
            for m in models.data:
                print(f"    - {m.id}")
        except Exception as e:
            print(f"✗ 获取模型列表失败: {e}")
        print()
        
        # 测试3: 尝试调用聊天
        print("测试3: 尝试调用聊天API...")
        try:
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {"role": "user", "content": "你好"}
                ],
                max_tokens=50
            )
            print("✓ API调用成功!")
            print(f"  返回内容: {response.choices[0].message.content}")
        except Exception as e:
            print(f"✗ 调用失败: {e}")
            if hasattr(e, 'response'):
                print(f"  响应状态: {e.response.status_code}")
                print(f"  响应内容: {e.response.text}")
        print()
        
    except Exception as e:
        print(f"✗ 测试失败: {e}")

if __name__ == "__main__":
    test_api_connection()
