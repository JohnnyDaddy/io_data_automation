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
        
        # 레벨별 sort 카운터 초기화 (글로벌)
        level_counters = {1: 1, 2: 1}
        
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
            "code_dscr": "NULL",
            "level": 1,
            "sort": level_counters[1],
            "modbus_io_id": "NULL",
            "state_value": "NULL",
            "create_dtm": self.current_date,
            "create_user": "developer",
            "updt_dtm": self.current_date,
            "updt_user": "developer",
            "use_at": "Y",
            "modbus_io_nm": "NULL",
            "position_note": "NULL"
        })
        level_counters[1] += 1
        
        # 38_39 시설물 처리
        if "38_39" in station_vent_data:
            vent_38_39_rows = self._generate_38_39_data(
                station, station_vent_data["38_39"], station_id, level_counters
            )
            rows.extend(vent_38_39_rows)
        
        # 40번 시설물 처리  
        if "40" in station_vent_data:
            vent_40_rows = self._generate_40_data(
                station, station_vent_data["40"], station_id, level_counters
            )
            rows.extend(vent_40_rows)
        
        return rows
    
    def _generate_38_39_data(self, station: StationInfo, vent_data: Dict, station_id: str, level_counters: Dict) -> List[Dict]:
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
                "code_dscr": "NULL",
                "level": 2,
                "sort": level_counters[2],
                "modbus_io_id": "NULL",
                "state_value": "NULL",
                "create_dtm": self.current_date,
                "create_user": "developer",
                "updt_dtm": self.current_date,
                "updt_user": "developer",
                "use_at": "Y",
                "modbus_io_nm": "NULL",
                "position_note": "NULL"
            })
            level_counters[2] += 1
            
            # 이 환기실 그룹의 Level 3 카운터 초기화
            level_3_counter = 1
            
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
                        "code_dscr": "NULL",
                        "level": 3,
                        "sort": level_3_counter,
                        "modbus_io_id": "NULL",
                        "state_value": "NULL",
                        "create_dtm": self.current_date,
                        "create_user": "developer",
                        "updt_dtm": self.current_date,
                        "updt_user": "developer",
                        "use_at": "Y",
                        "modbus_io_nm": "NULL",
                        "position_note": "NULL"
                    })
                    level_3_counter += 1
                    
                    # Level 4: 장비 (이 영역의 Level 4 카운터 초기화)
                    if sep_code in equipment_counts and area_code in equipment_counts[sep_code]:
                        level_4_counter = 1
                        equipment_rows = self._generate_equipment_data(
                            station, area_id, equipment_counts[sep_code][area_code], 
                            sep_code, area_name, level_4_counter
                        )
                        rows.extend(equipment_rows)
        
        return rows
    
    def _generate_40_data(self, station: StationInfo, vent_data: Dict, station_id: str, level_counters: Dict) -> List[Dict]:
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
            "code_dscr": "NULL",
            "level": 2,
            "sort": level_counters[2],
            "modbus_io_id": "NULL",
            "state_value": "NULL",
            "create_dtm": self.current_date,
            "create_user": "developer",
            "updt_dtm": self.current_date,
            "updt_user": "developer",
            "use_at": "Y",
            "modbus_io_nm": "NULL",
            "position_note": "NULL"
        })
        level_counters[2] += 1
        
        separators = vent_data.get("separators", [])
        areas = vent_data.get("areas", {})
        equipment_counts = vent_data.get("equipment_counts", {})
        
        # 본선환기 그룹의 Level 3 카운터 초기화
        level_3_counter = 1
        
        # Level 3: 상선/하선 구분
        for separator in separators:
            sep_code = separator["code"]
            sep_name = separator["name"]
            
            # Level 4: 송풍기들 (이 방향의 Level 4 카운터 초기화)
            level_4_counter = 1
            if sep_code in equipment_counts:
                for area_code, equipment in equipment_counts[sep_code].items():
                    if "송풍기" in equipment:
                        # 영역 이름 찾기
                        area_name = area_code
                        if sep_code in areas:
                            for area_info in areas[sep_code]:
                                if area_info["code"] == area_code:
                                    area_name = area_info["name"]
                                    break
                        
                        # Level 3: 영역별 배기 그룹
                        direction_name = f"본선 배기 ({sep_name})"
                        direction_id = f"{ml_group_id}_{sep_code}_{area_code}"
                        
                        rows.append({
                            "group_cl": "FCLTS-SUB-GR",
                            "group_at": "D",
                            "station_id": station_id,
                            "code_id": direction_id,
                            "parent_id": ml_group_id,
                            "code_name": direction_name,
                            "code_dscr": "NULL",
                            "level": 3,
                            "sort": level_3_counter,
                            "modbus_io_id": "NULL",
                            "state_value": "NULL",
                            "create_dtm": self.current_date,
                            "create_user": "developer",
                            "updt_dtm": self.current_date,
                            "updt_user": "developer",
                            "use_at": "Y",
                            "modbus_io_nm": "NULL",
                            "position_note": "NULL"
                        })
                        level_3_counter += 1
                        
                        fan_count = equipment["송풍기"]
                        for i in range(1, fan_count + 1):
                            fan_id = f"{direction_id}_BRZ{i}"
                            fan_name = f"송풍기{i}호"
                            fan_desc = f"본선{sep_name} 배기 {area_name} 송풍기{i}호"
                            
                            rows.append({
                                "group_cl": f"VENT_ML_{sep_code}",
                                "group_at": "N",
                                "station_id": station_id,
                                "code_id": fan_id,
                                "parent_id": direction_id,
                                "code_name": fan_name,
                                "code_dscr": fan_desc,
                                "level": 4,
                                "sort": level_4_counter,
                                "modbus_io_id": "NULL",
                                "state_value": "NULL",
                                "create_dtm": self.current_date,
                                "create_user": "developer",
                                "updt_dtm": self.current_date,
                                "updt_user": "developer",
                                "use_at": "Y",
                                "modbus_io_nm": "NULL",
                                "position_note": "NULL"
                            })
                            level_4_counter += 1
            
        return rows
    
    def _generate_equipment_data(self, station: StationInfo, parent_id: str, equipment: Dict, 
                               sep_code: str, area_name: str, level_4_counter: int) -> List[Dict]:
        """장비 데이터 생성"""
        rows = []
        current_sort = level_4_counter
        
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
                
                # station_id를 올바르게 생성 (parent_id에서 추출)
                parts = parent_id.split("_")
                correct_station_id = f"{parts[0]}_STATION_{parts[1]}"
                
                rows.append({
                    "group_cl": f"VENT-{sep_code}",
                    "group_at": "N",
                    "station_id": correct_station_id,
                    "code_id": equipment_id,
                    "parent_id": parent_id,
                    "code_name": equipment_name,
                    "code_dscr": equipment_desc,
                    "level": 4,
                    "sort": current_sort,
                    "modbus_io_id": "NULL",
                    "state_value": "NULL",
                    "create_dtm": self.current_date,
                    "create_user": "developer",
                    "updt_dtm": self.current_date,
                    "updt_user": "developer",
                    "use_at": "Y",
                    "modbus_io_nm": "NULL",
                    "position_note": "NULL"
                })
                current_sort += 1
        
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
            # 헤더 작성
            header_line = ','.join([f'"{field}"' for field in fieldnames])
            csvfile.write(header_line + '\n')
            
            # 데이터 작성
            for row in rows:
                csv_row = []
                for field in fieldnames:
                    value = row[field]
                    # level과 sort는 숫자형으로 처리 (따옴표 없음)
                    if field in ['level', 'sort']:
                        csv_row.append(str(value))
                    # NULL 값들은 따옴표 없이 처리
                    elif value == "NULL":
                        csv_row.append("NULL")
                    # 나머지는 따옴표로 감싸기
                    else:
                        csv_row.append(f'"{value}"')
                
                data_line = ','.join(csv_row)
                csvfile.write(data_line + '\n')