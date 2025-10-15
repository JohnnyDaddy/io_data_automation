#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import pandas as pd

def check_facility_types():
    """시설물 유형 시트 확인"""
    try:
        # Excel 파일에서 시설물유형 시트 직접 읽기
        df = pd.read_excel('IO_Template_v5.7.xlsx', sheet_name='시설물유형')
        
        print("📋 시설물유형 시트 내용:")
        print(f"총 {len(df)}행")
        print()
        
        for idx, row in df.iterrows():
            if pd.notna(row['코드']) and pd.notna(row['유형']):
                code = int(row['코드'])
                name = str(row['유형'])
                print(f"{code:2d}: {name}")
        
        # 53번 확인
        has_53 = any(int(row['코드']) == 53 for _, row in df.iterrows() if pd.notna(row['코드']))
        print()
        print(f"53번 존재 여부: {'❌ 없음' if not has_53 else '✅ 있음'}")
        
        # 52번 확인  
        has_52 = any(int(row['코드']) == 52 for _, row in df.iterrows() if pd.notna(row['코드']))
        print(f"52번 존재 여부: {'❌ 없음' if not has_52 else '✅ 있음'}")
        
    except Exception as e:
        print(f"❌ 오류 발생: {e}")

if __name__ == "__main__":
    check_facility_types()