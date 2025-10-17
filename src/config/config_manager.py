"""
시설물 설정 관리 클래스
"""

import json
from pathlib import Path
from typing import Dict, Any, Optional, Tuple
from loguru import logger

from ..config.constants import FilePaths


class ConfigManager:
    """시설물 설정 관리"""
    
    def __init__(self):
        self.config_dir = Path(FilePaths.CONFIG_DIR)
        self.config_dir.mkdir(exist_ok=True)
        
    def load_facility_config(self) -> Optional[Dict[str, Any]]:
        """저장된 시설물 설정 자동 로드"""
        try:
            # 설정 파일들 확인
            required_files = [
                FilePaths.FACILITY_ABBREVIATIONS,
                FilePaths.FACILITY_COUNTS, 
                FilePaths.VENTILATION_STRUCTURES
            ]
            
            missing_files = []
            for file_name in required_files:
                if not (self.config_dir / file_name).exists():
                    missing_files.append(file_name)
            
            if missing_files:
                logger.info(f"일부 설정 파일이 누락됨: {', '.join(missing_files)}")
                return None
            
            # 설정 파일들 로드
            config_data = {}
            
            # 1. 시설물 개수 설정 로드
            with open(self.config_dir / FilePaths.FACILITY_COUNTS, 'r', encoding='utf-8') as f:
                config_data['counts'] = json.load(f)
            
            # 2. 시설물 약칭 설정 로드  
            with open(self.config_dir / FilePaths.FACILITY_ABBREVIATIONS, 'r', encoding='utf-8') as f:
                config_data['abbreviations'] = json.load(f)
            
            # 3. 환기시설 구조 설정 로드
            with open(self.config_dir / FilePaths.VENTILATION_STRUCTURES, 'r', encoding='utf-8') as f:
                config_data['ventilation_structures'] = json.load(f)
            
            # 기본 구조 설정
            config_data['sub_counts'] = {}  # 부속시설물 개수
            config_data['air_cleaner_counts'] = {}  # 24번 시설물 상선/하선
            config_data['individual_sub_counts'] = {}  # 개별 부속시설물
            
            logger.info("저장된 시설물 설정을 자동으로 로드했습니다!")
            
            # 설정된 역사와 시설물 정보 표시
            if 'counts' in config_data:
                total_facilities = len(config_data['counts'])
                stations_with_settings = set()
                for facility_type, station_counts in config_data['counts'].items():
                    stations_with_settings.update([k for k, v in station_counts.items() if v > 0])
                
                logger.info(f"설정 현황: 시설물 {total_facilities}개 유형, 역사 {len(stations_with_settings)}곳")
            
            return config_data
            
        except Exception as e:
            logger.error(f"시설물 설정 자동 로드 실패: {e}")
            return None
    
    def save_facility_config(self, config_data: Dict[str, Any]):
        """시설물 설정 저장"""
        try:
            # 각 설정을 별도 파일로 저장
            if 'counts' in config_data:
                with open(self.config_dir / FilePaths.FACILITY_COUNTS, 'w', encoding='utf-8') as f:
                    json.dump(config_data['counts'], f, ensure_ascii=False, indent=2)
            
            if 'abbreviations' in config_data:
                with open(self.config_dir / FilePaths.FACILITY_ABBREVIATIONS, 'w', encoding='utf-8') as f:
                    json.dump(config_data['abbreviations'], f, ensure_ascii=False, indent=2)
            
            if 'ventilation_structures' in config_data:
                with open(self.config_dir / FilePaths.VENTILATION_STRUCTURES, 'w', encoding='utf-8') as f:
                    json.dump(config_data['ventilation_structures'], f, ensure_ascii=False, indent=2)
            
            logger.info("시설물 설정이 저장되었습니다.")
            
        except Exception as e:
            logger.error(f"시설물 설정 저장 실패: {e}")
            raise
    
    def get_station_facility_config_status(self, station_code: str) -> Tuple[bool, int]:
        """특정 역사의 시설물 설정 상태 확인 (역사코드 기준)"""
        try:
            counts_file = self.config_dir / FilePaths.FACILITY_COUNTS
            if not counts_file.exists():
                return False, 0
                
            with open(counts_file, 'r', encoding='utf-8') as f:
                counts_data = json.load(f)
            
            # 역사코드를 문자열로 변환 (JSON 키는 문자열)
            station_code_str = str(station_code)
            
            # 모든 시설물 유형에서 해당 역사의 설정 개수 합산
            total_facilities = 0
            for facility_type, station_counts in counts_data.items():
                if station_code_str in station_counts:
                    total_facilities += station_counts[station_code_str]
            
            has_config = total_facilities > 0
            
            return has_config, total_facilities
            
        except Exception as e:
            logger.error(f"역사 {station_code} 설정 상태 확인 중 오류: {e}")
            return False, 0