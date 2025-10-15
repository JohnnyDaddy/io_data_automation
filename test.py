"""
간단한 테스트 및 검증 스크립트
"""

import sys
from pathlib import Path

# 프로젝트 루트를 Python path에 추가
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.core.excel_processor import ExcelProcessor
from src.core.metadata_generator import MetadataGenerator
from src.models.data_models import GenerationConfig
from src.utils.logger import setup_logger

def test_basic_functionality():
    """기본 기능 테스트"""
    logger = setup_logger()
    logger.info("🧪 기본 기능 테스트 시작")
    
    # 1. Excel 파일 존재 확인
    excel_file = "기계설비 자동화 양식 초안.xlsx"
    if not Path(excel_file).exists():
        logger.error(f"테스트용 Excel 파일이 없습니다: {excel_file}")
        return False
    
    # 2. Excel 로드 테스트
    logger.info("Excel 파일 로드 테스트...")
    processor = ExcelProcessor(excel_file)
    if not processor.load_excel():
        logger.error("Excel 파일 로드 실패")
        return False
    logger.info("✅ Excel 파일 로드 성공")
    
    # 3. 데이터 구조 확인
    logger.info("데이터 구조 확인...")
    generator = MetadataGenerator()
    
    # 시설물 유형 로드
    facility_df = processor.get_facility_types_sheet()
    if facility_df is not None and not facility_df.empty:
        generator.load_facility_types(facility_df)
        logger.info(f"✅ 시설물 유형 {len(generator.facility_types)}개 로드")
    else:
        logger.warning("시설물 유형 데이터가 없습니다")
    
    # 역사 정보 로드
    station_df = processor.get_station_metadata_sheet()
    if station_df is not None and not station_df.empty:
        generator.load_stations(station_df)
        logger.info(f"✅ 역사 정보 {len(generator.stations)}개 로드")
    else:
        logger.warning("역사 정보 데이터가 없습니다")
    
    # 4. 템플릿 생성 테스트
    logger.info("IO 템플릿 생성 테스트...")
    facility_sheets = processor.get_facility_io_sheets()
    template_count = 0
    
    for sheet_name, df in facility_sheets.items():
        if not df.empty and 'fclts_typ' in df.columns:
            # 시설물 유형 추출
            facility_types = df['fclts_typ'].dropna().unique()
            for fac_type in facility_types:
                if not pd.isna(fac_type):
                    template = generator.create_io_template(int(fac_type), df)
                    generator.io_templates[int(fac_type)] = template
                    template_count += 1
                    break  # 첫 번째 유형만 처리
    
    logger.info(f"✅ IO 템플릿 {template_count}개 생성")
    
    # 5. 작은 규모 메타데이터 생성 테스트
    if generator.stations and generator.io_templates:
        logger.info("메타데이터 생성 테스트...")
        
        # 첫 번째 역사와 첫 번째 시설물 유형으로 테스트
        test_station = list(generator.stations.keys())[0]
        test_facility = list(generator.io_templates.keys())[0]
        
        config = GenerationConfig(
            station_codes=[test_station],
            facility_types=[test_facility],
            address_range_start=6000,
            address_range_end=7000,
            auto_increment_addresses=True
        )
        
        result = generator.generate_all_metadata(config)
        
        if result.success and result.generated_count > 0:
            logger.info(f"✅ 테스트 메타데이터 {result.generated_count}개 생성 성공")
        else:
            logger.error(f"메타데이터 생성 실패: {result.errors}")
            return False
    
    logger.info("🎉 모든 기본 기능 테스트 통과!")
    return True

def show_data_summary():
    """데이터 요약 정보 출력"""
    logger = setup_logger()
    excel_file = "기계설비 자동화 양식 초안.xlsx"
    
    if not Path(excel_file).exists():
        print("❌ Excel 파일을 찾을 수 없습니다.")
        return
    
    processor = ExcelProcessor(excel_file)
    if not processor.load_excel():
        print("❌ Excel 파일 로드 실패")
        return
    
    print("\n📊 데이터 요약")
    print("=" * 50)
    
    # 시트별 정보
    print(f"총 시트 개수: {len(processor.sheet_names)}")
    print(f"시트 목록: {', '.join(processor.sheet_names[:5])}{'...' if len(processor.sheet_names) > 5 else ''}")
    
    # 시설물 유형
    facility_df = processor.get_facility_types_sheet()
    if facility_df is not None:
        print(f"\n시설물 유형: {len(facility_df)}개")
        print(facility_df[['코드', '유형']].head().to_string(index=False))
    
    # 역사 정보
    station_df = processor.get_station_metadata_sheet()
    if station_df is not None:
        print(f"\n역사 정보: {len(station_df)}개")
        print(station_df[['역사명', '역사약칭', '역사코드']].head().to_string(index=False))
    
    # IO 데이터 통계
    facility_sheets = processor.get_facility_io_sheets()
    total_ios = sum(len(df) for df in facility_sheets.values())
    print(f"\n총 IO 데이터: {total_ios}개")
    print(f"시설물별 IO 시트: {len(facility_sheets)}개")
    
    # 상위 5개 시설물의 IO 개수
    sheet_sizes = [(name, len(df)) for name, df in facility_sheets.items()]
    sheet_sizes.sort(key=lambda x: x[1], reverse=True)
    
    print("\n시설물별 IO 개수 (상위 5개):")
    for name, count in sheet_sizes[:5]:
        print(f"  {name}: {count}개")

def main():
    """메인 함수"""
    print("🧪 지하철 PLC IO 자동화 도구 테스트")
    print("=" * 50)
    
    # 데이터 요약 출력
    show_data_summary()
    
    print("\n")
    
    # 기능 테스트 실행
    if test_basic_functionality():
        print("\n✅ 모든 테스트가 성공적으로 완료되었습니다!")
        print("🚀 GUI 애플리케이션을 사용할 준비가 되었습니다.")
    else:
        print("\n❌ 일부 테스트가 실패했습니다.")
        print("로그를 확인하여 문제를 해결해주세요.")

if __name__ == "__main__":
    # pandas import 추가
    import pandas as pd
    main()