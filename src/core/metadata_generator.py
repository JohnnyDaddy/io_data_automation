"""
메타데이터 생성기 - 핵심 로직
"""

import pandas as pd
from typing import Dict, List, Optional, Tuple
from pathlib import Path
import copy
from loguru import logger

from ..models.data_models import (
    IOMetadata, FacilityType, StationInfo, 
    GenerationConfig, GenerationResult, IOTemplate
)

class MetadataGenerator:
    """IO 메타데이터 자동 생성기"""
    
    def __init__(self):
        self.facility_types: Dict[str, FacilityType] = {}  # 문자열 키로 변경
        self.stations: Dict[str, StationInfo] = {}
        self.io_templates: Dict[str, IOTemplate] = {}  # 문자열 키로 변경
        self.current_address = 6000
    
    @staticmethod
    def format_facility_code(code) -> str:
        """시설물 코드를 두 자리 문자열로 포맷팅"""
        if isinstance(code, str):
            return code.zfill(2)  # 이미 문자열인 경우 0 패딩
        else:
            return f"{int(code):02d}"  # 숫자인 경우 두 자리 문자열로 변환
        
    def load_facility_types(self, df: pd.DataFrame) -> bool:
        """
        시설물 유형 데이터를 로드합니다.
        
        Args:
            df: 시설물유형 시트 DataFrame
            
        Returns:
            성공 여부
        """
        try:
            loaded_codes = []
            for _, row in df.iterrows():
                if pd.notna(row['코드']) and pd.notna(row['유형']):
                    # 시설물 코드를 두 자리 문자열로 포맷팅
                    code_str = self.format_facility_code(row['코드'])
                    facility_type = FacilityType(
                        code=code_str,
                        name=str(row['유형'])
                    )
                    self.facility_types[code_str] = facility_type
                    loaded_codes.append(code_str)
                    
            logger.info(f"시설물 유형 {len(self.facility_types)}개 로드 완료")
            logger.debug(f"로드된 시설물 코드: {sorted(loaded_codes)}")
            
            # 특정 코드들 확인
            missing_codes = []
            target_codes = ['11', '38', '40']
            for code in target_codes:
                if code not in self.facility_types:
                    missing_codes.append(code)
            
            if missing_codes:
                logger.warning(f"누락된 시설물 코드: {missing_codes}")
            else:
                logger.info(f"타겟 코드 {target_codes} 모두 로드됨")
                
            return True
            
        except Exception as e:
            logger.error(f"시설물 유형 로드 실패: {e}")
            return False
    
    def load_stations(self, df: pd.DataFrame) -> bool:
        """
        역사 정보를 로드합니다.
        
        Args:
            df: 역사정보 시트 DataFrame
            
        Returns:
            성공 여부
        """
        try:
            for _, row in df.iterrows():
                if pd.notna(row['역사명']) and pd.notna(row['역사코드']):
                    # H열 값 직접 읽기 (인덱스 7 = H열)
                    h_column_value = None
                    if len(row) > 7 and pd.notna(row.iloc[7]):
                        h_column_value = str(row.iloc[7])
                    
                    station = StationInfo(
                        line_number=int(row['호선']) if pd.notna(row['호선']) else 0,
                        station_name=str(row['역사명']),
                        station_abbr=str(row['역사약칭']) if pd.notna(row['역사약칭']) else "",
                        station_code=int(row['역사코드']),
                        plc_slave_id=float(row['조명 PLC  Slave Id']) if pd.notna(row['조명 PLC  Slave Id']) else None,
                        facility_uuid=h_column_value  # 3번 시트 H열 값
                    )
                    
                    # 추가 속성들을 저장
                    additional = {}
                    for col in df.columns:
                        if col not in ['호선', '역사명', '역사약칭', '역사코드', '조명 PLC  Slave Id', '조명 시설물 분류 UUID']:
                            if pd.notna(row[col]):
                                additional[col] = row[col]
                    station.additional_attributes = additional
                    
                    # 유니크한 키 생성: 호선_약칭 (예: 1_SM, 2_SM)
                    station_key = f"{station.line_number}_{station.station_abbr}"
                    self.stations[station_key] = station
                    
            logger.info(f"역사 정보 {len(self.stations)}개 로드 완료")
            return True
            
        except Exception as e:
            logger.error(f"역사 정보 로드 실패: {e}")
            return False
    
    def create_io_template(self, facility_type: str, df: pd.DataFrame) -> IOTemplate:
        """
        시설물 유형별 IO 템플릿을 생성합니다.
        
        Args:
            facility_type: 시설물 유형 코드 (두 자리 문자열)
            df: 해당 시설물의 IO 정의 DataFrame
            
        Returns:
            IOTemplate 객체
        """
        io_definitions = []
        
        for _, row in df.iterrows():
            if pd.notna(row['io_nm']):  # IO 이름이 있는 경우만
                # fclts_typ을 두 자리 문자열로 포맷팅
                fclts_typ = self.format_facility_code(row['fclts_typ']) if pd.notna(row['fclts_typ']) else facility_type
                
                io_meta = IOMetadata(
                    fclts_nm=str(row['fclts_nm']) if pd.notna(row['fclts_nm']) else "",
                    fclts_typ=fclts_typ,
                    io_nm=str(row['io_nm']),
                    io_attr=str(row['io_attr']) if pd.notna(row['io_attr']) else "R",
                    io_type=int(row['io_type']) if pd.notna(row['io_type']) else 2,
                    io_value_type=str(row['io_value_type']) if pd.notna(row['io_value_type']) else None,
                    unit=str(row['unit']) if 'unit' in row and pd.notna(row['unit']) else None,
                    description=str(row['description']) if 'description' in row and pd.notna(row['description']) else None
                )
                io_definitions.append(io_meta)
        
        return IOTemplate(
            facility_type=facility_type,
            io_definitions=io_definitions
        )
    
    def generate_plc_address(self, io_type: int, io_attr: str) -> str:
        """
        PLC 주소를 자동 생성합니다.
        
        Args:
            io_type: IO 타입 (1: 아날로그, 2: 디지털)
            io_attr: IO 속성 (R/W/RW)
            
        Returns:
            생성된 PLC 주소
        """
        # 간단한 주소 생성 로직 (실제로는 더 복잡한 규칙이 있을 수 있음)
        if io_type == 1:  # 아날로그
            prefix = "MW" if "W" in io_attr else "MW"
        else:  # 디지털
            prefix = "M" if "W" in io_attr else "M"
        
        address = f"{prefix}{self.current_address}"
        self.current_address += 2  # 2씩 증가
        
        return address
    
    def generate_metadata_for_station(
        self, 
        station_code: str, 
        facility_types: List[int],
        config: GenerationConfig
    ) -> List[IOMetadata]:
        """
        특정 역사의 메타데이터를 생성합니다.
        
        Args:
            station_code: 역사 코드
            facility_types: 생성할 시설물 유형 목록
            config: 생성 설정
            
        Returns:
            생성된 IO 메타데이터 목록
        """
        generated_ios = []
        station = self.stations.get(station_code)
        
        if not station:
            logger.warning(f"역사 정보를 찾을 수 없습니다: {station_code}")
            return generated_ios
        
        logger.info(f"{station.station_name}({station_code}) 메타데이터 생성 시작")
        
        for fac_type in facility_types:
            if fac_type in self.io_templates:
                template = self.io_templates[fac_type]
                
                for io_def in template.io_definitions:
                    # IO 메타데이터 복사 및 역사별 정보 추가
                    new_io = copy.deepcopy(io_def)
                    new_io.station_code = station_code
                    
                    # PLC 주소 자동 생성
                    if config.auto_increment_addresses:
                        new_io.plc_address = self.generate_plc_address(
                            new_io.io_type, 
                            new_io.io_attr
                        )
                    
                    # 시설물명에 역사 정보 추가
                    if new_io.fclts_nm and not station_code in new_io.fclts_nm:
                        new_io.fclts_nm = f"{station_code}_{new_io.fclts_nm}"
                    
                    generated_ios.append(new_io)
        
        logger.info(f"{station.station_name} 메타데이터 {len(generated_ios)}개 생성 완료")
        return generated_ios
    
    def generate_metadata_for_station_with_counts(
        self, 
        station_code: str, 
        facility_types: List[int],
        config: GenerationConfig,
        facility_counts: Dict[int, int] = None
    ) -> List[IOMetadata]:
        """
        특정 역사의 메타데이터를 사용자 지정 개수로 생성합니다.
        
        Args:
            station_code: 역사 코드
            facility_types: 생성할 시설물 유형 목록
            config: 생성 설정
            facility_counts: 시설물별 개수 {facility_type: count}
            
        Returns:
            생성된 IO 메타데이터 목록
        """
        if facility_counts is None:
            facility_counts = {}
            
        generated_ios = []
        station = self.stations.get(station_code)
        
        if not station:
            logger.warning(f"역사 정보를 찾을 수 없습니다: {station_code}")
            return generated_ios
        
        logger.info(f"{station.station_name}({station_code}) 메타데이터 생성 시작 (개수 제한 적용)")
        
        for fac_type in facility_types:
            if fac_type in self.io_templates:
                template = self.io_templates[fac_type]
                
                # 해당 시설물의 생성 개수 결정
                target_count = facility_counts.get(fac_type, 1)  # 기본값 1개
                logger.info(f"  시설물 유형 {fac_type}: {target_count}개 생성 예정")
                
                generated_count = 0
                for io_def in template.io_definitions:
                    if generated_count >= target_count:
                        break  # 지정된 개수에 도달하면 중단
                        
                    # IO 메타데이터 복사 및 역사별 정보 추가 (기존 구조 사용)
                    new_io = copy.deepcopy(io_def)
                    new_io.station_code = station_code
                    
                    # PLC 주소 자동 생성
                    if config.auto_increment_addresses:
                        new_io.plc_address = self.generate_plc_address(
                            new_io.io_type, 
                            new_io.io_attr
                        )
                    
                    # 시설물명에 역사 정보 추가
                    if new_io.fclts_nm and not station_code in new_io.fclts_nm:
                        new_io.fclts_nm = f"{station_code}_{new_io.fclts_nm}_{generated_count+1:02d}"
                    
                    generated_ios.append(new_io)
                    generated_count += 1
        
        logger.info(f"{station.station_name} 메타데이터 {len(generated_ios)}개 생성 완료")
        return generated_ios
    
    def generate_all_metadata(self, config: GenerationConfig) -> GenerationResult:
        """
        전체 메타데이터를 생성합니다.
        
        Args:
            config: 생성 설정
            
        Returns:
            생성 결과
        """
        all_metadata = []
        errors = []
        warnings = []
        
        # 주소 시작점 설정
        self.current_address = config.address_range_start
        
        for station_code in config.station_codes:
            try:
                station_metadata = self.generate_metadata_for_station(
                    station_code, 
                    config.facility_types,
                    config
                )
                all_metadata.extend(station_metadata)
                
            except Exception as e:
                error_msg = f"역사 {station_code} 메타데이터 생성 실패: {e}"
                errors.append(error_msg)
                logger.error(error_msg)
        
        return GenerationResult(
            success=len(errors) == 0,
            generated_count=len(all_metadata),
            output_files=[],  # 실제 파일 저장 시 업데이트
            errors=errors,
            warnings=warnings
        )
    
    def export_to_excel(
        self, 
        metadata_list: List[IOMetadata], 
        output_path: str,
        template_path: Optional[str] = None
    ) -> bool:
        """
        메타데이터를 Excel 파일로 내보냅니다.
        
        Args:
            metadata_list: 내보낼 메타데이터 목록
            output_path: 출력 파일 경로
            template_path: 기존 템플릿 파일 경로 (선택사항)
            
        Returns:
            성공 여부
        """
        try:
            # 메타데이터를 DataFrame으로 변환
            data = []
            for io in metadata_list:
                data.append({
                    'fclts_nm': io.fclts_nm,
                    'fclts_typ': io.fclts_typ,
                    'io_nm': io.io_nm,
                    'io_attr': io.io_attr,
                    'io_type': io.io_type,
                    'io_value_type': io.io_value_type,
                    'unit': io.unit,
                    'description': io.description,
                    'plc_address': io.plc_address,
                    'station_code': io.station_code,
                    'system_id': io.system_id
                })
            
            df = pd.DataFrame(data)
            
            # Excel 파일로 저장
            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                df.to_excel(writer, sheet_name='Generated_IO_Metadata', index=False)
            
            logger.info(f"Excel 파일 생성 완료: {output_path}")
            return True
            
        except Exception as e:
            logger.error(f"Excel 파일 생성 실패: {e}")
            return False