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

# Excel 컬럼 매핑 상수 정의 (혼란 방지용)
class ExcelColumns:
    """Excel 파일의 컬럼 매핑 정의"""
    A_BLANK = 0                    # A열: 공백
    B_FACILITY_CLASS_ID = 1        # B열: 시설물분류 ID
    C_FACILITY_ID = 2              # C열: 시설물 ID
    D_FACILITY_NAME = 3            # D열: 시설물명
    E_FACILITY_TYPE = 4            # E열: 시설물타입
    F_FACILITY_SUBTYPE = 5         # F열: 시설물 타입 세부사항
    G_DATA_COLLECTION_METHOD = 6   # G열: 데이터 수집 방법
    H_INSTALLATION_DATE = 7        # H열: 설치일자
    I_INSTALLATION_PLACE = 8       # I열: 설치장소
    J_INSTALLATION_ADDRESS = 9     # J열: 설치주소
    K_LATITUDE = 10                # K열: 위도
    L_LONGITUDE = 11               # L열: 경도
    M_FACILITY_STATUS = 12         # M열: 시설물상태
    U_LINE_INFO = 20               # U열: 호선
    V_STATION_ID = 21              # V열: 역사ID
    Y_SUB_FACILITIES = 24          # Y열: 부속시설물 이름
    Z_SUB_FACILITY_COUNT = 25      # Z열: 부속시설물 개수

