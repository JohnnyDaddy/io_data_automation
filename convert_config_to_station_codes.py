"""
설정 파일을 호선_약칭에서 역사코드로 변환하는 스크립트
"""
import json
import pandas as pd
from pathlib import Path

def get_line_abbr_to_code_mapping():
    """호선_약칭 → 역사코드 매핑 딕셔너리 생성"""
    df = pd.read_excel('기준정보.xlsx', sheet_name='역사정보')
    
    line_abbr_to_code = {}
    for _, row in df.iterrows():
        line_number = row['호선']
        station_abbr = row['역사약칭']
        station_code = row['역사코드']
        line_abbr = f'{line_number}_{station_abbr}'
        line_abbr_to_code[line_abbr] = str(station_code)  # 문자열로 변환
    
    return line_abbr_to_code

def convert_config_file(file_path, mapping):
    """설정 파일의 키를 호선_약칭에서 역사코드로 변환"""
    print(f"변환 중: {file_path}")
    
    with open(file_path, 'r', encoding='utf-8') as f:
        data = json.load(f)
    
    # 파일 타입 확인
    if file_path.name == "facility_abbreviations.json":
        print(f"  ⏭️ {file_path.name}은 시설물 약칭 파일이므로 변환 건너뜀")
        return data
    
    converted_data = {}
    
    for facility_type, stations in data.items():
        if isinstance(stations, dict):  # 역사별 데이터가 있는 경우만 변환
            converted_stations = {}
            for line_abbr, count in stations.items():
                if line_abbr in mapping:
                    station_code = mapping[line_abbr]
                    converted_stations[station_code] = count
                    print(f"  {facility_type}: {line_abbr} → {station_code} (개수: {count})")
                else:
                    print(f"  ⚠️ 매핑 없음: {line_abbr}")
                    converted_stations[line_abbr] = count  # 매핑이 없으면 그대로 유지
            
            converted_data[facility_type] = converted_stations
        else:
            # 단순 값인 경우 그대로 복사
            converted_data[facility_type] = stations
    
    # 백업 생성
    backup_path = file_path.with_suffix('.json.backup')
    with open(backup_path, 'w', encoding='utf-8') as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    print(f"백업 생성: {backup_path}")
    
    # 변환된 데이터 저장
    with open(file_path, 'w', encoding='utf-8') as f:
        json.dump(converted_data, f, ensure_ascii=False, indent=2)
    
    return converted_data

def main():
    """메인 변환 함수"""
    print("🔄 설정 파일 변환 시작 (호선_약칭 → 역사코드)")
    print()
    
    # 매핑 정보 로드
    mapping = get_line_abbr_to_code_mapping()
    print("=== 매핑 정보 ===")
    for line_abbr, code in mapping.items():
        print(f"{line_abbr} → {code}")
    print()
    
    # 설정 파일들 변환
    config_dir = Path("config")
    config_files = [
        "facility_counts.json",
        "facility_abbreviations.json"
    ]
    
    for file_name in config_files:
        file_path = config_dir / file_name
        if file_path.exists():
            print(f"=== {file_name} 변환 ===")
            convert_config_file(file_path, mapping)
            print()
        else:
            print(f"⚠️ 파일 없음: {file_path}")
    
    print("✅ 모든 설정 파일 변환 완료!")

if __name__ == "__main__":
    main()