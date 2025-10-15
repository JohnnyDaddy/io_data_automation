"""
시설물 결과 파일 분석 스크립트
facility_result_sample.xlsx 파일의 구조를 분석합니다.
"""

import sys
from pathlib import Path
import pandas as pd

# 프로젝트 루트를 Python path에 추가
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.core.excel_processor import ExcelProcessor
from src.utils.logger import setup_logger

def analyze_facility_result_sample():
    """시설물 결과 샘플 파일 분석"""
    logger = setup_logger()
    
    sample_file = "facility_result_sample.xlsx"
    
    if not Path(sample_file).exists():
        logger.error(f"샘플 파일을 찾을 수 없습니다: {sample_file}")
        return
    
    logger.info(f"시설물 결과 샘플 파일 분석 시작: {sample_file}")
    
    # Excel 파일 로드
    processor = ExcelProcessor(sample_file)
    if not processor.load_excel():
        logger.error("샘플 파일 로드 실패")
        return
    
    print("\n" + "="*80)
    print("📊 시설물 결과 샘플 파일 구조 분석")
    print("="*80)
    
    # 시트 정보
    print(f"시트 개수: {len(processor.sheet_names)}")
    print(f"시트 이름: {', '.join(processor.sheet_names)}")
    
    # 첫 번째 시트 상세 분석
    first_sheet = processor.sheet_names[0]
    df = processor.get_sheet_data(first_sheet)
    
    print(f"\n📋 '{first_sheet}' 시트 상세 정보:")
    print(f"크기: {df.shape[0]}행 × {df.shape[1]}열")
    
    # 컬럼 정보
    print(f"\n📝 컬럼 정보:")
    for i, col in enumerate(df.columns):
        col_letter = chr(ord('A') + i)  # A, B, C, ... 형태로 표시
        print(f"  {col_letter}열: {col}")
    
    # 처음 10행의 데이터 확인
    print(f"\n🔍 데이터 미리보기 (처음 10행):")
    for idx in range(min(10, len(df))):
        row_data = df.iloc[idx]
        print(f"\n{idx+1}행:")
        for i, (col, val) in enumerate(row_data.items()):
            col_letter = chr(ord('A') + i)
            if pd.notna(val) and str(val).strip():  # 값이 있는 경우만 출력
                print(f"  {col_letter}열({col}): {val}")
    
    # 헤더 행 확인 (보통 4행까지가 헤더)
    print(f"\n📋 헤더 구조 (1-4행):")
    for row_idx in range(min(4, len(df))):
        print(f"\n{row_idx+1}행:")
        row_data = df.iloc[row_idx]
        for i, val in enumerate(row_data):
            col_letter = chr(ord('A') + i)
            if pd.notna(val) and str(val).strip():
                print(f"  {col_letter}열: {val}")

def main():
    analyze_facility_result_sample()

if __name__ == "__main__":
    main()