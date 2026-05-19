#!/usr/bin/env python3
"""
测试豆包验证器
"""

from doubao_validator import DoubaoValidator

def test_validator():
    validator = DoubaoValidator()
    
    print("测试1: 基本验证")
    result = validator.validate_with_doubao(
        query="今天有什么新闻？",
        reply="今天的新闻有：\n1. 科技巨头发布新产品\n2. 股市上涨\n3. 体育赛事结果"
    )
    print(f"结果: {result}")
    parsed = validator._parse_validation_result(result)
    print(f"解析结果: 评分={parsed['score']}, 理由={parsed['reason']}")
    print()
    
    print("测试2: 换一批场景")
    result2 = validator.validate_with_doubao(
        query="换一批",
        reply="好的，为您更换一批新闻：\n1. 新的新闻1\n2. 新的新闻2",
        prev_reply="之前的新闻：\n1. 旧新闻1\n2. 旧新闻2"
    )
    print(f"结果: {result2}")
    parsed2 = validator._parse_validation_result(result2)
    print(f"解析结果: 评分={parsed2['score']}, 理由={parsed2['reason']}")
    print()
    
    print("测试3: 选择第N条新闻场景")
    result3 = validator.validate_with_doubao(
        query="我想听第二条",
        reply="第二条新闻是关于科技方面的重要进展...",
        prev_reply="第1条新闻：标题1\n第2条新闻：科技突破\n第3条新闻：体育新闻"
    )
    print(f"结果: {result3}")
    parsed3 = validator._parse_validation_result(result3)
    print(f"解析结果: 评分={parsed3['score']}, 理由={parsed3['reason']}")
    print()
    
    print("测试4: 空回复场景")
    result4 = validator.validate_with_doubao(
        query="今天有什么新闻？",
        reply=""
    )
    print(f"结果: {result4}")
    parsed4 = validator._parse_validation_result(result4)
    print(f"解析结果: 评分={parsed4['score']}, 理由={parsed4['reason']}")

if __name__ == "__main__":
    test_validator()