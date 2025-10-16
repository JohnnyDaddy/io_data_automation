"""
시설물 설정 대화상자 테스트
"""
import tkinter as tk
from tkinter import ttk
import sys
import os

# 프로젝트 루트를 Python 경로에 추가
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.gui.facility_config_dialog_simple import FacilityConfigDialogSimple

class StationInfo:
    def __init__(self, line_number, station_name):
        self.line_number = line_number
        self.station_name = station_name

def test_facility_dialog():
    """시설물 설정 대화상자 테스트"""
    root = tk.Tk()
    root.withdraw()  # 메인 창 숨기기
    
    # 테스트용 데이터
    facility_types = {
        "38": "환기실 급기",
        "39": "환기실 배기", 
        "40": "본선환기",
        "07": "역사환경 승강장 온도",
        "08": "역사환경 대합실 온도"
    }
    
    selected_stations = {
        "1_BNG": StationInfo("1", "방배"),
        "1_SRP": StationInfo("1", "서래풀")
    }
    
    # 대화상자 실행 (간단 버전)
    dialog = FacilityConfigDialogSimple(root, facility_types, selected_stations)
    result = dialog.show()
    
    if result:
        print("설정 결과:")
        print(f"약칭: {result.get('abbreviations', {})}")
        print(f"환기시설 구조: {result.get('ventilation_structures', {})}")
    else:
        print("설정이 취소되었습니다.")
    
    root.destroy()

if __name__ == "__main__":
    test_facility_dialog()