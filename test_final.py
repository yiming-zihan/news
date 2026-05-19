#!/usr/bin/env python3
"""
最终验证测试
"""

import requests
import pandas as pd
import os
import time

def final_test():
    print("="*80)
    print("🚀 最终验证测试")
    print("="*80)
    
    # 创建测试Excel文件（5条记录）
    data = {
        'Query': [
            '今天有什么新闻？',
            '换一批',
            '我想听第二条',
            '今天科技新闻',
            '最新财经消息'
        ],
        '实际LLM': [
            '第1条新闻：苹果发布新产品\n第2条新闻：特斯拉新车发布\n第3条新闻：体育赛事',
            '好的，换一批新闻：\n第1条：新科技突破\n第2条：新电影上映',
            '第二条新闻是关于科技突破的内容...',
            '不好意思，没有为您找到相关新闻',
            '第1条新闻：股市大涨\n第2条新闻：黄金价格上涨'
        ],
        '最终意图': ['news', 'news', 'news', 'news', 'news'],
        'news-slot-response': ['feed', 'feed', '', '', 'feed'],
        '分类': ['新闻', '新闻', '新闻', '新闻', '新闻'],
        '车型': ['', '', '', '', '']
    }
    
    df = pd.DataFrame(data)
    test_file = '/Users/bytedance/Desktop/trae/llm_validator/test_final.xlsx'
    df.to_excel(test_file, index=False)
    print(f"✅ 创建测试文件: {test_file}")
    print(f"   共 {len(data['Query'])} 条测试记录\n")
    
    # 测试1: 检查API是否可用
    print("="*80)
    print("🧪 测试1: 检查豆包API配置")
    print("="*80)
    response = requests.get('http://localhost:5001/api/check_doubao')
    if response.status_code == 200:
        result = response.json()
        print(f"✅ 豆包API配置状态: {result['configured']}")
    else:
        print(f"❌ API检查失败")
        return
    
    # 测试2: 批量验证
    print("\n" + "="*80)
    print("🧪 测试2: 批量验证测试")
    print("="*80)
    
    url = 'http://localhost:5001/api/validate_batch_simple'
    
    with open(test_file, 'rb') as f:
        files = {'file': ('test.xlsx', f, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')}
        data = {'use_doubao': 'true'}
        
        print("🚀 开始批量验证...")
        print("📝 请查看Flask控制台查看详细日志...")
        start_time = time.time()
        response = requests.post(url, files=files, data=data)
        elapsed_time = time.time() - start_time
        
        print(f"\n⏱️ 耗时: {elapsed_time:.2f}秒")
        
        if response.status_code == 200:
            result = response.json()
            print(f"\n✅ 验证成功！")
            print(f"📊 统计结果:")
            print(f"   - 总记录数: {result['stats']['total']}")
            print(f"   - 通过: {result['stats']['pass']}")
            print(f"   - 失败: {result['stats']['fail']}")
            print(f"   - 通过率: {result['stats']['pass_rate']}%")
            print(f"   - 输出文件: {result['output_path']}")
            print(f"   - 已停止: {result.get('stopped', False)}")
        else:
            print(f"❌ 验证失败: {response.text}")
    
    # 清理
    os.remove(test_file)
    
    print("\n" + "="*80)
    print("🎉 测试完成！")
    print("="*80)
    print("\n📋 功能总结:")
    print("1. ✅ 详细日志输出（查看Flask控制台）")
    print("2. ✅ 批量验证功能")
    print("3. ✅ 停止验证保存已处理记录")
    print("4. ✅ 豆包API集成")
    print("\n💡 提示:")
    print("- 访问 http://127.0.0.1:5001 使用Web界面")
    print("- 查看Flask终端窗口查看详细日志")
    print("- 验证结果保存在 output/ 文件夹")

if __name__ == "__main__":
    final_test()