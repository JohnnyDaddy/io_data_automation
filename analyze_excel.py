"""
현재 Excel 파일 분석 스크립트
"""

import sys
from pathlib import Path

# 프로젝트 루트를 Python path에 추가
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.core.excel_processor import ExcelProcessor
from src.utils.logger import setup_logger
import json

def main():
    """Excel 파일 분석 실행"""
    logger = setup_logger("DEBUG")
    
    # Excel 파일 경로
    excel_path = "기계설비 자동화 양식 초안.xlsx"
    
    if not Path(excel_path).exists():
        logger.error(f"Excel 파일을 찾을 수 없습니다: {excel_path}")
        return
    
    logger.info(f"Excel 파일 분석 시작: {excel_path}")
    
    # Excel 파일 로드 및 분석
    processor = ExcelProcessor(excel_path)
    
    if not processor.load_excel():
        logger.error("Excel 파일 로드 실패")
        return
    
    # 구조 분석
    analysis = processor.analyze_structure()
    
    # 결과 출력
    print("\n" + "="*80)
    print("📊 EXCEL 파일 구조 분석 결과")
    print("="*80)
    
    print(f"\n📁 파일: {analysis['file_path']}")
    print(f"📄 시트 개수: {analysis['sheet_count']}")
    print(f"📋 시트 이름: {', '.join(analysis['sheet_names'])}")
    
    print("\n" + "-"*60)
    print("📊 각 시트별 상세 정보")
    print("-"*60)
    
    for i, (sheet_name, sheet_info) in enumerate(analysis['sheets_analysis'].items(), 1):
        print(f"\n{i}. 시트: '{sheet_name}'")
        print(f"   📏 크기: {sheet_info['rows']}행 × {sheet_info['columns']}열")
        print(f"   📝 컬럼: {', '.join(sheet_info['column_names'][:5])}...")  # 처음 5개만
        
        if sheet_info['sample_data']:
            print(f"   🔍 샘플 데이터:")
            for j, row in enumerate(sheet_info['sample_data'][:2], 1):  # 처음 2행만
                row_str = str(row)
                if len(row_str) > 100:
                    row_str = row_str[:100] + "..."
                print(f"      {j}행: {row_str}")
    
    # 분석 결과를 JSON 파일로 저장
    output_dir = Path("output")
    output_dir.mkdir(exist_ok=True)
    
    with open(output_dir / "excel_analysis.json", "w", encoding="utf-8") as f:
        json.dump(analysis, f, ensure_ascii=False, indent=2, default=str)
    
    print(f"\n💾 상세 분석 결과가 '{output_dir / 'excel_analysis.json'}'에 저장되었습니다.")
    
    logger.info("Excel 파일 분석 완료")

if __name__ == "__main__":
    main()