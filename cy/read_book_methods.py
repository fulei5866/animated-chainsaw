#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
临时脚本：读取main.py中的账簿查询方法
"""

import re

def read_book_methods():
    """读取账簿查询方法"""
    with open('main.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    # 查找query_detail_book方法
    detail_pattern = r'def query_detail_book\(self\):.*?(?=def \w+\(self\):|$)'
    detail_match = re.search(detail_pattern, content, re.DOTALL)
    
    if detail_match:
        print("=" * 80)
        print("query_detail_book方法:")
        print("=" * 80)
        print(detail_match.group(0)[:2000])  # 只打印前2000字符
        print("\n" + "=" * 80)
    
    # 查找query_balance_book方法
    balance_pattern = r'def query_balance_book\(self\):.*?(?=def \w+\(self\):|$)'
    balance_match = re.search(balance_pattern, content, re.DOTALL)
    
    if balance_match:
        print("query_balance_book方法:")
        print("=" * 80)
        print(balance_match.group(0)[:2000])  # 只打印前2000字符
        print("\n" + "=" * 80)

if __name__ == "__main__":
    read_book_methods()