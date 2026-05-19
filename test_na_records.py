#!/usr/bin/env python3
"""
测试非news记录的NA标记
"""

import requests
import pandas as pd
import os

def test_na_records():
    print("="*80)
    print("🧪 测试：非news记录标记为NA")
    print("="*80)
    
    # 创建测试Excel文件（混合news和非news记录）
    data = {
        'Query': [
            '今天有什么新闻？',
            '帮我搜索一下',
            '换一批',
            '打开音乐播放器',
            '最新科技新闻'
        ],
        '实际LLM': [
            '第1条新闻：苹果发布新产品\n第2条新闻：特斯拉新车\n第3条新闻：体育',
            '搜索结果：xxx',
            '好的，换一批新闻：\n新新闻1\n新新闻2',
            '音乐播放器已打开',
            '第1条新闻：AI突破\n第2条新闻：新能源\n第3条新闻：国际新闻'
        ],
        '最终意图': ['news', 'search', 'news', 'music', 'news'],
        'news-slot-response': ['feed', '', 'feed', '', 'feed'],
        '分类': ['新闻', '搜索', '新闻', '音乐', '新闻'],
        '车型': ['', '', '', '', '']
    }
    
    df = pd.DataFrame(data)
    test_file = '/Users/bytedance/Desktop/trae/llm_validator/test_na.xlsx'
    df.to_excel(test_file, index=False)
    
    print(f"\n📋 测试数据:")
    print(f"  - 总记录数: {len(data['Query'])}")
    print(f"  - news记录: 3条（行0,2,4）")
    print(f"  - 非news记录: 2条（行1,3）")
    print(f"    - 行1: search（搜索）")
    print(f"    - 行3: music（音乐）")
    
    # 测试批量验证
    url = 'http://localhost:5001/api/validate_batch_simple'
    
    with open(test_file, 'rb') as f:
        files = {'file': ('test.xlsx', f, 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')}
        data = {'use_doubao': 'true'}
        
        print(f"\n🚀 开始批量验证...")
        response = requests.post(url, files=files, data=data)
        
        if response.status_code == 200:
            result = response.json()
            print(f"\n✅ 验证成功！")
            print(f"📊 统计结果:")
            print(f"   - 总记录数: {result['stats']['total']}")
            print(f"   - 通过: {result['stats']['pass']}")
            print(f"   - 失败: {result['stats']['fail']}")
            print(f"   - NA（主意图错误）: {result['stats']['na']}")
            print(f"   - 通过率: {result['stats']['pass_rate']}%")
            print(f"   - 输出文件: {result['output_path']}")
            
            # 读取输出文件检查结果
            output_path = f"/Users/bytedance/Desktop/trae/llm_validator/output/{result['output_path']}"
            output_df = pd.read_excel(output_path)
            
            print(f"\n📋 输出文件详情:")
            for idx, row in output_df.iterrows():
                final_intent = row.get('最终意图', '')
                score = row.get('评分', '')
                result_val = row.get('评分结果', '')
                reason = str(row.get('评分理由', '')) if pd.notna(row.get('评分理由')) else ''
                
                if pd.isna(result_val) or str(result_val) == 'nan':
                    print(f"  行{idx}: [NA] {reason}")
                else:
                    score_str = str(score) if pd.notna(score) else 'NA'
                    print(f"  行{idx}: [{score_str}分/{result_val}] {reason[:50] if reason else '无'}")
        else:
            print(f"❌ 验证失败: {response.text}")
    
    # 清理
    os.remove(test_file)
    
    print("\n" + "="*80)
    print("✅ 测试完成！")
    print("="*80)

if __name__ == "__main__":
    test_na_records()