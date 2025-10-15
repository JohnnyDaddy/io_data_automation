#!/usr/bin/env python3
"""시설물 유형 디버깅 스크립트"""

import pandas as pd
from pathlib import Path

def check_facility_types():
    """시설물 유형 정보 확인"""
    excel_file = "기계설비 자동화 양식 초안.xlsx"
    
    if not Path(excel_file).exists():
        print(f"❌ {excel_file} 파일을 찾을 수 없습니다.")
        return
    
    try:
        # 시설물유형 시트 읽기
        df = pd.read_excel(excel_file, sheet_name='시설물유형')
        print("📋 시설물 유형 정보:")
        print("-" * 50)
        
        for idx, row in df.iterrows():
            if pd.notna(row.iloc[0]) and pd.notna(row.iloc[1]):
                facility_code = int(row.iloc[0])
                facility_name = str(row.iloc[1])
                print(f"{facility_code:2d}: {facility_name}")
        
        # 특정 시설물 찾기
        print("\n🔍 사용자가 언급한 시설물:")
        print("-" * 30)
        target_facilities = ["기계설비", "엘리베이터", "에스컬레이터", "승강기"]
        
        for idx, row in df.iterrows():
            if pd.notna(row.iloc[1]):
                facility_name = str(row.iloc[1])
                for target in target_facilities:
                    if target in facility_name:
                        facility_code = int(row.iloc[0]) if pd.notna(row.iloc[0]) else "N/A"
                        print(f"✅ {facility_code}: {facility_name}")
        
        # 역사정보도 확인
        print(f"\n🏢 역사 정보:")
        print("-" * 20)
        station_df = pd.read_excel(excel_file, sheet_name='역사정보')
        
        target_stations = ["남산", "노포"]
        for target in target_stations:
            # 역사명 컬럼에서 찾기
            if '역사명' in station_df.columns:
                matching_stations = station_df[station_df['역사명'].str.contains(target, na=False)]
                if not matching_stations.empty:
                    for idx, row in matching_stations.iterrows():
                        station_code = row.get('역사코드', 'N/A')
                        station_name = row.get('역사명', 'N/A')
                        print(f"✅ {station_code}: {station_name}")
                else:
                    print(f"❌ '{target}' 역사를 찾을 수 없습니다.")
            else:
                print("❌ '역사명' 컬럼을 찾을 수 없습니다.")
                print(f"사용 가능한 컬럼: {list(station_df.columns)}")
        
    except Exception as e:
        print(f"❌ 오류 발생: {e}")

if __name__ == "__main__":
    check_facility_types()