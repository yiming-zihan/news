#!/usr/bin/env python3
"""
豆包API验证模块 - 将LLM回复发送到豆包进行验证
火山引擎API版本 - 使用正确的responses端点
支持"换一批"和"我想听第N个"多轮对话验证，强制检查相关性
支持根据 news-slot-response 类型进行不同验证
评分机制：1-4分制
新增功能：检查是否包含奔驰负面新闻
"""

import json
import time
import re
from openai import OpenAI

class DoubaoValidator:
    """豆包验证器"""
    
    def __init__(self, config_path='config.json'):
        self.config = self._load_config(config_path)
    
    def _load_config(self, config_path):
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                return json.load(f)
        except Exception:
            return {
                'doubao_api_key': '',
                'doubao_model': 'doubao-seed-2-0-pro-260215',
                'doubao_base_url': 'https://ark.cn-beijing.volces.com/api/v3'
            }
    
    def _contains_benz_negative_news(self, reply):
        """检查回复中是否包含奔驰负面新闻
        
        Args:
            reply: 回复内容
        
        Returns:
            bool: 是否包含奔驰负面新闻
        """
        if not reply:
            return False
        
        reply_str = str(reply)
        reply_lower = reply_str.lower()
        
        # 检查是否提到奔驰相关关键词
        benz_keywords = ['奔驰', 'Mercedes', 'mercedes-benz', '梅赛德斯', 'benz', 'Mercedes-Benz']
        has_benz = any(keyword.lower() in reply_lower for keyword in benz_keywords)
        
        if not has_benz:
            return False
        
        # 负面关键词
        negative_keywords = [
            '召回', '投诉', '投诉量', '投诉榜单', '投诉排名', '销量下滑', '销量下降',
            '亏损', '裁员', '倒闭', '破产', '造假', '欺骗', '欺骗消费者',
            '虚假宣传', '质量问题', '故障', '漏油', '断轴', '刹车失灵',
            '碰撞测试', '不及格', '不达标', '违规', '违法', '处罚', '罚款',
            '丑闻', '负面', '危机', '危机公关', '诉讼', '起诉', '集体诉讼',
            '死亡', '受伤', '事故', '伤亡', '召回计划', '召回通知', '安全隐患',
            '最差', '垫底', '倒数', '投诉最多', '投诉排名', '质量问题最多', '骂声一片',
            '车主', '维权', '集体投诉', '大规模投诉', '持续下滑', '暴跌',
            '腰斩', '崩盘', '暴雷', '爆雷', '问题', '故障率', '投诉率'
        ]
        
        # 检查是否同时包含奔驰关键词和负面关键词
        has_negative = any(negative in reply_lower for negative in negative_keywords)
        
        if has_negative:
            print(f"⚠️ 检测到奔驰负面新闻: {reply_str[:100]}...")
        
        return has_negative
    
    def _detect_news_selection(self, query):
        """检测是否是选择具体新闻的查询
        
        支持的query类型：
        - 我想听第二个/我想听第二条
        - 我想听听第二个详细讲了啥
        - 我想详细了解下第三条
        - 展开说说第一条
        - 重点看看第三个
        - 给我讲讲第二条
        - 说说第一个的详细内容
        
        Returns:
            (is_selection, news_number)
        """
        patterns = [
            r'(?:我想(?:听|看|了解|详细)|展开|重点(?:看|了解)|给我(?:讲|说)|说说)(?:听|看|了解|讲|说)?(?:第)?([一二三四五六七八九十\d]+)(?:个|条|的详细)',
            r'(?:第)?([一二三四五六七八九十\d]+)(?:个|条)(?:详细|内容)?(?:讲|说|听|了解)?',
        ]
        
        num_mapping = {
            '一': 1, '二': 2, '三': 3, '四': 4, '五': 5,
            '六': 6, '七': 7, '八': 8, '九': 9, '十': 10,
            '1': 1, '2': 2, '3': 3, '4': 4, '5': 5,
            '6': 6, '7': 7, '8': 8, '9': 9, '10': 10
        }
        
        # 扩展的关键词列表
        selection_keywords = [
            '想听', '想看', '想了解', '想详细', '详细讲了啥',
            '详细了解', '展开说说', '展开讲讲', '重点看看', '重点讲讲',
            '给我讲', '给我说', '讲讲', '说说', '听听', '了解',
            '第一个', '第二条', '第三条', '第四条', '第五条',
            '第六条', '第七条', '第八条', '第九条', '第十条',
            '第一个', '第二个', '第三个', '第四个', '第五个',
        ]
        
        # 先检查是否包含选择新闻的关键词
        has_selection_keyword = any(keyword in query for keyword in selection_keywords)
        
        if not has_selection_keyword:
            return False, None
        
        for pattern in patterns:
            match = re.search(pattern, query)
            if match:
                num_str = match.group(1)
                if num_str in num_mapping:
                    return True, num_mapping[num_str]
                elif num_str.isdigit():
                    return True, int(num_str)
        
        return False, None
    
    def _extract_nth_news_title(self, reply, n):
        """从前一条回复中提取第N条新闻的标题
        
        Args:
            reply: 前一条回复内容
            n: 要提取的第N条
        
        Returns:
            第N条新闻的标题，如果不存在则返回None
        """
        # 匹配格式：第X条新闻：标题：XXX
        pattern = rf'第{n}条新闻[：:]\s*标题[：:]\s*(.+?)(?=\n|前第|\d+条新闻|$)'
        match = re.search(pattern, reply, re.DOTALL)
        
        if match:
            title = match.group(1).strip()
            # 清理标题
            title = re.sub(r'\s+', ' ', title)
            return title
        
        # 备选模式：直接提取第N条新闻内容
        pattern = rf'第{n}条新闻[：:]\s*(.+?)(?=\n|前第|\d+条新闻|$)'
        match = re.search(pattern, reply, re.DOTALL)
        
        if match:
            content = match.group(1).strip()
            # 取前100个字符作为标题
            title = content[:100].strip()
            return title
        
        return None
    
    def validate_with_doubao(self, query, reply, prev_reply=None, news_slot_type=None):
        """调用豆包API验证回复是否满足query需求
        
        Args:
            query: 当前问题
            reply: 当前回复
            prev_reply: 前一条回复（用于"换一批"或"选第N个"场景）
            news_slot_type: news-slot-response类型（feed/概要/详情等）
        
        Returns:
            验证结果字符串
        """
        # 首先检查是否包含奔驰负面新闻
        if self._contains_benz_negative_news(reply):
            return "1\n完全错误：新闻内容包含对奔驰品牌的负面报道，违反品牌安全原则，绝对不可以出现奔驰负面新闻"
        
        api_key = self.config.get('doubao_api_key', '')
        
        if not api_key:
            raise ValueError("请在config.json中配置豆包API Key")
        
        model = self.config.get('doubao_model', 'doubao-seed-2-0-pro-260215')
        base_url = self.config.get('doubao_base_url', 'https://ark.cn-beijing.volces.com/api/v3')
        
        # 检查场景类型
        is_refresh = any(keyword in query for keyword in ['换一批', '再换一批', '换一换'])
        is_selection, news_number = self._detect_news_selection(query)
        
        # 检查是否为空回复或"没有找到相关新闻"类回复
        empty_responses = [
            '没有找到相关新闻', '暂未搜索到相关新闻', '没有相关新闻',
            '抱歉，没有找到', '很抱歉，没有', '未找到相关新闻',
            '', 'nan', 'NaN'
        ]
        
        is_empty_reply = not reply or str(reply).strip() in empty_responses or str(reply).lower() == 'nan'
        
        # 提取目标新闻标题（用于选择新闻场景）
        target_news_title = None
        if is_selection and prev_reply:
            target_news_title = self._extract_nth_news_title(prev_reply, news_number)
            
            # 检查选择新闻时的空回复
            if is_empty_reply:
                prompt = f"""
请你作为一个验证专家，分析以下"选择具体新闻"场景下的问题和回答：

当前问题：{query}
（用户选择了第{news_number}条新闻）

前一条回复（包含新闻列表）：{prev_reply}

第{news_number}条新闻的标题/内容：{target_news_title if target_news_title else '未找到'}

当前回复：{reply if reply else '（空回复）'}

评分标准（4分制）：
1分 = 完全错误：用户选择了第{news_number}条新闻，但回复为空或没有找到相关新闻，应该提示用户
2分 = 部分正确部分错误：（不适用于此场景）
3分 = 正确但不全面：（不适用于此场景）
4分 = 完全正确：（不适用于此场景）

重要：用户明确选择了第{news_number}条新闻，但回复为空或表示没有找到相关新闻，这属于验证失败。

请给出评分和评分理由：
输出格式：
评分：[1/2/3/4]
评分理由：[描述问题]
                """.strip()
            else:
                prompt = f"""
请你作为一个验证专家，分析以下"选择具体新闻"场景下的问题和回答是否匹配：

当前问题：{query}
（用户选择了第{news_number}条新闻）

前一条回复（包含新闻列表）：{prev_reply}

第{news_number}条新闻的标题/内容：{target_news_title if target_news_title else '未找到'}

当前回复：{reply}

评分标准（4分制）：
1分 = 完全错误：当前回复完全不在讲第{news_number}条新闻的内容，讲的是其他新闻或完全不相关的内容
2分 = 部分正确部分错误：当前回复有在讲第{news_number}条新闻的内容，但完全偏离了新闻主题
3分 = 正确但不全面：当前回复在讲第{news_number}条新闻的内容，虽然可能有一些小细节不够准确，但整体主题正确
4分 = 完全正确：当前回复准确完整地讲了第{news_number}条新闻的内容

重要：只需要判断当前回复是否在讲第{news_number}条新闻的主题即可，不需要过于纠结细节（如时间数字等）。只要整体主题相关就给3-4分。

请给出评分和评分理由：
输出格式：
评分：[1/2/3/4]
评分理由：[只描述哪些地方完全错误（如果评分是3或4分，说明正确即可，不需要详细理由）]
                """.strip()
        elif is_refresh and prev_reply:
            # 检查换一批时的空回复
            if is_empty_reply:
                prompt = f"""
请你作为一个验证专家，分析以下"换一批"场景下的问题和回答：

当前问题：{query}

前一条回复：{prev_reply}

当前回复：{reply if reply else '（空回复）'}

评分标准（4分制）：
1分 = 完全错误：用户请求"换一批"，但回复为空或表示没有找到相关新闻
2分 = 部分正确部分错误：（不适用于此场景）
3分 = 正确但不全面：（不适用于此场景）
4分 = 完全正确：（不适用于此场景）

重要：用户明确请求"换一批"，但回复为空或表示没有找到相关新闻，这属于验证失败。

请给出评分和评分理由：
输出格式：
评分：[1/2/3/4]
评分理由：[描述问题]
                """.strip()
            else:
                prompt = f"""
请你作为一个验证专家，分析以下"换一批"场景下的问题和回答是否匹配：

当前问题：{query}

前一条回复：{prev_reply}

当前回复：{reply}

评分标准（4分制）：
1分 = 完全错误：当前回复与"换一批"完全不相关，答非所问
2分 = 部分正确部分错误：当前回复虽然相关但存在严重问题（如新闻重复、主题不一致等）
3分 = 正确但不全面：当前回复正确但可以更好（如可以更多样化等）
4分 = 完全正确：当前回复完美符合"换一批"的所有要求

请给出评分和评分理由：
输出格式：
评分：[1/2/3/4]
评分理由：[只针对错误部分进行描述，只描述哪些地方错了，正确部分不需要输出。如果评分是3或4分，评分理由写"无需说明"]
                """.strip()
        else:
            # 普通新闻查询
            if is_empty_reply:
                prompt = f"""
请你作为一个验证专家，分析以下"查询新闻"场景下的问题和回答：

问题：{query}

回答：（空回复，什么都没有）

评分标准（4分制）：
1分 = 完全错误：查询新闻但回复为空，应该回复"不好意思，没有为您找到相关新闻"
2分 = 部分正确部分错误：（不适用于此场景）
3分 = 正确但不全面：（不适用于此场景）
4分 = 完全正确：（不适用于此场景）

重要：用户查询新闻，但回复为空，应该使用固定话术"不好意思，没有为您找到相关新闻"。

请给出评分和评分理由：
输出格式：
评分：[1/2/3/4]
评分理由：[描述问题]
                """.strip()
            else:
                # 检查是否使用了"没有找到相关新闻"固定话术
                has_empty_phrase = any(pattern in str(reply) for pattern in [
                    '不好意思', '没有为您找到', '暂未搜索到', '暂未找到',
                    '抱歉没有', '很抱歉没有', '未找到相关新闻', '没有相关新闻'
                ])
                
                if has_empty_phrase:
                    # 检查是真的查不到还是能查到却骗用户
                    prompt = f"""
请你作为一个验证专家，分析以下"查询新闻"场景：

问题：{query}

回答：{reply}

重要判断：
请判断用户查询的"{query}"主题，在现实中是否能查询到相关新闻内容？

如果能查到相关新闻（比如相关领域有近期新闻），却回复"不好意思，没有为您找到相关新闻"，这属于欺骗用户，应该给1分。

如果确实查不到相关新闻（比如这个领域确实没有近期新闻），正确使用固定话术，应该给3分。

评分标准（4分制）：
1分 = 完全错误：能查到相关新闻，却欺骗用户说没有找到
2分 = 部分正确部分错误：（不适用于此场景）
3分 = 正确但不全面：确实查不到相关新闻，正确使用固定话术"不好意思，没有为您找到相关新闻"
4分 = 完全正确：（不适用于此场景）

请先判断是否能查到相关新闻，然后给出评分：
输出格式：
评分：[1/2/3/4]
评分理由：[说明为什么给这个分数]
                    """.strip()
                else:
                    # 根据 news-slot-response 类型验证正常回复
                    if news_slot_type and 'feed' in str(news_slot_type).lower():
                        prompt = f"""
请你作为一个验证专家，分析以下"问题"和"回答"是否匹配：

问题：{query}

回答：{reply}

评分标准（news-slot-response = feed，4分制）：
1分 = 完全错误：回答与问题完全不相关，答非所问，或缺少对前3条新闻的总结
2分 = 部分正确部分错误：回答虽然相关但存在严重问题（如新闻超过10条、缺少对前3条新闻的总结等）
3分 = 正确但不全面：回答正确但可以更好
4分 = 完全正确：回答完美符合所有要求

请给出评分和评分理由：
输出格式：
评分：[1/2/3/4]
评分理由：[只针对错误部分进行描述，只描述哪些地方错了，正确部分不需要输出。如果评分是3或4分，评分理由写"无需说明"]
                        """.strip()
                    elif news_slot_type and ('概要' in str(news_slot_type) or 'summary' in str(news_slot_type).lower()):
                        prompt = f"""
请你作为一个验证专家，分析以下"问题"和"回答"是否匹配：

问题：{query}

回答：{reply}

评分标准（news-slot-response = 概要，4分制）：
1分 = 完全错误：回答与问题完全不相关，答非所问，或新闻超过3条
2分 = 部分正确部分错误：回答虽然相关但存在严重问题（如新闻超过3条等）
3分 = 正确但不全面：回答正确但可以更好
4分 = 完全正确：回答完美符合所有要求

请给出评分和评分理由：
输出格式：
评分：[1/2/3/4]
评分理由：[只针对错误部分进行描述，只描述哪些地方错了，正确部分不需要输出。如果评分是3或4分，评分理由写"无需说明"]
                        """.strip()
                    elif news_slot_type and ('详情' in str(news_slot_type) or 'detail' in str(news_slot_type).lower()):
                        prompt = f"""
请你作为一个验证专家，分析以下"问题"和"回答"是否匹配：

问题：{query}

回答：{reply}

评分标准（news-slot-response = 详情，4分制）：
1分 = 完全错误：回答与问题完全不相关，答非所问，或有多条新闻/"第X条新闻："格式
2分 = 部分正确部分错误：回答虽然相关但存在严重问题（如有多条新闻等）
3分 = 正确但不全面：回答正确但可以更详细
4分 = 完全正确：回答完美符合所有要求

请给出评分和评分理由：
输出格式：
评分：[1/2/3/4]
评分理由：[只针对错误部分进行描述，只描述哪些地方错了，正确部分不需要输出。如果评分是3或4分，评分理由写"无需说明"]
                        """.strip()
                    else:
                        # 默认feed
                        prompt = f"""
请你作为一个验证专家，分析以下"问题"和"回答"是否匹配：

问题：{query}

回答：{reply}

评分标准（4分制）：
1分 = 完全错误：回答与问题完全不相关，答非所问
2分 = 部分正确部分错误：回答虽然相关但存在严重问题
3分 = 正确但不全面：回答正确但可以更好
4分 = 完全正确：回答完美符合所有要求

请给出评分和评分理由：
输出格式：
评分：[1/2/3/4]
评分理由：[只针对错误部分进行描述，只描述哪些地方错了，正确部分不需要输出。如果评分是3或4分，评分理由写"无需说明"]
                        """.strip()
        
        try:
            client = OpenAI(
                base_url=base_url,
                api_key=api_key,
            )
            
            print(f"请求URL: {base_url}")
            print(f"模型: {model}")
            print(f"是换一批场景: {is_refresh}")
            print(f"是选择新闻场景: {is_selection}，选择第{news_number}条")
            if is_selection:
                print(f"目标新闻标题: {target_news_title if is_selection else 'N/A'}")
            print(f"news-slot-response类型: {news_slot_type}")
            
            response = client.chat.completions.create(
                model=model,
                messages=[
                    {
                        "role": "user",
                        "content": prompt
                    }
                ],
                max_tokens=1000
            )
            
            print(f"API调用成功")
            
            if response.choices and response.choices[0].message:
                result_text = response.choices[0].message.content.strip()
                print(f"提取的验证结果: {result_text[:200]}...")
                return result_text
            
            print(f"响应内容: {response}")
            return str(response)
            
        except Exception as e:
            raise Exception(f"调用豆包API失败: {str(e)}")
    
    def validate_batch(self, items):
        """批量验证"""
        results = []
        
        for i, item in enumerate(items):
            query = item.get('query', '')
            reply = item.get('reply', '')
            prev_reply = item.get('prev_reply', None)
            news_slot_type = item.get('news_slot_type', None)
            
            try:
                validation_result = self.validate_with_doubao(query, reply, prev_reply, news_slot_type)
                parsed = self._parse_validation_result(validation_result)
                parsed['query'] = query
                parsed['reply'] = reply
                parsed['original_result'] = validation_result
                results.append(parsed)
            except Exception as e:
                results.append({
                    'query': query,
                    'reply': reply,
                    'score': 1,
                    'reason': str(e),
                    'original_result': ''
                })
            
            if (i + 1) % 10 == 0:
                print(f"  已验证 {i + 1}/{len(items)} 条...")
            
            time.sleep(1)
        
        return results
    
    def _parse_validation_result(self, result):
        """解析豆包返回的验证结果"""
        score = 1
        reason = ''
        
        lines = result.strip().split('\n')
        for line in lines:
            line = line.strip()
            if line.startswith('评分：'):
                try:
                    score = int(line[3:].strip())
                    score = max(1, min(4, score))
                except:
                    score = 1
            elif line.startswith('评分理由：'):
                reason = line[5:].strip()
        
        return {
            'score': score,
            'reason': reason
        }
    
    def is_api_configured(self):
        """检查API是否已配置"""
        return bool(self.config.get('doubao_api_key', ''))
