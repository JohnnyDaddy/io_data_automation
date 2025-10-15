"""
Excel 파일 처리 및 분석 모듈
"""

import pandas as pd
from pathlib import Path
from typing import Dict, List, Any, Optional
from loguru import logger

class ExcelProcessor:
    """Excel 파일을 읽고 처리하는 클래스"""
    
    def __init__(self, file_path: str):
        """
        Args:
            file_path: Excel 파일 경로
        """
        self.file_path = Path(file_path)
        self.workbook_data: Dict[str, pd.DataFrame] = {}
        self.sheet_names: List[str] = []
        
    def load_excel(self, required_sheets: Optional[List[str]] = None) -> bool:
        """
        Excel 파일을 로드하여 필요한 시트만 읽어옵니다.
        
        Args:
            required_sheets: 로드할 시트 목록 (None이면 모든 시트 로드)
        
        Returns:
            bool: 성공 여부
        """
        try:
            # Excel 파일의 모든 시트 이름 가져오기
            excel_file = pd.ExcelFile(self.file_path)
            self.sheet_names = excel_file.sheet_names
            
            logger.info(f"발견된 시트: {self.sheet_names}")
            
            # 로드할 시트 결정
            sheets_to_load = required_sheets if required_sheets else self.sheet_names
            
            # 필요한 시트만 로드
            for sheet_name in sheets_to_load:
                if sheet_name in self.sheet_names:
                    try:
                        df = pd.read_excel(self.file_path, sheet_name=sheet_name)
                        self.workbook_data[sheet_name] = df
                        logger.info(f"시트 '{sheet_name}' 로드 완료: {df.shape}")
                    except Exception as e:
                        logger.error(f"시트 '{sheet_name}' 로드 실패: {e}")
                        continue
                else:
                    logger.warning(f"요청된 시트 '{sheet_name}'를 찾을 수 없습니다")
            
            return len(self.workbook_data) > 0
            
        except Exception as e:
            logger.error(f"Excel 파일 로드 실패: {e}")
            return False
    
    def get_sheet_data(self, sheet_name: str) -> Optional[pd.DataFrame]:
        """
        특정 시트의 데이터를 반환합니다.
        
        Args:
            sheet_name: 시트 이름
            
        Returns:
            DataFrame 또는 None
        """
        return self.workbook_data.get(sheet_name)
    
    def analyze_structure(self) -> Dict[str, Any]:
        """
        Excel 파일의 구조를 분석합니다.
        
        Returns:
            분석 결과 딕셔너리
        """
        analysis = {
            "file_path": str(self.file_path),
            "sheet_count": len(self.sheet_names),
            "sheet_names": self.sheet_names,
            "sheets_analysis": {}
        }
        
        for sheet_name, df in self.workbook_data.items():
            sheet_analysis = {
                "rows": df.shape[0],
                "columns": df.shape[1],
                "column_names": df.columns.tolist(),
                "sample_data": df.head(3).to_dict('records') if not df.empty else [],
                "data_types": df.dtypes.to_dict()
            }
            analysis["sheets_analysis"][sheet_name] = sheet_analysis
            
        return analysis
    
    def get_guidelines_sheet(self) -> Optional[pd.DataFrame]:
        """작업자 유의사항 시트를 반환합니다 (첫 번째 시트)"""
        if self.sheet_names:
            return self.get_sheet_data(self.sheet_names[0])
        return None
    
    def get_facility_types_sheet(self) -> Optional[pd.DataFrame]:
        """시설물 유형 시트를 반환합니다 (두 번째 시트)"""
        if len(self.sheet_names) > 1:
            return self.get_sheet_data(self.sheet_names[1])
        return None
    
    def get_station_metadata_sheet(self) -> Optional[pd.DataFrame]:
        """역사별 메타데이터 시트를 반환합니다 (세 번째 시트)"""
        if len(self.sheet_names) > 2:
            return self.get_sheet_data(self.sheet_names[2])
        return None
    
    def get_facility_io_sheets(self) -> Dict[str, pd.DataFrame]:
        """시설물별 IO 시트들을 반환합니다 (네 번째 시트부터)"""
        facility_sheets = {}
        if len(self.sheet_names) > 3:
            for sheet_name in self.sheet_names[3:]:
                facility_sheets[sheet_name] = self.workbook_data[sheet_name]
        return facility_sheets