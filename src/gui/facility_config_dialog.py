"""
시설물 설정 대화상자
시설물별 약칭, 개수, 부속시설물 설정을 위한 GUI
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Dict, List, Tuple, Optional
import json
from pathlib import Path

class FacilityConfigDialog:
    """시설물 설정 대화상자"""
    
    def __init__(self, parent, facility_types: Dict[str, str], selected_stations: Dict):
        self.parent = parent
        self.facility_types = facility_types  # {code_str: name}
        self.selected_stations = selected_stations  # {station_key: station_info}
        self.result = None
        
        # 설정 저장용
        self.facility_abbreviations = {}
        self.facility_counts = {}  # {facility_type_str: {station: count}}
        self.sub_facility_counts = {}  # {facility_type_str: count}
        
        # 기본 약칭 로드
        self._load_default_abbreviations()
        
        # 저장된 개수 설정 로드
        self._load_facility_counts()
        
        self._create_dialog()
        
    def _load_default_abbreviations(self):
        """기본 약칭 설정 로드"""
        config_file = Path("config/facility_abbreviations.json")
        
        if config_file.exists():
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    saved_abbr = json.load(f)
                    # 저장된 약칭 정보 로드 (53번 포함)
                    self.facility_abbreviations.update(saved_abbr)
            except:
                pass
        
        # 기본값들 (시설물 유형별 약칭 - 사용자 정의)
        defaults = {
            # 온도 관련
            "07": "TEMP_PF",           # 역사환경 승강장 온도
            "08": "TEMP_WR",           # 역사환경 대합실 온도
            "09": "TEMP_OUT",          # 역사환경 외기 온도
            "44": "TEMP_PF2",         # 승강장 온도2
            "45": "TEMP_WR2",         # 대합실 온도2
            "46": "TEMP_TE",          # 터널 온도
            "47": "TEMP_TE2",         # 터널 온도2
            
            # 공기질 관련
            "10": "UFD",              # 역사환경 초미세먼지
            "24": "AIR_CLEANER_",     # 공기청정기 (동적 생성: UP/DOWN + 순번)
            "25": "AIR_SENSOR_",      # 공기센서 (동적 생성: UP/DOWN + 순번)
            "26": "AIR_CLEANER_COMMON", # 공통 공기청정기
            
            # 안전 시설
            "11": "FIRE_",            # 화재감지기 (동적 생성: FIRE_{순번})
            
            # 교통 시설
            "12": "EL_",              # 승강기 (동적 생성: EL_{순번})
            "13": "ES_",              # 에스컬레이터 (동적 생성: ES_{순번})
            
            # 탱크 관련
            "14": "TANK_CTR",         # 탱크 제어
            "15": "TANK_WATER",       # 물탱크
            "16": "TANK_FIRE",        # 소방탱크
            "17": "TANK_SEWAGE",      # 오수탱크 (동적 생성: + 순번)
            
            # 배수 시설
            "18": "STATION_TANK_DRAIN_CTR",  # 역사배수조 제어
            "19": "STATION_TANK_DRAIN",      # 역사배수조 (동적 생성: + 순번)
            "20": "MAIN_TANK_DRAIN_CTR",     # 본선배수조 제어
            "21": "MAIN_TANK_DRAIN",         # 본선배수조 (동적 생성: + 순번)
            "22": "CONN_TANK_DRAIN_CTR",     # 연결통로배수조 제어
            "23": "CONN_TANK_DRAIN",         # 연결통로배수조 (동적 생성: + 순번)
            
            # PSD 관련
            "32": "PSD_UP_RAIL_DOOR_",       # 상행선 철도 도어 (동적 생성: + L/R)
            "33": "PSD_DOWN_RAIL_DOOR_",     # 하행선 철도 도어 (동적 생성: + L/R)
            "34": "PSD_UP_",                 # 상행선 PSD (동적 생성: 대순번_소순번)
            "35": "PSD_DOWN_",               # 하행선 PSD (동적 생성: 대순번_소순번)
            "36": "PSD_COMMON_UP",           # 상행선 공통 PSD
            "37": "PSD_COMMON_DOWN",         # 하행선 공통 PSD
            
            # 환기 시설
            "38": "VENT_",                   # 환기 급기 (동적 생성: {A~E}_{영역}_AIR)
            "39": "VENT_",                   # 환기 배기 (동적 생성: {A~E}_{영역}_EXH)
            "40": "VENT_ML_",                # 본선환기 (동적 생성: UP/DN_AIR1_BRZ1)
            
            # 제어 관련
            "41": "CONTROL_PANEL",           # 제어반
            "49": "SHUTTER_CONTROLLER",      # 셔터 컨트롤러 (동적 생성: + 순번)
            "50": "MODEM",                   # 모뎀 (동적 생성: EQUIP_/LIGHT_ + 순번)
            "51": "FLOOD_BARRIER_",          # 차수판 (동적 생성: + 순번)
            "52": "TANK_SEWAGE_VENT",        # 오수탱크실환기
            "53": "EL_TANK_DRAIN"                 # EL집수정 (동적 생성: + 순번)
        }
        
        for code, abbr in defaults.items():
            if code not in self.facility_abbreviations:
                self.facility_abbreviations[code] = abbr
    
    def _save_abbreviations(self):
        """약칭 설정 저장"""
        config_dir = Path("config")
        config_dir.mkdir(exist_ok=True)
        
        config_file = config_dir / "facility_abbreviations.json"
        
        try:
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(self.facility_abbreviations, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"약칭 설정 저장 실패: {e}")
    
    def _load_facility_counts(self):
        """시설물 개수 설정 로드"""
        config_file = Path("config/facility_counts.json")
        
        if config_file.exists():
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    saved_counts = json.load(f)
                    # 키를 문자열로 처리
                    for str_code, station_counts in saved_counts.items():
                        self.facility_counts[str_code] = station_counts
            except Exception as e:
                print(f"개수 설정 로드 실패: {e}")
    
    def _save_facility_counts(self):
        """시설물 개수 설정 저장"""
        config_dir = Path("config")
        config_dir.mkdir(exist_ok=True)
        
        config_file = config_dir / "facility_counts.json"
        
        try:
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(self.facility_counts, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"개수 설정 저장 실패: {e}")
    
    def _create_dialog(self):
        """대화상자 생성"""
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("시설물 설정")
        self.dialog.geometry("800x600")
        self.dialog.transient(self.parent)
        self.dialog.grab_set()
        
        # 메인 프레임
        main_frame = ttk.Frame(self.dialog, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 제목
        title_label = ttk.Label(
            main_frame,
            text="🏗️ 시설물 설정",
            font=("Arial", 14, "bold")
        )
        title_label.pack(pady=(0, 10))
        
        # 설명
        desc_label = ttk.Label(
            main_frame,
            text="각 시설물의 약칭과 역사별 개수를 설정해주세요.",
            font=("Arial", 9)
        )
        desc_label.pack(pady=(0, 10))
        
        # 노트북 (탭) 생성
        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 1. 역사별 개수 설정 탭
        self._create_count_tab(notebook)
        
        # 2. 부속시설물 설정 탭
        self._create_sub_facility_tab(notebook)
        
        # 3. 약칭 설정 탭
        self._create_abbreviation_tab(notebook)
        
        # 버튼 프레임
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        ttk.Button(button_frame, text="확인", command=self._ok_clicked).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(button_frame, text="취소", command=self._cancel_clicked).pack(side=tk.RIGHT)
        
    def _create_abbreviation_tab(self, notebook):
        """약칭 설정 탭 생성"""
        abbr_frame = ttk.Frame(notebook)
        notebook.add(abbr_frame, text="약칭 설정")
        
        # 스크롤 가능한 프레임
        canvas = tk.Canvas(abbr_frame)
        scrollbar = ttk.Scrollbar(abbr_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # 헤더
        ttk.Label(scrollable_frame, text="시설물 유형", font=("Arial", 10, "bold")).grid(row=0, column=0, padx=5, pady=5, sticky=tk.W)
        ttk.Label(scrollable_frame, text="약칭 (영문)", font=("Arial", 10, "bold")).grid(row=0, column=1, padx=5, pady=5, sticky=tk.W)
        
        self.abbr_entries = {}
        
        row_idx = 1
        for code, name in self.facility_types.items():
            # 시설물 이름
            ttk.Label(scrollable_frame, text=f"{name} ({code})").grid(row=row_idx, column=0, padx=5, pady=2, sticky=tk.W)
            
            # 약칭 입력
            abbr_var = tk.StringVar(value=self.facility_abbreviations.get(code, ""))
            entry = ttk.Entry(scrollable_frame, textvariable=abbr_var, width=20)
            entry.grid(row=row_idx, column=1, padx=5, pady=2)
            
            self.abbr_entries[code] = abbr_var
            row_idx += 1
    
    def _create_count_tab(self, notebook):
        """개수 설정 탭 생성"""
        count_frame = ttk.Frame(notebook)
        notebook.add(count_frame, text="역사별 개수")
        
        # 디버깅: 전달받은 데이터 확인
        print(f"DEBUG: selected_stations 개수: {len(self.selected_stations)}")
        print(f"DEBUG: selected_stations 내용: {self.selected_stations}")
        print(f"DEBUG: facility_types 개수: {len(self.facility_types)}")
        print(f"DEBUG: facility_types 타입: {type(list(self.facility_types.keys())[0] if self.facility_types else 'Empty')}")
        
        # 설명
        ttk.Label(
            count_frame,
            text="각 역사에 설치된 시설물의 개수를 입력하세요. (0이면 해당 시설물 제외)",
            font=("Arial", 9)
        ).pack(pady=5)
        
        # 스크롤 가능한 프레임
        canvas = tk.Canvas(count_frame)
        scrollbar = ttk.Scrollbar(count_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind(
            "<Configure>",
            lambda e: canvas.configure(scrollregion=canvas.bbox("all"))
        )
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # 헤더 생성
        ttk.Label(scrollable_frame, text="시설물", font=("Arial", 10, "bold")).grid(row=0, column=0, padx=5, pady=5)
        
        for col_idx, (station_key, station_info) in enumerate(self.selected_stations.items(), 1):
            # 표시는 역사명으로, 실제 키는 호선_약칭
            display_name = f"{station_info.station_name}({station_info.line_number}호선)"
            ttk.Label(scrollable_frame, text=display_name, font=("Arial", 10, "bold")).grid(row=0, column=col_idx, padx=5, pady=5)
        
        self.count_entries = {}
        
        # 각 시설물별 역사별 개수 입력
        row_idx = 1
        for code, name in self.facility_types.items():
            # 시설물 이름 (전체 표시)
            ttk.Label(scrollable_frame, text=name).grid(row=row_idx, column=0, padx=5, pady=2, sticky=tk.W)
            
            self.count_entries[code] = {}
            
            for col_idx, (station_key, station_info) in enumerate(self.selected_stations.items(), 1):
                # 저장된 값이 있으면 사용, 없으면 기본값 1개
                saved_value = 1
                if code in self.facility_counts and station_key in self.facility_counts[code]:
                    saved_value = self.facility_counts[code][station_key]
                
                count_var = tk.IntVar(value=saved_value)
                spinbox = tk.Spinbox(
                    scrollable_frame, 
                    from_=0, 
                    to=999, 
                    textvariable=count_var, 
                    width=5
                )
                spinbox.grid(row=row_idx, column=col_idx, padx=5, pady=2)
                
                self.count_entries[code][station_key] = count_var
            
            row_idx += 1
    
    def _create_sub_facility_tab(self, notebook):
        """부속시설물 설정 탭 생성"""
        sub_frame = ttk.Frame(notebook)
        notebook.add(sub_frame, text="부속시설물 설정")
        
        # 설명
        ttk.Label(
            sub_frame,
            text="물탱크, 배수조류 시설물의 부속시설물(펌프) 개수를 설정하세요.",
            font=("Arial", 9)
        ).pack(pady=5)
        
        # 부속시설물이 있는 시설물들만 표시
        sub_facilities = {"15": "물탱크", "19": "역사배수조", "21": "본선배수조", "23": "연결통로배수조"}
        
        self.sub_count_entries = {}
        
        for code, name in sub_facilities.items():
            if code in self.facility_types:
                frame = ttk.LabelFrame(sub_frame, text=name, padding="10")
                frame.pack(fill=tk.X, pady=5)
                
                ttk.Label(frame, text="부속시설물(펌프) 개수:").pack(side=tk.LEFT)
                
                count_var = tk.IntVar(value=2)  # 기본값 2개
                spinbox = tk.Spinbox(frame, from_=0, to=50, textvariable=count_var, width=5)
                spinbox.pack(side=tk.LEFT, padx=(10, 0))
                
                self.sub_count_entries[code] = count_var
    
    def _ok_clicked(self):
        """확인 버튼 클릭"""
        try:
            # 약칭 수집 (현재 facility_types에 있는 것만)
            for code, var in self.abbr_entries.items():
                # facility_types에 없는 코드는 건너뛰기 (53번 등)
                if code not in self.facility_types:
                    continue
                    
                abbr = var.get().strip().upper()
                if not abbr:
                    messagebox.showerror("오류", f"시설물 유형 {code}의 약칭을 입력해주세요.")
                    return
                
                # 영문, 숫자, 언더스코어만 허용
                if not abbr.replace('_', '').isalnum():
                    messagebox.showerror("오류", f"약칭은 영문, 숫자, 언더스코어만 사용 가능합니다: {abbr}")
                    return
                
                self.facility_abbreviations[code] = abbr
            
            # 개수 수집
            for code, station_vars in self.count_entries.items():
                self.facility_counts[code] = {}
                for station, var in station_vars.items():
                    self.facility_counts[code][station] = var.get()
            
            # 부속시설물 개수 수집
            for code, var in self.sub_count_entries.items():
                self.sub_facility_counts[code] = var.get()
            
            # 약칭 설정 저장
            self._save_abbreviations()
            
            # 개수 설정 저장
            self._save_facility_counts()
            
            self.result = {
                'abbreviations': self.facility_abbreviations,
                'counts': self.facility_counts,
                'sub_counts': self.sub_facility_counts
            }
            
            self.dialog.destroy()
            
        except Exception as e:
            messagebox.showerror("오류", f"설정 저장 중 오류가 발생했습니다: {e}")
    
    def _cancel_clicked(self):
        """취소 버튼 클릭"""
        self.result = None
        self.dialog.destroy()
    
    def show(self):
        """대화상자 표시 및 결과 반환"""
        self.dialog.wait_window()
        return self.result