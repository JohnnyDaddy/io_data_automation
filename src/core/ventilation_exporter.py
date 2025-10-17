"""
환기시설 구조 데이터 내보내기
환기시설 설정 정보를 계층 구조 CSV로 변환하는 모듈
"""

import csv
import json
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime
from loguru import logger

from ..models.data_models import StationInfo


class VentilationStructureExporter:
    """환기시설 구조 데이터 내보내기 클래스"""
    
    def __init__(self):
        self.current_date = datetime.now().strftime("%Y%m%d%H%M%S")
    
    def export_ventilation_structures(
        self,
        stations: Dict[str, StationInfo],
        selected_station_codes: List[str],
        ventilation_structures: Dict,
        output_path: str
    ) -> bool:
        """
        선택된 역사들의 환기시설 구조를 CSV로 내보냅니다.
        
        Args:
            stations: 전체 역사 정보
            selected_station_codes: 선택된 역사 코드 목록
            ventilation_structures: 환기시설 구조 데이터
            output_path: 출력 파일 경로
            
        Returns:
            성공 여부
        """
        try:
            csv_rows = []
            
            # 환기시설 설정이 있는 역사들만 처리
            for station_code in selected_station_codes:
                station_code_str = str(station_code)
                
                if station_code_str not in ventilation_structures:
                    continue
                    
                if station_code_str not in stations:
                    continue
                
                station = stations[station_code_str]
                station_vent_data = ventilation_structures[station_code_str]
                
                # 역사별 CSV 데이터 생성
                station_rows = self._generate_station_csv_data(station, station_vent_data)
                csv_rows.extend(station_rows)
            
            if not csv_rows:
                logger.warning("환기시설 설정이 있는 역사를 찾을 수 없습니다.")
                return False
            
            # CSV 파일 작성
            self._write_csv_file(csv_rows, output_path)
            
            logger.info(f"환기시설 구조 데이터 생성 완료: {output_path}")
            logger.info(f"총 {len(csv_rows)}개 레코드 포함")
            
            return True
            
        except Exception as e:
            logger.error(f"환기시설 구조 데이터 생성 중 오류: {e}")
            return False
    
    def _generate_station_csv_data(self, station: StationInfo, station_vent_data: Dict) -> List[Dict]:
        """특정 역사의 환기시설 CSV 데이터 생성"""
        rows = []
        sort_counter = 1
        
        # 역사 ID 생성
        station_id = f"{station.line_number}_STATION_{station.station_abbr}"
        
        # Level 1: 역사 정보
        rows.append({
            "group_cl": "STATION-NM",
            "group_at": "D",
            "station_id": station_id,
            "code_id": station_id,
            "parent_id": "BTC_STATION",
            "code_name": station.station_name,
            "code_dscr": None,
            "level": 1,
            "sort": sort_counter,
            "modbus_io_id": None,
            "state_value": None,
            "create_dtm": self.current_date,
            "create_user": None,
            "updt_dtm": None,
            "updt_user": None,
            "use_at": "Y",
            "modbus_io_nm": None,
            "position_note": None
        })
        sort_counter += 1
        
        # 38_39 시설물 처리
        if "38_39" in station_vent_data:
            vent_38_39_rows, sort_counter = self._generate_38_39_data(
                station, station_vent_data["38_39"], station_id, sort_counter
            )
            rows.extend(vent_38_39_rows)
        
        # 40번 시설물 처리  
        if "40" in station_vent_data:
            vent_40_rows, sort_counter = self._generate_40_data(
                station, station_vent_data["40"], station_id, sort_counter
            )
            rows.extend(vent_40_rows)
        
        return rows
    
    def _generate_38_39_data(self, station: StationInfo, vent_data: Dict, station_id: str, sort_counter: int) -> tuple:
        """38/39번 환기시설 데이터 생성"""
        rows = []
        
        separators = vent_data.get("separators", [])
        areas = vent_data.get("areas", {})
        equipment_counts = vent_data.get("equipment_counts", {})
        
        # Level 2: 환기실 그룹
        for separator in separators:
            sep_code = separator["code"]
            sep_name = separator["name"]
            
            group_id = f"{station.line_number}_{station.station_abbr}_VENT_{sep_code}"
            
            rows.append({
                "group_cl": "FCLTS-GR",
                "group_at": "D",
                "station_id": station_id,
                "code_id": group_id,
                "parent_id": station_id,
                "code_name": sep_name,
                "code_dscr": None,
                "level": 2,
                "sort": sort_counter,
                "modbus_io_id": None,
                "state_value": None,
                "create_dtm": self.current_date,
                "create_user": None,
                "updt_dtm": None,
                "updt_user": None,
                "use_at": "Y",
                "modbus_io_nm": None,
                "position_note": None
            })
            sort_counter += 1
            
            # Level 3: 영역
            if sep_code in areas:
                for area in areas[sep_code]:
                    area_code = area["code"]
                    area_name = area["name"]
                    
                    area_id = f"{group_id}_{area_code}"
                    
                    rows.append({
                        "group_cl": "FCLTS-SUB-GR",
                        "group_at": "D",
                        "station_id": station_id,
                        "code_id": area_id,
                        "parent_id": group_id,
                        "code_name": area_name,
                        "code_dscr": None,
                        "level": 3,
                        "sort": sort_counter * 100 + int(area.get("sort", 1)),
                        "modbus_io_id": None,
                        "state_value": None,
                        "create_dtm": self.current_date,
                        "create_user": None,
                        "updt_dtm": None,
                        "updt_user": None,
                        "use_at": "Y",
                        "modbus_io_nm": None,
                        "position_note": None
                    })
                    
                    # Level 4: 장비
                    if sep_code in equipment_counts and area_code in equipment_counts[sep_code]:
                        equipment_rows = self._generate_equipment_data(
                            station, area_id, equipment_counts[sep_code][area_code], 
                            sep_code, area_name, sort_counter * 1000
                        )
                        rows.extend(equipment_rows)
                    
                    sort_counter += 1
        
        return rows, sort_counter
    
    def _generate_40_data(self, station: StationInfo, vent_data: Dict, station_id: str, sort_counter: int) -> tuple:
        """40번 본선환기 데이터 생성"""
        rows = []
        
        # Level 2: 본선환기 그룹
        ml_group_id = f"{station.line_number}_{station.station_abbr}_VENT_ML"
        
        rows.append({
            "group_cl": "FCLTS-GR",
            "group_at": "D",
            "station_id": station_id,
            "code_id": ml_group_id,
            "parent_id": station_id,
            "code_name": "본선 환기",
            "code_dscr": None,
            "level": 2,
            "sort": sort_counter,
            "modbus_io_id": None,
            "state_value": None,
            "create_dtm": self.current_date,
            "create_user": None,
            "updt_dtm": None,
            "updt_user": None,
            "use_at": "Y",
            "modbus_io_nm": None,
            "position_note": None
        })
        sort_counter += 1
        
        separators = vent_data.get("separators", [])
        equipment_counts = vent_data.get("equipment_counts", {})
        
        # Level 3: 상선/하선 구분
        for separator in separators:
            sep_code = separator["code"]
            sep_name = separator["name"]
            
            direction_name = f"본선 배기 ({sep_name})"
            direction_id = f"{ml_group_id}_{sep_code}_EXH"
            
            rows.append({
                "group_cl": "FCLTS-SUB-GR",
                "group_at": "D",
                "station_id": station_id,
                "code_id": direction_id,
                "parent_id": ml_group_id,
                "code_name": direction_name,
                "code_dscr": None,
                "level": 3,
                "sort": sort_counter * 10,
                "modbus_io_id": None,
                "state_value": None,
                "create_dtm": self.current_date,
                "create_user": None,
                "updt_dtm": None,
                "updt_user": None,
                "use_at": "Y",
                "modbus_io_nm": None,
                "position_note": None
            })
            
            # Level 4: 송풍기들
            if sep_code in equipment_counts:
                for area_code, equipment in equipment_counts[sep_code].items():
                    if "송풍기" in equipment:
                        fan_count = equipment["송풍기"]
                        for i in range(1, fan_count + 1):
                            fan_id = f"{direction_id}_BRZ{i}"
                            fan_name = f"송풍기{i}호"
                            fan_desc = f"본선{sep_name} 배기 영역{area_code} 송풍기{i}호"
                            
                            rows.append({
                                "group_cl": f"VENT_ML_{sep_code}",
                                "group_at": "N",
                                "station_id": station_id,
                                "code_id": fan_id,
                                "parent_id": direction_id,
                                "code_name": fan_name,
                                "code_dscr": fan_desc,
                                "level": 4,
                                "sort": sort_counter * 100 + i,
                                "modbus_io_id": None,
                                "state_value": None,
                                "create_dtm": self.current_date,
                                "create_user": None,
                                "updt_dtm": None,
                                "updt_user": None,
                                "use_at": "Y",
                                "modbus_io_nm": None,
                                "position_note": None
                            })
            
            sort_counter += 1
        
        return rows, sort_counter
    
    def _generate_equipment_data(self, station: StationInfo, parent_id: str, equipment: Dict, 
                               sep_code: str, area_name: str, base_sort: int) -> List[Dict]:
        """장비 데이터 생성"""
        rows = []
        equipment_sort = 1
        
        for equipment_type, count in equipment.items():
            for i in range(1, count + 1):
                # 장비 코드 매핑
                equipment_code_map = {
                    "공조기": "AHU",
                    "급기": "SA", 
                    "배기": "EXH",
                    "송풍기": "BRZ"
                }
                equipment_code = equipment_code_map.get(equipment_type, equipment_type)
                
                if count == 1:
                    equipment_id = f"{parent_id}_{equipment_code}1"
                    equipment_name = f"{area_name} {equipment_type}"
                    equipment_desc = f"환기실{sep_code} {area_name} {equipment_type}"
                else:
                    equipment_id = f"{parent_id}_{equipment_code}{i}"
                    equipment_name = f"{area_name} {equipment_type}{i}"
                    equipment_desc = f"환기실{sep_code} {area_name} {equipment_type}{i}"
                
                rows.append({
                    "group_cl": f"VENT-{sep_code}",
                    "group_at": "N",
                    "station_id": parent_id.split("_")[0] + "_" + parent_id.split("_")[1] + "_" + parent_id.split("_")[2],
                    "code_id": equipment_id,
                    "parent_id": parent_id,
                    "code_name": equipment_name,
                    "code_dscr": equipment_desc,
                    "level": 4,
                    "sort": base_sort + equipment_sort,
                    "modbus_io_id": None,
                    "state_value": None,
                    "create_dtm": self.current_date,
                    "create_user": None,
                    "updt_dtm": None,
                    "updt_user": None,
                    "use_at": "Y",
                    "modbus_io_nm": None,
                    "position_note": None
                })
                equipment_sort += 1
        
        return rows
    
    def _write_csv_file(self, rows: List[Dict], output_path: str):
        """CSV 파일 작성"""
        fieldnames = [
            "group_cl", "group_at", "station_id", "code_id", "parent_id", 
            "code_name", "code_dscr", "level", "sort", "modbus_io_id", 
            "state_value", "create_dtm", "create_user", "updt_dtm", 
            "updt_user", "use_at", "modbus_io_nm", "position_note"
        ]
        
        with open(output_path, 'w', newline='', encoding='utf-8') as csvfile:
            writer = csv.DictWriter(csvfile, fieldnames=fieldnames, quoting=csv.QUOTE_ALL)
            writer.writeheader()
            writer.writerows(rows)