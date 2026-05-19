#!/usr/bin/env python3
import sys
import os
sys.path.insert(0, '/Users/bytedance/Desktop/trae/llm_validator')

from coze_validator import CozeValidator
import json

print("="*80)
print("测试Coze API验证功能")
print("="*80)

try:
    # 初始化Coze验证器
    validator = CozeValidator()
    
    # 检查配置
    print("\n1. 检查API配置...")
    print(f"   API URL: {validator.config.get('coze_api_url')}")
    print(f"   Bot ID: {validator.config.get('coze_bot_id')}")
    print(f"   Authorization: {validator.config.get('coze_authorization')[:30]}...")
    print(f"   是否已配置: {validator.is_api_configured()}")
    
    # 测试调用
    print("\n2. 测试Coze API调用...")
    test_query = "今天有什么科技新闻？"
    test_reply = "今天有三条科技新闻：1. 苹果发布新产品 2. 谷歌AI取得新进展 3. 特斯拉股价上涨"
    
    result = validator.validate_with_coze(test_query, test_reply)
    
    print(f"\n3. API返回结果:")
    print(f"   {result[:200]}...")
    
    # 解析结果
    print("\n4. 解析验证结果...")
    parsed = validator._parse_validation_result(result)
    print(f"   评分: {parsed['score']}")
    print(f"   理由: {parsed['reason']}")
    
    print("\n✅ Coze API测试成功！")
    
except Exception as e:
    print(f"\n❌ Coze API测试失败: {str(e)}")
    import traceback
    print(f"\n详细错误信息:")
    traceback.print_exc()
