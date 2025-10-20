"""
애플리케이션 전역 상수 정의
"""

from pathlib import Path

# 파일 경로 관련 상수
class FilePaths:
    """파일 경로 상수"""
    DEFAULT_OUTPUT_DIR = "output"
    CONFIG_DIR = "config"
    
    # 설정 파일들
    FACILITY_COUNTS = "facility_counts.json"
    FACILITY_ABBREVIATIONS = "facility_abbreviations.json"
    VENTILATION_STRUCTURES = "ventilation_structures.json"
    
    # Excel 파일 우선순위
    PREFERRED_EXCEL_FILES = [
        "기준정보.xlsx",
        "IO_Template_v5.7.xlsx", 
        "template.xlsx"
    ]

# UI 관련 상수
class UIConstants:
    """UI 관련 상수"""
    WINDOW_TITLE = "지하철 PLC IO 메타데이터 자동화 도구 v1.0"
    WINDOW_SIZE = "900x750"
    MAIN_TITLE = "🚇 지하철 PLC IO 메타데이터 자동화 도구"
    
    # 버튼 텍스트
    ANALYZE_BUTTON = "📊 Excel 분석"
    CONFIG_BUTTON = "⚙️ 시설물 설정"
    GENERATE_BUTTON = "🔄 메타데이터 생성"
    EXPORT_BUTTON = "📤 시설물 정보 내보내기"
    RESET_BUTTON = "🗑️ 초기화"
    
    # 상태 메시지
    STATUS_READY = "준비"
    STATUS_ANALYZING = "Excel 파일 분석 중..."
    STATUS_GENERATING = "메타데이터 생성 중..."
    STATUS_EXPORTING = "결과 내보내기 중..."

# Excel 시트 관련 상수
class ExcelSheets:
    """Excel 시트 이름 상수"""
    FACILITY_TYPES = "시설물유형"
    STATION_INFO = "역사정보"
    
    # 필수 시트 목록
    REQUIRED_SHEETS = [FACILITY_TYPES, STATION_INFO]

# 시설물 관련 상수
class FacilityConstants:
    """시설물 관련 상수"""
    # 특별 처리가 필요한 시설물 타입
    MODEM_TYPE = "50"
    AIR_CLEANER_TYPE = "24"
    
    # 모뎀 시설물 타입
    MODEM_TYPES = [
        {"type": "EQUIP", "name": "기계설비 LTE-R 모뎀"},
        {"type": "LIGHT", "name": "조명제어반 LTE-R 모뎀"}
    ]
    
    # 데이터 수집 방법
    DEFAULT_DATA_COLLECTION = "G304"
    MODEM_DATA_COLLECTION = "G305"
    
    # 기본 좌표 (부산역)
    DEFAULT_LATITUDE = 35.1144942
    DEFAULT_LONGITUDE = 129.039334

# 로그 메시지 상수
class LogMessages:
    """로그 메시지 상수"""
    EXCEL_ANALYSIS_START = "📊 Excel 파일 분석 시작..."
    EXCEL_ANALYSIS_COMPLETE = "✅ 분석 완료: 시설물 유형 {}개, 역사 {}개"
    METADATA_GENERATION_START = "🔄 메타데이터 생성 시작: 역사 {}개, 시설물 {}개"
    EXPORT_START = "📤 시설물 일괄등록 파일 생성 시작..."
    
    # 에러 메시지
    ERROR_NO_EXCEL = "먼저 Excel 파일을 선택해주세요."
    ERROR_NO_STATIONS = "생성할 역사를 선택해주세요."
    ERROR_NO_FACILITIES = "생성할 시설물 유형을 선택해주세요."
    ERROR_NO_CONFIG = "시설물 설정이 필요합니다. '⚙️ 시설물 설정' 버튼을 먼저 클릭하여 설정을 완료하세요."