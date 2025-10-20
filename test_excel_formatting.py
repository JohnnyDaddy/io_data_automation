"""
Excel 2행 병합 및 가운데 정렬 테스트 스크립트
"""

import sys
from pathlib import Path

# src 모듈을 임포트하기 위한 경로 추가
sys.path.append(str(Path(__file__).parent / "src"))

from src.core.facility_metadata_generator import FacilityMetadataGenerator, FacilityInstance

def test_excel_formatting():
    """Excel 형식 테스트"""
    print("Excel 2행 병합 및 가운데 정렬 테스트 시작...")
    
    # 테스트용 시설물 인스턴스 생성
    test_instances = [
        FacilityInstance(
            facility_classification_id="TEST_001",
            facility_id="TEST_FACILITY_001",
            facility_name="테스트 시설물 1",
            facility_type="99",
            facility_subtype="테스트용",
            data_collection_method="자동",
            installation_date="2025-01-01",
            installation_place="테스트 장소 1",
            installation_address="테스트 주소 1",
            latitude=37.5665,
            longitude=126.9780,
            facility_status="정상",
            line_info="1호선",
            station_id="1_STATION_TEST",
            station_latitude=37.5665,
            station_longitude=126.9780,
            sub_facilities="",
            sub_facility_count=0,
            sort_order=1
        )
    ]
    
    # 메타데이터 생성기 인스턴스 생성
    generator = FacilityMetadataGenerator()
    
    # 테스트 파일 경로
    test_output_path = "output/test_excel_formatting.xlsx"
    
    # Excel 파일 생성
    success = generator.export_to_excel(test_instances, test_output_path)
    
    if success:
        print(f"✅ 테스트 Excel 파일 생성 완료: {test_output_path}")
        print("📝 확인사항:")
        print("   - 2행 B~AC열이 병합되어 있는지 확인")
        print("   - 2행 내용이 가운데 정렬되어 있는지 확인")
    else:
        print("❌ 테스트 Excel 파일 생성 실패")

if __name__ == "__main__":
    test_excel_formatting()