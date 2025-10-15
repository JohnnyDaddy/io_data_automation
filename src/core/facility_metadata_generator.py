"""
시설물 메타데이터 생성기 - 새로운 복합 형식
facility_result_sample.xlsx 형식에 맞는 시설물 메타데이터 생성
"""

import pandas as pd
from pathlib import Path
from typing import Dict, List, Optional, Tuple
from datetime import datetime
from dataclasses import dataclass
from loguru import logger

from ..models.data_models import StationInfo, FacilityType

@dataclass
class FacilityInstance:
    """개별 시설물 인스턴스"""
    facility_classification_id: str  # B열: 시설물분류 ID
    facility_id: str                 # C열: 시설물 ID  
    facility_name: str               # D열: 시설물명
    facility_type: str               # E열: 시설물타입 (문자열로 유지)
    facility_subtype: str = ""       # F열: 시설물 타입 세부사항
    data_collection_method: str = "G304"  # G열: 데이터 수집 방법
    installation_date: str = ""      # H열: 설치일자 YYYYMMDD
    installation_place: str = ""     # I열: 설치장소
    installation_address: str = ""   # J열: 설치주소
    latitude: float = 35.1144942     # K열: 위도 (부산역 좌표)
    longitude: float = 129.039334    # L열: 경도 (부산역 좌표)
    facility_status: int = 1         # M열: 시설물상태
    reason: str = ""                 # N열: 사유
    cctv_ip: str = ""               # O열: CCTV IP
    cctv_port: str = ""             # P열: CCTV Port
    cctv_login_id: str = ""         # Q열: CCTV Login ID
    cctv_login_pw: str = ""         # R열: CCTV Login PW
    auth_type: str = ""             # S열: Auth Type
    stream_url: str = ""            # T열: Stream URL
    line_info: str = ""             # U열: 호선 (예: 1호선)
    station_id: str = ""            # V열: 역사ID (예: 1_STATION_NP)
    station_latitude: int = 0       # W열: 역사시설물 위도
    station_longitude: int = 0      # X열: 역사시설물 경도
    sub_facilities: str = ""        # Y열: 부속시설물 이름 (콤마 구분)
    sub_facility_count: int = 0     # Z열: 부속시설물 개수
    sort_order: int = 0             # AA열: 정렬 순서
    cctv_id_1: str = ""            # AB열: CCTV ID_1
    cctv_id_2: str = ""            # AC열: CCTV ID_2