@dataclass
class FacilityInstance:
    """개별 시설물 인스턴스"""
    facility_classification_id: str  # B열: 시설물분류 ID
    facility_id: str                 # C열: 시설물 ID  
    facility_name: str               # D열: 시설물명
    facility_type: str               # E열: 시설물타입 (문자열로 유지)
    facility_subtype: str = ""       # F열: 시설물 타입 세부사항
    data_collection_method: str = "G304"  # G열: 데이터 수집 방법 (기본값: G304, 50번 타입은 G305)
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
        # 시설물 유형별 약칭 매핑
        self.facility_abbreviations = {
            25: "AIR_CLEANER",    # 공기청정기
        }
        # 시설물 유형 정보 (원본 시설물명 참조용)
        self.facility_types = {}
        
        # 부속시설물이 있는 시설물 유형들
        self.facilities_with_sub_equipment = {"15", "16", "17", "19", "21", "23"}  # 물탱크, 소방탱크, 오수탱크, 역사배수조, 본선배수조, 연결통로배수조
        
        # 고정 수량 시설물 유형들 (사용자 설정 불가)
        self.fixed_quantity_facilities = {
            # 단일 시설물 (각 역사당 1개)
            "36": {"type": "single", "count": 1},      # 상행선 공통 PSD
            "37": {"type": "single", "count": 1},      # 하행선 공통 PSD  
            "41": {"type": "single", "count": 1},      # 제어반
            
            # 좌우 구분 시설물 (각 역사당 2개 - L/R)
            "32": {"type": "left_right", "count": 2},  # 상행선 철도 도어
            "33": {"type": "left_right", "count": 2},  # 하행선 철도 도어
            
            # PSD 시설물 (각 역사당 24개 - major_seq 1~8, minor_seq 1~3)
            "34": {"type": "psd", "count": 24},        # 상행선 PSD
            "35": {"type": "psd", "count": 24},        # 하행선 PSD
        }
        
        self.current_date = datetime.now().strftime("%Y%m%d")
        
    def get_facility_abbreviation(self, facility_type: int, facility_name: str) -> str:
        """
        시설물 유형에 대한 약칭을 반환합니다.
        
        Args:
            facility_type: 시설물 유형 코드
            facility_name: 시설물 이름
            
        Returns:
            시설물 약칭
        """
        if facility_type in self.facility_abbreviations:
            return self.facility_abbreviations[facility_type]
        
        logger.warning(f"시설물 유형 {facility_type}({facility_name})의 약칭이 정의되지 않았습니다.")
        
        default_abbr = self._convert_to_english_abbr(facility_name)
        self.facility_abbreviations[facility_type] = default_abbr
        
        return default_abbr
    
    def _convert_to_english_abbr(self, korean_name: str) -> str:
        """한글 시설물명을 영문 약칭으로 변환"""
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
            up_down: 상하선 구분 (UP/DN)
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
        if facility_type == "11":  # FIRE_{시설물순번} (항상 순번 포함)
            facility_id = f"FIRE_{sequence}"
        elif facility_type == "12":  # EL_{시설물순번} (항상 순번 포함)
            facility_id = f"EL_{sequence}"
        elif facility_type == "13":  # ES_{시설물순번} (항상 순번 포함)
            facility_id = f"ES_{sequence}"
        elif facility_type == "17":  # TANK_SEWAGE{시설물순번} (항상 순번 포함)
            facility_id = f"TANK_SEWAGE{sequence}"
        elif facility_type == "19":  # STATION_TANK_DRAIN{시설물순번} (항상 순번 포함)
            facility_id = f"STATION_TANK_DRAIN{sequence}"
        elif facility_type == "21":  # MAIN_TANK_DRAIN{시설물순번} (항상 순번 포함)
            facility_id = f"MAIN_TANK_DRAIN{sequence}"
        elif facility_type == "23":  # CONN_TANK_DRAIN{시설물순번} (항상 순번 포함)
            facility_id = f"CONN_TANK_DRAIN{sequence}"
        elif facility_type == "24":  # AIR_CLEANER_{UP/DOWN}{시설물순번} (항상 순번 포함)
            facility_id = f"AIR_CLEANER_{up_down}{sequence}"
        elif facility_type == "25":  # AIR_SENSOR{시설물순번} (항상 순번 포함)
            facility_id = f"AIR_SENSOR{sequence}"
        elif facility_type == "32":  # PSD_UP_RAIL_DOOR_{L/R}
            facility_id = f"PSD_UP_RAIL_DOOR_{left_right}"
        elif facility_type == "33":  # PSD_DOWN_RAIL_DOOR_{L/R}
            facility_id = f"PSD_DOWN_RAIL_DOOR_{left_right}"
        elif facility_type == "34":  # PSD_UP_{대순번}_{소순번}
            facility_id = f"PSD_UP_{major_seq}_{minor_seq}"
        elif facility_type == "35":  # PSD_DOWN_{대순번}_{소순번}
            facility_id = f"PSD_DOWN_{major_seq}_{minor_seq}"
        elif facility_type == "38":  # VENT_{구분자}_{영역코드}_AIR
            facility_id = f"VENT_{area_code}_{air_type}_AIR"
        elif facility_type == "39":  # VENT_{구분자}_{영역코드}_EXH
            facility_id = f"VENT_{area_code}_{air_type}_EXH"
        elif facility_type == "40":  # VENT_ML_{구분자}_{영역코드}_BRZ1
            facility_id = f"VENT_ML_{up_down}_{air_type}_BRZ1"
        elif facility_type == "49":  # SHUTTER_CONTROLLER{시설물순번} (항상 순번 포함)
            facility_id = f"SHUTTER_CONTROLLER{sequence}"
        elif facility_type == "50":  # {EQUIP/LIGHT}_MODEM (순번 없음)
            facility_id = f"{modem_type}_MODEM"
        elif facility_type == "51":  # FLOOD_BARRIER_{시설물순번} (항상 순번 포함)
            facility_id = f"FLOOD_BARRIER_{sequence}"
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
            "15": "펌프",          # 물탱크
            "16": "펌프",          # 소방탱크
            "17": "펌프",          # 오수탱크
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
    
    def get_individual_sub_facilities_info(self, facility_type: str, facility_sequence: int, sub_count: int) -> Tuple[str, int]:
        """
        개별 시설물의 부속시설물 정보를 반환합니다.
        
        Args:
            facility_type: 시설물 유형
            facility_sequence: 시설물 순번 (1부터 시작)
            sub_count: 이 개별 시설물의 부속시설물 개수
            
        Returns:
            (부속시설물 이름들, 부속시설물 개수)
        """
        if facility_type not in self.facilities_with_sub_equipment:
            return "", 0
        
        if sub_count == 0:
            return "", 0
        
        # 시설물 유형별 부속시설물 이름 패턴
        sub_facility_patterns = {
            "15": "펌프",          # 물탱크
            "16": "펌프",          # 소방탱크
            "17": "펌프",          # 오수탱크
            "19": "배수펌프",      # 역사배수조  
            "21": "배수펌프",      # 본선배수조
            "23": "배수펌프"       # 연결통로배수조
        }
        
        pattern = sub_facility_patterns.get(facility_type, "펌프")
        
        # 부속시설물 이름 생성 (예: "펌프1,펌프2,펌프3")
        sub_names = []
        for i in range(1, sub_count + 1):
            sub_names.append(f"{pattern}{i}")
        
        return ",".join(sub_names), len(sub_names)
    
    def _generate_modem_instances(self, station, instances):
        """
        50번 모뎀 시설물 생성 (EQUIP/LIGHT 2개 고정)
        
        특별 요구사항:
        - G열(data_collection_method) = "G305" (다른 타입은 "G304")
        - 각 역사마다 정확히 2개 생성: EQUIP_MODEM, LIGHT_MODEM
        - 기계설비 LTE-R 모뎀: 기준정보 엑셀 E열 값 사용
        - 조명제어반 LTE-R 모뎀: 기준정보 엑셀 F열 값 사용
        """
        # 기본 시설물명 가져오기
        if "50" in self.facility_types:
            base_fclts_nm = self.facility_types["50"].name
        else:
            base_fclts_nm = "모뎀"
        
        # E열, F열 값 가져오기
        equip_uuid = None  # 기계설비 시설물 분류 UUID (E열)
        light_uuid = None  # 조명 시설물 분류 UUID (F열)
        
        if hasattr(station, 'additional_attributes') and station.additional_attributes:
            # 기계설비 시설물 분류 UUID (E열)
            equip_uuid = station.additional_attributes.get('기계설비 시설물 분류 UUID')
            # 조명 시설물 분류 UUID (F열) 
            light_uuid = station.additional_attributes.get('조명 시설물 분류 UUID')
        
        # EQUIP 모뎀과 LIGHT 모뎀 2개 생성
        modem_types = [
            {
                "type": "EQUIP", 
                "name": "기계설비 LTE-R 모뎀",
                "custom_name": equip_uuid
            },
            {
                "type": "LIGHT", 
                "name": "조명제어반 LTE-R 모뎀",
                "custom_name": light_uuid
            }
        ]
        
        for modem_info in modem_types:
            # B열(시설물분류 ID)에 해당하는 UUID 사용
            if modem_info["custom_name"]:
                facility_classification_id = modem_info["custom_name"]
                facility_name = f"{station.station_name}역 {modem_info['name']}"  # D열은 기본 이름 사용
            else:
                facility_classification_id = station.facility_uuid or ""
                facility_name = f"{station.station_name}역 {modem_info['name']}"
            
            instance = FacilityInstance(
                facility_classification_id=facility_classification_id,  # B열: E열/F열 값 사용
                facility_id=self.generate_facility_id(
                    station=station,
                    facility_type="50",
                    facility_name=base_fclts_nm,
                    sequence=1,
                    target_count=1,
                    modem_type=modem_info["type"]
                ),
                facility_name=facility_name,
                facility_type="50",
                data_collection_method="G305",  # 50번 타입은 G305로 설정
                installation_date=self.current_date,
                installation_place=f"{station.station_name}역",
                installation_address=f"{station.station_name}역",
                line_info=f"{station.line_number}호선",
                station_id=f"{station.line_number}_STATION_{station.station_abbr}",
                sub_facilities="",
                sub_facility_count=0,
                sort_order=0
            )
            instances.append(instance)

    def _generate_shutter_controller_instances(self, station, facility_counts, instances):
        """
        셰터제어기(49번) 특별 처리: 시설물명에 기준정보 엑셀의 셔터 시설물 분류 UUID 사용
        """
        # 사용자가 설정한 개수 가져오기
        target_count = facility_counts.get("49", 1)
        
        # 기준정보 엑셀의 G열 값 가져오기 (셔터 시설물 분류 UUID)
        shutter_uuid = None
        if hasattr(station, 'additional_attributes') and station.additional_attributes:
            # 셔터 시설물 분류 UUID (G열)
            shutter_uuid = station.additional_attributes.get('셔터 시설물 분류 UUID')
            if pd.notna(shutter_uuid) and str(shutter_uuid).strip():
                shutter_uuid = str(shutter_uuid).strip()
            else:
                shutter_uuid = None
        
        # G열 값이 없으면 기본값 사용
        if not shutter_uuid:
            if "49" in self.facility_types:
                shutter_uuid = self.facility_types["49"].name
            else:
                shutter_uuid = "시설물_49"
        
        # 사용자가 설정한 개수만큼 인스턴스 생성
        for sequence in range(1, target_count + 1):
            # 시설물명 생성 (기존 방식 유지)
            if target_count == 1:
                fclts_nm = self.facility_types["49"].name if "49" in self.facility_types else "셔터제어기"
            else:
                base_name = self.facility_types["49"].name if "49" in self.facility_types else "셔터제어기"
                fclts_nm = f"{base_name}{sequence}"
            
            # B열(시설물분류 ID)에 셔터 시설물 분류 UUID 사용
            facility_classification_id = shutter_uuid if shutter_uuid else (station.facility_uuid or "")
            
            instance = FacilityInstance(
                facility_classification_id=facility_classification_id,  # B열: G열 값(셔터 UUID) 사용
                facility_id=self.generate_facility_id(
                    station=station,
                    facility_type="49",
                    facility_name=fclts_nm,
                    sequence=sequence,
                    target_count=target_count
                ),
                facility_name=fclts_nm,  # D열: 기존 시설물명 사용
                facility_type="49",
                data_collection_method="G304",
                installation_date=self.current_date,
                installation_place=f"{station.station_name}역",
                installation_address=f"{station.station_name}역",
                line_info=f"{station.line_number}호선",
                station_id=f"{station.line_number}_STATION_{station.station_abbr}",
                sub_facilities="",
                sub_facility_count=0,
                sort_order=0
            )
            instances.append(instance)

    def _generate_fixed_quantity_instances(self, station, facility_type, instances):
        """고정 수량 시설물 생성"""
        config = self.fixed_quantity_facilities[facility_type]
        facility_config = config["type"]
        
        # 기본 시설물명 가져오기
        if facility_type in self.facility_types:
            base_fclts_nm = self.facility_types[facility_type].name
        else:
            base_fclts_nm = f'시설물_{facility_type}'
        
        if facility_config == "single":
            # 단일 시설물 (1개)
            instance = FacilityInstance(
                facility_classification_id=station.facility_uuid or "",
                facility_id=self.generate_facility_id(
                    station=station,
                    facility_type=facility_type,
                    facility_name=base_fclts_nm,
                    sequence=1,
                    target_count=1
                ),
                facility_name=base_fclts_nm,
                facility_type=facility_type,
                installation_date=self.current_date,
                installation_place=f"{station.station_name}역",
                installation_address=f"{station.station_name}역",
                line_info=f"{station.line_number}호선",
                station_id=f"{station.line_number}_STATION_{station.station_abbr}",
                sub_facilities="",
                sub_facility_count=0,
                sort_order=0
            )
            instances.append(instance)
            
        elif facility_config == "left_right":
            # 좌우 구분 시설물 (L/R 2개)
            for lr in ["L", "R"]:
                # 32,33 유형의 시설물명 생성
                if facility_type == "32":
                    lr_text = "좌측" if lr == "L" else "우측"
                    fclts_nm = f"상선 선로측 {lr_text} 출입문"
                elif facility_type == "33":
                    lr_text = "좌측" if lr == "L" else "우측"
                    fclts_nm = f"하선 선로측 {lr_text} 출입문"
                else:
                    fclts_nm = base_fclts_nm
                    
                instance = FacilityInstance(
                    facility_classification_id=station.facility_uuid or "",
                    facility_id=self.generate_facility_id(
                        station=station,
                        facility_type=facility_type,
                        facility_name=fclts_nm,
                        sequence=1,
                        target_count=1,
                        left_right=lr
                    ),
                    facility_name=fclts_nm,
                    facility_type=facility_type,
                    installation_date=self.current_date,
                    installation_place=f"{station.station_name}역",
                    installation_address=f"{station.station_name}역",
                    line_info=f"{station.line_number}호선",
                    station_id=f"{station.line_number}_STATION_{station.station_abbr}",
                    sub_facilities="",
                    sub_facility_count=0,
                    sort_order=0
                )
                instances.append(instance)
                
        elif facility_config == "psd":
            # PSD 시설물 (major_seq 1~8, minor_seq 1~3 = 24개)
            for major_seq in range(1, 9):  # 1~8
                for minor_seq in range(1, 4):  # 1~3
                    # 34,35 유형의 시설물명 생성
                    if facility_type == "34":
                        fclts_nm = f"상선 PSD {major_seq}-{minor_seq}"
                    elif facility_type == "35":
                        fclts_nm = f"하선 PSD {major_seq}-{minor_seq}"
                    else:
                        fclts_nm = base_fclts_nm
                        
                    instance = FacilityInstance(
                        facility_classification_id=station.facility_uuid or "",
                        facility_id=self.generate_facility_id(
                            station=station,
                            facility_type=facility_type,
                            facility_name=fclts_nm,
                            sequence=1,
                            target_count=1,
                            major_seq=major_seq,
                            minor_seq=minor_seq
                        ),
                        facility_name=fclts_nm,
                        facility_type=facility_type,
                        installation_date=self.current_date,
                        installation_place=f"{station.station_name}역",
                        installation_address=f"{station.station_name}역",
                        line_info=f"{station.line_number}호선",
                        station_id=f"{station.line_number}_STATION_{station.station_abbr}",
                        sub_facilities="",
                        sub_facility_count=0,
                        sort_order=0
                    )
                    instances.append(instance)
    
    def generate_facility_instances(
        self, 
        station: StationInfo,
        facility_types: List[str],  # 문자열 리스트로 변경
        facility_data: Dict[str, List],  # 문자열 키로 변경
        sub_facility_counts: Dict[str, int] = None,  # 문자열 키로 변경
        facility_counts: Dict[str, int] = None,  # 문자열 키로 변경
        air_cleaner_counts: Dict[str, Dict[str, int]] = None,  # 24번 시설물 상선/하선 정보
        individual_sub_counts: Dict[str, List[int]] = None,  # 개별 시설물별 부속시설물 정보
        ventilation_structures: Dict = None  # 환기시설 구조 정보
    ) -> List[FacilityInstance]:
        """
        특정 역사의 시설물 인스턴스들을 생성합니다.
        
        Args:
            station: 역사 정보
            facility_types: 생성할 시설물 유형 목록
            facility_data: 시설물 유형별 원본 데이터
            sub_facility_counts: 부속시설물 개수 정보 (기존 일괄 방식)
            facility_counts: 사용자가 설정한 시설물 개수 정보
            air_cleaner_counts: 24번 시설물 상선/하선별 개수 정보
            individual_sub_counts: 개별 시설물별 부속시설물 개수 정보
            ventilation_structures: 환기시설 구조 정보 (GUI에서 설정한 구조)
            
        Returns:
            생성된 시설물 인스턴스 목록
        """
        if sub_facility_counts is None:
            sub_facility_counts = {}
        if facility_counts is None:
            facility_counts = {}
        
        instances = []
        
        for facility_type in facility_types:
            # 고정 수량 시설물 처리
            if facility_type in self.fixed_quantity_facilities:
                self._generate_fixed_quantity_instances(station, facility_type, instances)
                continue
            
            # 환기시설 처리
            if facility_type in ["38", "39", "40"]:
                self._generate_ventilation_instances(station, facility_type, ventilation_structures, instances)
                continue
                
            # 24번(공기청정기) 특별 처리: 상선/하선 구분
            if facility_type == "24":
                self._generate_air_cleaner_instances(station, facility_counts, air_cleaner_counts, instances)
                continue
            
            # 49번 시설물 특별 처리: B열 값을 기준정보 엑셀의 G열 값으로 변경
            if facility_type == "49":
                self._generate_shutter_controller_instances(station, facility_counts, instances)
                continue
            
            # 50번(모뎀) 특별 처리: EQUIP/LIGHT 2개 고정 생성
            if facility_type == "50":
                self._generate_modem_instances(station, instances)
                continue
            
            # 일반 시설물 처리 (사용자 설정 수량)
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
                
                # 부속시설물 정보 (개별 설정 우선 사용)
                sub_facilities = ""
                sub_count = 0
                
                # 개별 부속시설물 설정이 있는지 확인
                if (individual_sub_counts and 
                    facility_type in individual_sub_counts and 
                    len(individual_sub_counts[facility_type]) >= sequence):
                    # 개별 설정 사용 (sequence는 1부터 시작하므로 인덱스는 sequence-1)
                    individual_sub_count = individual_sub_counts[facility_type][sequence - 1]
                    sub_facilities, sub_count = self.get_individual_sub_facilities_info(
                        facility_type, sequence, individual_sub_count
                    )
                else:
                    # 기존 일괄 설정 사용 (하위 호환성)
                    sub_facility_count = sub_facility_counts.get(facility_type, 0) if sub_facility_counts else 0
                    sub_facilities, sub_count = self.get_sub_facilities_info(facility_type, sub_facility_count)
                
                instance = FacilityInstance(
                    facility_classification_id=station.facility_uuid or "",  # B열: 3번시트 E열값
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
    
    def _generate_air_cleaner_instances(self, station, facility_counts, air_cleaner_counts, instances):
        """24번 공기청정기의 상선/하선 구분 처리"""
        facility_type = "24"
        
        # 상선/하선별 개수 가져오기
        up_count = 0
        down_count = 0
        if air_cleaner_counts and facility_type in air_cleaner_counts:
            up_count = air_cleaner_counts[facility_type].get('UP', 0)
            down_count = air_cleaner_counts[facility_type].get('DOWN', 0)
        
        # 기본 시설물명 가져오기
        if facility_type in self.facility_types:
            base_fclts_nm = self.facility_types[facility_type].name
        else:
            base_fclts_nm = '공기청정기'
        
        # 상선 공기청정기 생성
        if up_count > 0:
            up_fclts_nm = f"상선{base_fclts_nm}"
            for sequence in range(1, up_count + 1):
                if up_count == 1:
                    fclts_nm = up_fclts_nm
                else:
                    fclts_nm = f"{up_fclts_nm}{sequence}"
                
                # ID 생성
                fclts_id = self.generate_facility_id(
                    station=station,
                    facility_type=facility_type,
                    facility_name=fclts_nm,
                    sequence=sequence,
                    target_count=up_count,
                    up_down="UP"
                )
                
                instance = FacilityInstance(
                    facility_classification_id=station.facility_uuid or "",
                    facility_id=fclts_id,
                    facility_name=fclts_nm,
                    facility_type=facility_type,
                    installation_date=self.current_date,
                    installation_place=f"{station.station_name}역",
                    installation_address=f"{station.station_name}역",
                    line_info=f"{station.line_number}호선",
                    station_id=f"{station.line_number}_STATION_{station.station_abbr}",
                    sub_facilities="",
                    sub_facility_count=0,
                    sort_order=0
                )
                instances.append(instance)
        
        # 하선 공기청정기 생성
        if down_count > 0:
            down_fclts_nm = f"하선{base_fclts_nm}"
            for sequence in range(1, down_count + 1):
                if down_count == 1:
                    fclts_nm = down_fclts_nm
                else:
                    fclts_nm = f"{down_fclts_nm}{sequence}"
                
                # ID 생성
                fclts_id = self.generate_facility_id(
                    station=station,
                    facility_type=facility_type,
                    facility_name=fclts_nm,
                    sequence=sequence,
                    target_count=down_count,
                    up_down="DOWN"
                )
                
                instance = FacilityInstance(
                    facility_classification_id=station.facility_uuid or "",
                    facility_id=fclts_id,
                    facility_name=fclts_nm,
                    facility_type=facility_type,
                    installation_date=self.current_date,
                    installation_place=f"{station.station_name}역",
                    installation_address=f"{station.station_name}역",
                    line_info=f"{station.line_number}호선",
                    station_id=f"{station.line_number}_STATION_{station.station_abbr}",
                    sub_facilities="",
                    sub_facility_count=0,
                    sort_order=0
                )
                instances.append(instance)
    
    def _generate_ventilation_instances(self, station, facility_type, ventilation_structures, instances):
        """환기시설 인스턴스 생성 (38: 급기, 39: 배기, 40: 본선환기)"""
        # 환기시설 구조 정보가 없으면 기본 1개 생성
        if not ventilation_structures:
            self._generate_basic_ventilation_instance(station, facility_type, instances)
            return
        
        # 역사코드로 환기시설 설정 찾기 (문자열로 변환)
        station_code_str = str(station.station_code)
        if station_code_str not in ventilation_structures:
            self._generate_basic_ventilation_instance(station, facility_type, instances)
            return
        
        station_vent_data = ventilation_structures[station_code_str]
        
        # 기본 시설물명 가져오기
        if facility_type in self.facility_types:
            base_fclts_nm = self.facility_types[facility_type].name
        else:
            facility_names = {"38": "급기", "39": "배기", "40": "본선환기"}
            base_fclts_nm = facility_names.get(facility_type, f"시설물_{facility_type}")
        
        # 38, 39번은 통합으로 처리 (38_39 키 사용)
        if facility_type in ["38", "39"]:
            facility_key = "38_39"
            air_type = "AIR" if facility_type == "38" else "EXH"
        else:  # 40번 본선환기
            facility_key = "40"
            air_type = "AIR"  # 본선환기는 기본적으로 AIR 타입
        
        if facility_key not in station_vent_data:
            return
        
        facility_data = station_vent_data[facility_key]
        areas = facility_data.get("areas", {})
        equipment_counts = facility_data.get("equipment_counts", {})
        
        # 각 구분자(환기실)별로 처리
        for separator_code, area_list in areas.items():
            # 각 영역별로 처리
            for area_info in area_list:
                area_code = area_info.get("code", "")
                area_name = area_info.get("name", "")
                
                if not area_code or not area_name:
                    continue
                
                # 해당 영역의 설비 개수 정보 가져오기
                area_equipment = equipment_counts.get(separator_code, {}).get(area_code, {})
                
                # 시설물 유형에 맞는 설비 유형들 확인
                facility_equipment_map = {
                    "38": ["공조기", "급기"],     # 38번은 공조기와 급기 모두 처리
                    "39": ["배기"],               # 39번은 배기만 처리  
                    "40": ["송풍기"]              # 40번은 송풍기 처리
                }
                
                equipment_types = facility_equipment_map.get(facility_type, [])
                
                # 각 설비 유형별로 처리
                for equipment_type in equipment_types:
                    equipment_count = area_equipment.get(equipment_type, 0)
                    
                    # 설비가 없으면 건너뛰기
                    if equipment_count <= 0:
                        continue
                    
                    # 각 설비마다 인스턴스 생성
                    for sequence in range(1, equipment_count + 1):
                        # 시설물명 생성 규칙 적용
                        if facility_type in ["38", "39"]:
                            # 38/39번: "{영역이름} {설비유형}{시퀀스}" (2개 이상일 때만 시퀀스)
                            if equipment_count == 1:
                                fclts_nm = f"{area_name} {equipment_type}"
                            else:
                                fclts_nm = f"{area_name} {equipment_type}{sequence}"
                        else:  # 40번
                            # 40번: "{설비유형} {sequence}호" 형식 (이미 완벽)
                            fclts_nm = f"{equipment_type} {sequence}호"
                        
                        # ID 생성을 위한 설비 코드 매핑
                        equipment_code_map = {
                            "공조기": "AHU",
                            "급기": "SA", 
                            "배기": "EXH",
                            "송풍기": "BRZ"
                        }
                        equipment_code = equipment_code_map.get(equipment_type, equipment_type)
                        
                        # ID 생성 (직접 구성)
                        if facility_type in ["38", "39"]:
                            # 38/39번: 1_NP_VENT_{구분자}_{영역코드}_{설비코드}{시퀀스}
                            fclts_id = f"{station.line_number}_{station.station_abbr}_VENT_{separator_code}_{area_code}_{equipment_code}{sequence}"
                        else:  # 40번
                            # 40번: 1_NP_VENT_ML_{구분자}_{영역코드}_{설비코드}{시퀀스}  
                            fclts_id = f"{station.line_number}_{station.station_abbr}_VENT_ML_{separator_code}_{area_code}_{equipment_code}{sequence}"
                        
                        instance = FacilityInstance(
                            facility_classification_id=station.facility_uuid or "",
                            facility_id=fclts_id,
                            facility_name=fclts_nm,
                            facility_type=facility_type,
                            installation_date=self.current_date,
                            installation_place=f"{station.station_name}역",
                            installation_address=f"{station.station_name}역",
                            line_info=f"{station.line_number}호선",
                            station_id=f"{station.line_number}_STATION_{station.station_abbr}",
                            sub_facilities="",
                            sub_facility_count=0,
                            sort_order=0
                        )
                        instances.append(instance)
    
    def _generate_basic_ventilation_instance(self, station, facility_type, instances):
        """환기시설 구조 정보가 없을 때 기본 환기시설 1개 생성"""
        # 기본 시설물명 가져오기
        if facility_type in self.facility_types:
            base_fclts_nm = self.facility_types[facility_type].name
        else:
            facility_names = {"38": "급기", "39": "배기", "40": "본선환기"}
            base_fclts_nm = facility_names.get(facility_type, f"시설물_{facility_type}")
        
        # 기본 ID 생성
        fclts_id = f"{station.line_number}_{station.station_abbr}_VENT_{facility_type}_001"
        
        # 기본 인스턴스 생성
        instance = FacilityInstance(
            facility_classification_id=station.facility_uuid or "",
            facility_id=fclts_id,
            facility_name=base_fclts_nm,
            facility_type=facility_type,
            installation_date=self.current_date,
            installation_place=f"{station.station_name}역",
            installation_address=f"{station.station_name}역",
            line_info=f"{station.line_number}호선",
            station_id=f"{station.line_number}_STATION_{station.station_abbr}",
            sub_facilities="",
            sub_facility_count=0,
            sort_order=0
        )
        instances.append(instance)
    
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
            # 템플릿 파일이 있으면 사용, 없으면 기본 헤더 생성
            template_df = None
            if template_path and Path(template_path).exists():
                template_df = pd.read_excel(template_path, header=None)
            elif Path("facility_result_sample.xlsx").exists():
                template_df = pd.read_excel("facility_result_sample.xlsx", header=None)
            
            # 호선, 역사, 시설물 유형 오름차순 정렬
            def sort_key(instance):
                # 호선 추출 (예: "1호선" → 1)
                line_num = int(instance.line_info.replace("호선", "")) if instance.line_info else 0
                
                # 역사 추출 (예: "1_STATION_NP" → "NP")
                station_abbr = instance.station_id.split("_")[-1] if instance.station_id else ""
                
                # 시설물 유형 (예: "24" → 24, "G305" → "G305")
                try:
                    facility_type_num = int(instance.facility_type)
                except ValueError:
                    # 문자열인 경우 (예: "G305") 문자열 그대로 사용
                    facility_type_num = instance.facility_type
                
                return (line_num, station_abbr, facility_type_num)
            
            sorted_instances = sorted(instances, key=sort_key)
            
            # 새로운 데이터프레임 생성 (헤더 4행 + 데이터)
            total_rows = 4 + len(sorted_instances)
            result_df = pd.DataFrame(index=range(total_rows), columns=range(29))  # A~AC열 (29개)
            
            # 1-4행 헤더 설정 (템플릿이 있으면 복사, 없으면 기본 헤더 생성)
            if template_df is not None:
                # 템플릿에서 헤더 복사
                for row_idx in range(4):
                    if row_idx < len(template_df):
                        for col_idx in range(min(29, len(template_df.columns))):
                            result_df.iloc[row_idx, col_idx] = template_df.iloc[row_idx, col_idx]
            else:
                # 기본 헤더 생성 (템플릿 파일이 없는 경우)
                self._create_default_headers(result_df)
            
            # 5행부터 시설물 데이터 입력 (정렬된 순서로)
            for idx, instance in enumerate(sorted_instances):
                row_idx = 4 + idx  # 5행부터 시작
                
                # 각 컬럼별 데이터 설정 (상수 사용으로 명확화)
                result_df.iloc[row_idx, ExcelColumns.A_BLANK] = ""
                result_df.iloc[row_idx, ExcelColumns.B_FACILITY_CLASS_ID] = instance.facility_classification_id
                result_df.iloc[row_idx, ExcelColumns.C_FACILITY_ID] = instance.facility_id
                result_df.iloc[row_idx, ExcelColumns.D_FACILITY_NAME] = instance.facility_name
                result_df.iloc[row_idx, ExcelColumns.E_FACILITY_TYPE] = instance.facility_type
                result_df.iloc[row_idx, ExcelColumns.F_FACILITY_SUBTYPE] = instance.facility_subtype
                result_df.iloc[row_idx, ExcelColumns.G_DATA_COLLECTION_METHOD] = instance.data_collection_method  # ⭐ 중요!
                result_df.iloc[row_idx, ExcelColumns.H_INSTALLATION_DATE] = instance.installation_date
                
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
            
            # 2행 B~AC열 병합 및 가운데 정렬 설정
            from openpyxl.styles import Alignment
            
            # B2:AC2 범위 병합 (B열=2, AC열=29)
            ws.merge_cells(start_row=2, start_column=2, end_row=2, end_column=29)
            
            # 병합된 셀에 가운데 정렬 적용
            merged_cell = ws.cell(row=2, column=2)  # B2 셀
            merged_cell.alignment = Alignment(horizontal='center', vertical='center')
            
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
    
    def _create_default_headers(self, result_df: pd.DataFrame):
        """
        템플릿 파일이 없을 때 기본 헤더를 생성합니다.
        
        Args:
            result_df: 결과 데이터프레임
        """
        # 1행: 빈 행        
        
        # 2행: 타이틀
        result_df.iloc[1, 1] = "시설물 정보"
        
        # 3행: 빈 행
        
        # 4행: 컬럼 헤더
        headers = [
            "",                           # A열: 공백
            "시설물분류 ID",              # B열: 시설물분류 ID
            "시설물 ID",                  # C열: 시설물 ID  
            "시설물명",                   # D열: 시설물명
            "시설물타입",                 # E열: 시설물타입
            "시설물 타입 세부사항",       # F열: 시설물 타입 세부사항
            "데이터 수집 방법",           # G열: 데이터 수집 방법
            "설치일자",                   # H열: 설치일자
            "설치장소",                   # I열: 설치장소
            "설치주소",                   # J열: 설치주소
            "시설물 설치장소 위도",       # K열: 시설물 설치장소 위도
            "시설물 설치장소 경도",       # L열: 시설물 설치장소 경도
            "시설물상태",                 # M열: 시설물상태
            "사유",                       # N열: 사유
            "CCTV IP",                    # O열: CCTV IP
            "CCTV Port",                  # P열: CCTV Port
            "CCTV Login ID",              # Q열: CCTV Login ID
            "CCTV Login PW",              # R열: CCTV Login PW
            "Auth Type",                  # S열: Auth Type
            "Stream URL",                 # T열: Stream URL
            "호선",                       # U열: 호선
            "역사ID",                     # V열: 역사ID
            "역사시설물 위도",            # W열: 역사시설물 위도
            "역사시설물 경도",            # X열: 역사시설물 경도
            "부속시설물 이름",            # Y열: 부속시설물 이름
            "부속시설물 개수",            # Z열: 부속시설물 개수
            "정렬 순서",                  # AA열: 정렬 순서
            "CCTV ID_1",                  # AB열: CCTV ID_1
            "CCTV ID_2"                   # AC열: CCTV ID_2
        ]
        
        for idx, header in enumerate(headers):
            if idx < 29:  # A~AC열 (29개)
                result_df.iloc[3, idx] = header