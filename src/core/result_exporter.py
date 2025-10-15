"""
결과물 내보내기 모듈
시설물별, IO 메타데이터별로 분리된 Excel 파일 생성
"""

import pandas as pd
from pathlib import Path
from typing import List, Dict, Optional
from datetime import datetime
from loguru import logger

from ..models.data_models import IOMetadata, StationInfo, FacilityType

class ResultExporter:
    """결과물 내보내기 클래스"""
    
    def __init__(self):
        self.output_dir = Path("output")
        self.output_dir.mkdir(exist_ok=True)
        
    def export_facilities_metadata(
        self, 
        facilities: Dict[int, FacilityType],
        stations: Dict[str, StationInfo],
        output_path: Optional[str] = None
    ) -> str:
        """
        시설물 메타데이터 Excel 파일 생성
        
        Args:
            facilities: 시설물 유형 딕셔너리
            stations: 역사 정보 딕셔너리
            output_path: 출력 파일 경로 (선택사항)
            
        Returns:
            생성된 파일 경로
        """
        if not output_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_path = self.output_dir / f"시설물_메타데이터_{timestamp}.xlsx"
        
        try:
            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                # 시설물 유형 시트
                facility_data = []
                for code, facility in facilities.items():
                    facility_data.append({
                        '시설물코드': code,
                        '시설물유형': facility.name,
                        '설명': facility.description or ""
                    })
                
                facility_df = pd.DataFrame(facility_data)
                facility_df.to_excel(writer, sheet_name='시설물유형', index=False)
                
                # 역사 정보 시트
                station_data = []
                for code, station in stations.items():
                    station_data.append({
                        '호선': station.line_number,
                        '역사명': station.station_name,
                        '역사약칭': station.station_abbr,
                        '역사코드': station.station_code,
                        'PLC_Slave_ID': station.plc_slave_id,
                        '시설물_UUID': station.facility_uuid
                    })
                
                station_df = pd.DataFrame(station_data)
                station_df.to_excel(writer, sheet_name='역사정보', index=False)
                
                # 요약 정보 시트
                summary_data = [{
                    '생성일시': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    '시설물유형수': len(facilities),
                    '역사수': len(stations),
                    '생성툴': 'PLC IO 메타데이터 자동화 도구 v1.0'
                }]
                
                summary_df = pd.DataFrame(summary_data)
                summary_df.to_excel(writer, sheet_name='생성정보', index=False)
            
            logger.info(f"시설물 메타데이터 파일 생성 완료: {output_path}")
            return str(output_path)
            
        except Exception as e:
            logger.error(f"시설물 메타데이터 파일 생성 실패: {e}")
            raise

    def export_io_metadata(
        self, 
        io_metadata_list: List[IOMetadata],
        selected_stations: List[str],
        selected_facilities: List[int],
        output_path: Optional[str] = None
    ) -> str:
        """
        IO 메타데이터 Excel 파일 생성
        
        Args:
            io_metadata_list: IO 메타데이터 목록
            selected_stations: 선택된 역사 목록
            selected_facilities: 선택된 시설물 유형 목록
            output_path: 출력 파일 경로 (선택사항)
            
        Returns:
            생성된 파일 경로
        """
        if not output_path:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            stations_str = "_".join(selected_stations[:3])  # 처음 3개 역사만 파일명에 포함
            if len(selected_stations) > 3:
                stations_str += f"_외{len(selected_stations)-3}개"
            output_path = self.output_dir / f"IO_메타데이터_{stations_str}_{timestamp}.xlsx"
        
        try:
            with pd.ExcelWriter(output_path, engine='openpyxl') as writer:
                # 전체 IO 메타데이터 시트
                io_data = []
                for io in io_metadata_list:
                    io_data.append({
                        '시설물명': io.fclts_nm,
                        '시설물유형': io.fclts_typ,
                        'IO명': io.io_nm,
                        'IO속성': io.io_attr,
                        'IO타입': io.io_type,
                        'IO값유형': io.io_value_type,
                        '단위': io.unit,
                        '설명': io.description,
                        'PLC주소': io.plc_address,
                        '역사코드': io.station_code,
                        '시스템ID': io.system_id
                    })
                
                io_df = pd.DataFrame(io_data)
                io_df.to_excel(writer, sheet_name='전체_IO_메타데이터', index=False)
                
                # 역사별 시트 생성
                for station_code in selected_stations:
                    station_ios = [io for io in io_metadata_list if io.station_code == station_code]
                    if station_ios:
                        station_data = []
                        for io in station_ios:
                            station_data.append({
                                '시설물명': io.fclts_nm,
                                '시설물유형': io.fclts_typ,
                                'IO명': io.io_nm,
                                'IO속성': io.io_attr,
                                'IO타입': io.io_type,
                                'PLC주소': io.plc_address
                            })
                        
                        station_df = pd.DataFrame(station_data)
                        # 시트 이름 길이 제한 (Excel 시트 이름은 31자 제한)
                        sheet_name = station_code[:30] if len(station_code) > 30 else station_code
                        station_df.to_excel(writer, sheet_name=f'역사_{sheet_name}', index=False)
                
                # 시설물별 시트 생성
                for facility_code in selected_facilities:
                    facility_ios = [io for io in io_metadata_list if io.fclts_typ == facility_code]
                    if facility_ios:
                        facility_data = []
                        for io in facility_ios:
                            facility_data.append({
                                '역사코드': io.station_code,
                                '시설물명': io.fclts_nm,
                                'IO명': io.io_nm,
                                'IO속성': io.io_attr,
                                'IO타입': io.io_type,
                                'PLC주소': io.plc_address
                            })
                        
                        facility_df = pd.DataFrame(facility_data)
                        sheet_name = f'시설물_{facility_code}'
                        facility_df.to_excel(writer, sheet_name=sheet_name, index=False)
                
                # 생성 정보 시트
                generation_info = [{
                    '생성일시': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    '대상역사': ', '.join(selected_stations),
                    '대상시설물': ', '.join(map(str, selected_facilities)),
                    '총IO개수': len(io_metadata_list),
                    '생성툴': 'PLC IO 메타데이터 자동화 도구 v1.0',
                    '주의사항': '이 파일은 자동 생성된 파일입니다. 원본 Excel 파일과는 별개입니다.'
                }]
                
                info_df = pd.DataFrame(generation_info)
                info_df.to_excel(writer, sheet_name='생성정보', index=False)
            
            logger.info(f"IO 메타데이터 파일 생성 완료: {output_path}")
            logger.info(f"총 {len(io_metadata_list)}개 IO 메타데이터 포함")
            return str(output_path)
            
        except Exception as e:
            logger.error(f"IO 메타데이터 파일 생성 실패: {e}")
            raise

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