class FacilityMetadataGenerator:
    """시설물 메타데이터 생성기 (새 복합 형식)"""
    
    def __init__(self):
        self.output_dir = Path("output")
        self.output_dir.mkdir(exist_ok=True)
        # 시설물 유형별 약칭 매핑 (사용자에게 케이스별로 물어볼 예정)
        self.facility_abbreviations = {
            # 기본값들 (추후 사용자 입력으로 확장)
            25: "AIR_CLEANER",    # 공기청정기 (샘플에서 확인됨)
            # 나머지는 사용자에게 물어보며 추가
        }
        # 시설물 유형 정보 (원본 시설물명 참조용)
        self.facility_types = {}
        
        # 부속시설물이 있는 시설물 유형들
        self.facilities_with_sub_equipment = {"15", "19", "21", "23"}  # 물탱크, 역사배수조, 본선배수조, 연결통로배수조
        
        self.current_date = datetime.now().strftime("%Y%m%d")
        
    def get_facility_abbreviation(self, facility_type: int, facility_name: str) -> str:
        """
        시설물 유형에 대한 약칭을 반환합니다.
        없으면 사용자에게 입력을 요청합니다.
        
        Args:
            facility_type: 시설물 유형 코드
            facility_name: 시설물 이름
            
        Returns:
            시설물 약칭
        """
        if facility_type in self.facility_abbreviations:
            return self.facility_abbreviations[facility_type]
        
        # 사용자 입력 요청 (실제로는 GUI에서 처리)
        logger.warning(f"시설물 유형 {facility_type}({facility_name})의 약칭이 정의되지 않았습니다.")
        
        # 기본값으로 시설물 이름을 영문으로 변환 (임시)
        default_abbr = self._convert_to_english_abbr(facility_name)
        self.facility_abbreviations[facility_type] = default_abbr
        
        return default_abbr
    
    def _convert_to_english_abbr(self, korean_name: str) -> str:
        """한글 시설물명을 영문 약칭으로 변환 (임시 로직)"""
        name_mapping = {
            "공기청정기": "AIR_CLEANER",
            "화재감지기": "FIRE_DETECTOR", 
            "승강기": "ELEVATOR",
            "엘리베이터": "ELEVATOR",
            "물탱크": "WATER_TANK",
            "급수탱크": "WATER_TANK",
            "배수조": "DRAINAGE",
            "역사배수조": "STATION_DRAINAGE",
            "본선배수조": "MAIN_DRAINAGE",
            "연결통로배수조": "PASSAGE_DRAINAGE",
            "환기": "VENTILATION",
            "공조기": "AHU",
            "급기": "SUPPLY_AIR",
            "배기": "EXHAUST_AIR",
            "차수판": "WATER_BARRIER",
            "PSD": "PSD"
        }
        
        for korean, english in name_mapping.items():
            if korean in korean_name:
                return english
        
        return "FACILITY"  # 기본값
    
    def generate_facility_id(
        self, 
        station: StationInfo, 
        facility_type: str,  # 문자열로 변경
        facility_name: str,
        sequence: int,
        target_count: int = 1,  # 총 개수 추가
        up_down: str = "", 
        left_right: str = "", 
        major_seq: int = 0, 
        minor_seq: int = 0,
        area_code: str = "", 
        air_type: str = "",
        modem_type: str = ""
    ) -> str:
        """
        시설물 ID를 생성합니다 (동적 규칙 적용).
        
        Args:
            station: 역사 정보
            facility_type: 시설물 유형
            facility_name: 시설물 이름  
            sequence: 시설물 순번
            target_count: 해당 시설물 유형의 총 개수
            up_down: 상하선 구분 (UP/DOWN/DN)
            left_right: 좌우 구분 (L/R)
            major_seq: PSD 대순번
            minor_seq: PSD 소순번
            area_code: 환기실 구분 (A~E)
            air_type: 공기 종류 (ELEC 등)
            modem_type: 모뎀 종류 (EQUIP/LIGHT)
            
        Returns:
            생성된 시설물 ID
        """
        # 동적 ID 생성 규칙 적용 (1개면 순번 없이, 2개 이상이면 2번째부터 순번 추가)
        if facility_type == "11":  # FIRE / FIRE_{시설물순번}
            if target_count == 1 or sequence == 1:
                facility_id = "FIRE"
            else:
                facility_id = f"FIRE_{sequence}"
        elif facility_type == "12":  # EL / EL_{시설물순번}
            if target_count == 1 or sequence == 1:
                facility_id = "EL"
            else:
                facility_id = f"EL_{sequence}"
        elif facility_type == "13":  # ES / ES_{시설물순번}
            if target_count == 1 or sequence == 1:
                facility_id = "ES"
            else:
                facility_id = f"ES_{sequence}"
        elif facility_type == "17":  # TANK_SEWAGE / TANK_SEWAGE{시설물순번}
            if target_count == 1 or sequence == 1:
                facility_id = "TANK_SEWAGE"
            else:
                facility_id = f"TANK_SEWAGE{sequence}"
        elif facility_type == "19":  # STATION_TANK_DRAIN / STATION_TANK_DRAIN{시설물순번}
            if target_count == 1 or sequence == 1:
                facility_id = "STATION_TANK_DRAIN"
            else:
                facility_id = f"STATION_TANK_DRAIN{sequence}"
        elif facility_type == "21":  # MAIN_TANK_DRAIN / MAIN_TANK_DRAIN{시설물순번}
            if target_count == 1 or sequence == 1:
                facility_id = "MAIN_TANK_DRAIN"
            else:
                facility_id = f"MAIN_TANK_DRAIN{sequence}"
        elif facility_type == "23":  # CONN_TANK_DRAIN / CONN_TANK_DRAIN{시설물순번}
            if target_count == 1 or sequence == 1:
                facility_id = "CONN_TANK_DRAIN"
            else:
                facility_id = f"CONN_TANK_DRAIN{sequence}"
        elif facility_type == "24":  # AIR_CLEANER_{UP/DOWN} / AIR_CLEANER_{UP/DOWN}_{시설물순번}
            if target_count == 1 or sequence == 1:
                facility_id = f"AIR_CLEANER_{up_down}"
            else:
                facility_id = f"AIR_CLEANER_{up_down}_{sequence}"
        elif facility_type == "25":  # AIR_SENSOR_{UP/DOWN} / AIR_SENSOR_{UP/DOWN}_{시설물순번}
            if target_count == 1 or sequence == 1:
                facility_id = f"AIR_SENSOR_{up_down}"
            else:
                facility_id = f"AIR_SENSOR_{up_down}_{sequence}"
        elif facility_type == "32":  # PSD_UP_RAIL_DOOR_{L/R}
            facility_id = f"PSD_UP_RAIL_DOOR_{left_right}"
        elif facility_type == "33":  # PSD_DOWN_RAIL_DOOR_{L/R}
            facility_id = f"PSD_DOWN_RAIL_DOOR_{left_right}"
        elif facility_type == "34":  # PSD_UP_{대순번}_{소순번}
            facility_id = f"PSD_UP_{major_seq}_{minor_seq}"
        elif facility_type == "35":  # PSD_DOWN_{대순번}_{소순번}
            facility_id = f"PSD_DOWN_{major_seq}_{minor_seq}"
        elif facility_type == "38":  # VENT_{A~E}_{영역}_AIR
            facility_id = f"VENT_{area_code}_{air_type}_AIR"
        elif facility_type == "39":  # VENT_{A~E}_{영역}_EXH
            facility_id = f"VENT_{area_code}_{air_type}_EXH"
        elif facility_type == "40":  # VENT_ML_{UP/DN}_AIR1_BRZ1
            facility_id = f"VENT_ML_{up_down}_AIR1_BRZ1"
        elif facility_type == "49":  # SHUTTER_CONTROLLER / SHUTTER_CONTROLLER{시설물순번}
            if target_count == 1 or sequence == 1:
                facility_id = "SHUTTER_CONTROLLER"
            else:
                facility_id = f"SHUTTER_CONTROLLER{sequence}"
        elif facility_type == "50":  # {EQUIP/LIGHT}_MODEM / {EQUIP/LIGHT}_MODEM{시설물순번}
            if target_count == 1 or sequence == 1:
                facility_id = f"{modem_type}_MODEM"
            else:
                facility_id = f"{modem_type}_MODEM{sequence}"
        elif facility_type == "51":  # FLOOD_BARRIER_01 / FLOOD_BARRIER_{시설물순번}
            if target_count == 1 or sequence == 1:
                facility_id = "FLOOD_BARRIER_01"
            else:
                facility_id = f"FLOOD_BARRIER_{sequence:02d}"
        else:
            # 기본 약칭 사용 (단순 형식)
            abbr = self.get_facility_abbreviation(facility_type, facility_name)
            facility_id = abbr
        
        # 최종 ID 형식: {호선}_{역사약칭}_{시설물ID}
        return f"{station.line_number}_{station.station_abbr}_{facility_id}"
    
    def get_sub_facilities_info(self, facility_type: str, facility_count: int = 0) -> Tuple[str, int]:
        """
        부속시설물 정보를 반환합니다.
        
        Args:
            facility_type: 시설물 유형
            facility_count: 사용자가 입력한 부속시설물 개수
            
        Returns:
            (부속시설물 이름들, 부속시설물 개수)
        """
        if facility_type not in self.facilities_with_sub_equipment:
            return "", 0
        
        if facility_count == 0:
            return "", 0
        
        # 시설물 유형별 부속시설물 이름 패턴 (문자열 키)
        sub_facility_patterns = {
            "15": "급수펌프",      # 물탱크
            "19": "배수펌프",      # 역사배수조  
            "21": "배수펌프",      # 본선배수조
            "23": "배수펌프"       # 연결통로배수조
        }
        
        pattern = sub_facility_patterns.get(facility_type, "펌프")
        
        # 부속시설물 이름 생성 (예: "배수펌프#1,배수펌프#2")
        sub_names = []
        for i in range(1, facility_count + 1):
            sub_names.append(f"{pattern}#{i}")
        
        return ",".join(sub_names), facility_count
    
    def generate_facility_instances(
        self, 
        station: StationInfo,
        facility_types: List[str],  # 문자열 리스트로 변경
        facility_data: Dict[str, List],  # 문자열 키로 변경
        sub_facility_counts: Dict[str, int] = None,  # 문자열 키로 변경
        facility_counts: Dict[str, int] = None  # 문자열 키로 변경
    ) -> List[FacilityInstance]:
        """
        특정 역사의 시설물 인스턴스들을 생성합니다.
        
        Args:
            station: 역사 정보
            facility_types: 생성할 시설물 유형 목록
            facility_data: 시설물 유형별 원본 데이터
            sub_facility_counts: 부속시설물 개수 정보
            facility_counts: 사용자가 설정한 시설물 개수 정보
            
        Returns:
            생성된 시설물 인스턴스 목록
        """
        if sub_facility_counts is None:
            sub_facility_counts = {}
        if facility_counts is None:
            facility_counts = {}
        
        instances = []
        
        for facility_type in facility_types:
            # 사용자가 설정한 개수 가져오기
            target_count = facility_counts.get(facility_type, 1)  # 기본값 1개
            
            # 원본 시설물유형 시트의 B열값(시설물명) 사용
            if facility_type in self.facility_types:
                base_fclts_nm = self.facility_types[facility_type].name
            else:
                # 시설물 유형 정보가 없으면 기본값 사용
                base_fclts_nm = f'시설물_{facility_type}'
            
            # 사용자가 설정한 개수만큼 인스턴스 생성
            for sequence in range(1, target_count + 1):
                
                # 시설물명 생성 (일련번호 규칙: 1개면 그대로, 2개 이상이면 1번째부터 번호 추가)
                if target_count == 1:
                    fclts_nm = base_fclts_nm
                else:
                    fclts_nm = f"{base_fclts_nm}{sequence}"
                
                # 부속시설물 정보
                sub_facility_count = sub_facility_counts.get(facility_type, 0)
                sub_facilities, sub_count = self.get_sub_facilities_info(facility_type, sub_facility_count)
                
                instance = FacilityInstance(
                    facility_classification_id=station.facility_uuid or "",  # B열: 3번시트 H열값
                    facility_id=self.generate_facility_id(station, facility_type, fclts_nm, sequence, target_count),
                    facility_name=fclts_nm,
                    facility_type=facility_type,  # E열: 숫자 그대로 (24, 11 등)
                    installation_date=self.current_date,
                    installation_place=f"{station.station_name}역",
                    installation_address=f"{station.station_name}역",
                    line_info=f"{station.line_number}호선",
                    station_id=f"{station.line_number}_STATION_{station.station_abbr}",
                    sub_facilities=sub_facilities,
                    sub_facility_count=sub_count,
                    sort_order=0  # 기본값
                )
                
                instances.append(instance)
        
        return instances
    
    def export_to_excel(
        self, 
        instances: List[FacilityInstance],
        output_path: str,
        template_path: Optional[str] = None
    ) -> bool:
        """
        시설물 인스턴스들을 facility_result_sample.xlsx 형식으로 내보냅니다.
        
        Args:
            instances: 시설물 인스턴스 목록
            output_path: 출력 파일 경로
            template_path: 템플릿 파일 경로 (기본: facility_result_sample.xlsx)
            
        Returns:
            성공 여부
        """
        try:
            if not template_path:
                template_path = "facility_result_sample.xlsx"
            
            # 템플릿 파일 로드
            template_df = pd.read_excel(template_path, header=None)
            
            # 새로운 데이터프레임 생성 (헤더 4행 + 데이터)
            total_rows = 4 + len(instances)
            result_df = pd.DataFrame(index=range(total_rows), columns=range(29))  # A~AC열 (29개)
            
            # 1-4행은 템플릿에서 복사 (원본과 동일)
            for row_idx in range(4):
                if row_idx < len(template_df):
                    for col_idx in range(min(29, len(template_df.columns))):
                        result_df.iloc[row_idx, col_idx] = template_df.iloc[row_idx, col_idx]
            
            # 5행부터 시설물 데이터 입력
            for idx, instance in enumerate(instances):
                row_idx = 4 + idx  # 5행부터 시작
                
                # A열: 공백 (0열)
                result_df.iloc[row_idx, 0] = ""
                
                # B열: 시설물분류 ID (1열)
                result_df.iloc[row_idx, 1] = instance.facility_classification_id
                
                # C열: 시설물 ID (2열)
                result_df.iloc[row_idx, 2] = instance.facility_id
                
                # D열: 시설물명 (3열)
                result_df.iloc[row_idx, 3] = instance.facility_name
                
                # E열: 시설물타입 (4열) - 문자열로 저장 (두 자리 형식 유지)
                result_df.iloc[row_idx, 4] = instance.facility_type
                
                # F열: 시설물 타입 세부사항 (5열) - 공백
                result_df.iloc[row_idx, 5] = instance.facility_subtype
                
                # G열: 데이터 수집 방법 (6열)
                result_df.iloc[row_idx, 6] = instance.data_collection_method
                
                # H열: 설치일자 (7열)
                result_df.iloc[row_idx, 7] = instance.installation_date
                
                # I열: 설치장소 (8열)
                result_df.iloc[row_idx, 8] = instance.installation_place
                
                # J열: 설치주소 (9열)
                result_df.iloc[row_idx, 9] = instance.installation_address
                
                # K열: 위도 (10열)
                result_df.iloc[row_idx, 10] = instance.latitude
                
                # L열: 경도 (11열)
                result_df.iloc[row_idx, 11] = instance.longitude
                
                # M열: 시설물상태 (12열)
                result_df.iloc[row_idx, 12] = instance.facility_status
                
                # N~T열: CCTV 관련 (13~19열) - 공백
                for col in range(13, 20):
                    result_df.iloc[row_idx, col] = ""
                
                # U열: 호선 (20열)
                result_df.iloc[row_idx, 20] = instance.line_info
                
                # V열: 역사ID (21열)
                result_df.iloc[row_idx, 21] = instance.station_id
                
                # W열: 역사시설물 위도 (22열)
                result_df.iloc[row_idx, 22] = instance.station_latitude
                
                # X열: 역사시설물 경도 (23열)
                result_df.iloc[row_idx, 23] = instance.station_longitude
                
                # Y열: 부속시설물 이름 (24열)
                result_df.iloc[row_idx, 24] = instance.sub_facilities
                
                # Z열: 부속시설물 개수 (25열)
                result_df.iloc[row_idx, 25] = instance.sub_facility_count
                
                # AA열: 정렬 순서 (26열)
                result_df.iloc[row_idx, 26] = instance.sort_order
                
                # AB~AC열: CCTV ID (27~28열) - 공백
                result_df.iloc[row_idx, 27] = ""
                result_df.iloc[row_idx, 28] = ""
            
            # Excel 파일로 저장 (openpyxl 사용하여 형식 제어)
            from openpyxl import Workbook
            from openpyxl.utils.dataframe import dataframe_to_rows
            
            wb = Workbook()
            ws = wb.active
            
            # 데이터프레임을 엑셀로 변환
            for r_idx, row in enumerate(dataframe_to_rows(result_df, index=False, header=False), 1):
                for c_idx, value in enumerate(row, 1):
                    cell = ws.cell(row=r_idx, column=c_idx, value=value)
                    
                    # E열(시설물타입)은 문자열로 명시적 설정
                    if c_idx == 5 and r_idx > 4:  # E열(5번째 컬럼), 데이터 행만
                        if value is not None:
                            cell.value = str(value)  # 문자열로 강제 설정
                            cell.number_format = '@'  # 텍스트 형식으로 설정
            
            wb.save(output_path)
            
            logger.info(f"시설물 메타데이터 파일 생성 완료: {output_path}")
            logger.info(f"총 {len(instances)}개 시설물 포함")
            
            return True
            
        except Exception as e:
            logger.error(f"시설물 메타데이터 파일 생성 실패: {e}")
            return False
    
    def create_backup_info(self, original_file_path: str) -> Dict[str, str]:
        """
        원본 파일 정보 백업
        
        Args:
            original_file_path: 원본 파일 경로
            
        Returns:
            백업 정보 딕셔너리
        """
        original_path = Path(original_file_path)
        
        backup_info = {
            '원본파일경로': str(original_path.absolute()),
            '원본파일크기': str(original_path.stat().st_size) if original_path.exists() else "알 수 없음",
            '원본수정시간': datetime.fromtimestamp(original_path.stat().st_mtime).strftime("%Y-%m-%d %H:%M:%S") if original_path.exists() else "알 수 없음",
            '백업생성시간': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            '처리상태': '읽기 전용으로 처리됨 (원본 파일 변경 없음)'
        }
        
        return backup_info