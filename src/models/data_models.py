"""
데이터 모델 정의
"""

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any
from enum import Enum

class IOAttribute(Enum):
    """IO 속성 (읽기/쓰기)"""
    READ = "R"
    WRITE = "W"
    READ_WRITE = "RW"

class IOType(Enum):
    """IO 타입"""
    ANALOG = 1      # 아날로그
    DIGITAL = 2     # 디지털

@dataclass
class IOMetadata:
    """IO 메타데이터 모델"""
    fclts_nm: str              # 시설물명
    fclts_typ: str             # 시설물 유형 코드 (두 자리 문자열: 07, 08, 09 등)
    io_nm: str                 # IO 명
    io_attr: str               # IO 속성 (R/W/RW)
    io_type: int               # IO 타입 (1: 아날로그, 2: 디지털)
    io_value_type: Optional[str] = None    # IO 값 유형
    unit: Optional[str] = None             # 단위
    description: Optional[str] = None       # 설명
    plc_address: Optional[str] = None      # PLC 주소
    station_code: Optional[str] = None     # 역사 코드
    system_id: Optional[str] = None        # 시스템 ID
    additional_info: Optional[Dict[str, Any]] = field(default_factory=dict)

@dataclass
class FacilityType:
    """시설물 유형 모델"""
    code: str          # 시설물 유형 코드 (두 자리 문자열: 07, 08, 09 등)
    name: str          # 시설물 유형명
    description: Optional[str] = None

@dataclass
class StationInfo:
    """역사 정보 모델"""
    line_number: int           # 호선
    station_name: str          # 역사명
    station_abbr: str          # 역사약칭
    station_code: int          # 역사코드
    plc_slave_id: Optional[float] = None   # PLC Slave ID
    facility_uuid: Optional[str] = None    # 시설물 분류 UUID
    additional_attributes: Dict[str, Any] = field(default_factory=dict)

@dataclass
class IOTemplate:
    """IO 템플릿 (시설물 유형별 기본 IO 정의)"""
    facility_type: str         # 시설물 유형 (두 자리 문자열: 07, 08, 09 등)
    io_definitions: List[IOMetadata]  # IO 정의 목록
    
@dataclass
class GenerationConfig:
    """메타데이터 생성 설정"""
    station_codes: List[str]           # 대상 역사 코드들
    facility_types: List[str]          # 대상 시설물 유형들 (두 자리 문자열))
    address_range_start: int = 6000    # PLC 주소 시작 범위
    address_range_end: int = 7000      # PLC 주소 끝 범위
    auto_increment_addresses: bool = True  # 주소 자동 증가
    include_control_ios: bool = True   # 제어용 IO 포함 여부
    output_format: str = "excel"       # 출력 형식 (excel, csv, json)
    
@dataclass
class GenerationResult:
    """생성 결과"""
    success: bool
    generated_count: int
    output_files: List[str]
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)