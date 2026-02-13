#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
读取query_detail_book和query_balance_book方法的完整实现
"""

def read_methods():
    with open('main.py', 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    # 找到query_detail_book方法的开始行
    detail_start = -1
    balance_start = -1
    
    for i, line in enumerate(lines):
        if 'def query_detail_book(self):' in line:
            detail_start = i
        elif 'def query_balance_book(self):' in line:
            balance_start = i
    
    if detail_start != -1:
        print("=" * 80)
        print("query_detail_book方法:")
        print("=" * 80)
        # 从detail_start开始，找到下一个def或文件结束
        for i in range(detail_start, min(detail_start + 100, len(lines))):
            print(lines[i], end='')
            if i < len(lines) - 1 and lines[i+1].strip().startswith('def ') and 'def query_balance_book' not in lines[i+1]:
                break
        print("\n" + "=" * 80)
    
    if balance_start != -1:
        print("query_balance_book方法:")
        print("=" * 80)
        # 从balance_start开始，找到下一个def或文件结束
        for i in range(balance_start, min(balance_start + 100, len(lines))):
            print(lines[i], end='')
            if i < len(lines) - 1 and lines[i+1].strip().startswith('def ') and 'def query_balance_book' not in lines[i+1]:
                break
        print("\n" + "=" * 80)

if __name__ == "__main__":
    read_methods()