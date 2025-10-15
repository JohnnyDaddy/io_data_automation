#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import pandas as pd
import sys
from pathlib import Path

def analyze_facility_result_sample():
    """facility_result_sample.xlsx 파일 구조만 분석"""
    
    sample_file = Path("facility_result_sample.xlsx")
    if not sample_file.exists():
        print(f"❌ 샘플 파일을 찾을 수 없습니다: {sample_file}")
        return
    
    print(f"📊 facility_result_sample.xlsx 구조 분석")
    print("=" * 60)
    
    try:
        # 전체 데이터 읽기 (헤더 없이)
        df = pd.read_excel(sample_file, header=None)
        print(f"📋 전체 크기: {df.shape[0]}행 x {df.shape[1]}열")
        print()
        
        # 처음 10행 분석
        print("🔍 처음 10행 구조:")
        for i in range(min(10, len(df))):
            row_data = []
            for j in range(min(10, len(df.columns))):  # 처음 10열만
                cell_value = df.iloc[i, j]
                if pd.isna(cell_value):
                    row_data.append("(빈값)")
                else:
                    row_data.append(str(cell_value)[:15])  # 15자까지만
            print(f"행 {i+1:2d}: {' | '.join(row_data)}")
        
        print()
        print("🏢 컬럼 구조 (A~AC, 29개 열):")
        alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
        for i in range(min(29, len(df.columns))):
            col_letter = alphabet[i] if i < 26 else f"A{alphabet[i-26]}"
            
            # 4행(헤더)의 값 확인
            header_value = "(빈값)"
            if len(df) > 3:
                cell_value = df.iloc[3, i]  # 4행 (0-indexed에서 3)
                if not pd.isna(cell_value):
                    header_value = str(cell_value)[:20]
            
            print(f"{col_letter:3s}열 (인덱스{i:2d}): {header_value}")
        
        print()
        print("📊 데이터 행 예시 (5행부터):")
        if len(df) > 4:
            for row_idx in range(4, min(8, len(df))):  # 5-8행
                print(f"\n행 {row_idx+1}:")
                for col_idx in range(min(10, len(df.columns))):
                    col_letter = alphabet[col_idx] if col_idx < 26 else f"A{alphabet[col_idx-26]}"
                    cell_value = df.iloc[row_idx, col_idx]
                    if pd.isna(cell_value):
                        print(f"  {col_letter}: (빈값)")
                    else:
                        print(f"  {col_letter}: {cell_value}")
        
    except Exception as e:
        print(f"❌ 분석 중 오류 발생: {e}")

if __name__ == "__main__":
    analyze_facility_result_sample()