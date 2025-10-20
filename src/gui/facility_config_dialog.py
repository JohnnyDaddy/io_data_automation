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
    
    def __init__(self, parent, facility_types: Dict[str, str], selected_stations: Dict, existing_config=None):
        self.parent = parent
        self.facility_types = facility_types  # {code_str: name}
        self.selected_stations = selected_stations  # {station_key: station_info}
        self.result = None
        
        # 설정 저장용
        self.facility_abbreviations = {}
        self.facility_counts = {}  # {facility_type_str: {station: count}}
        self.sub_facility_counts = {}  # {facility_type_str: count}
        self.ventilation_structures = {}  # 환기시설 구조 정보
        self.individual_sub_counts = {}  # 개별 시설물별 부속시설물 개수 저장
        
        # 기존 설정 로드 (있는 경우)
        if existing_config:
            self.facility_abbreviations = existing_config.get('abbreviations', {}).copy()
            self.facility_counts = existing_config.get('counts', {}).copy()
            self.sub_facility_counts = existing_config.get('sub_counts', {}).copy()
            self.ventilation_structures = existing_config.get('ventilation_structures', {}).copy()
            self.individual_sub_counts = existing_config.get('individual_sub_counts', {}).copy()
        
        # 기본 약칭 로드
        self._load_default_abbreviations()
        
        # 저장된 개수 설정 로드
        self._load_facility_counts()
        
        # 공기청정기 상선/하선 개수 설정 로드
        self.saved_air_cleaner_counts = self._load_air_cleaner_counts()
        
        # 환기시설 구조 로드
        self._load_ventilation_structures()
        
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
    
    def _load_air_cleaner_counts(self):
        """24번 시설물(공기청정기) 상선/하선 개수 설정 로드"""
        config_file = Path("config/air_cleaner_counts.json")
        
        if config_file.exists():
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    saved_air_cleaner_counts = json.load(f)
                    return saved_air_cleaner_counts
            except Exception as e:
                print(f"공기청정기 개수 설정 로드 실패: {e}")
        
        return {}
    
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
    
    def _save_air_cleaner_counts(self, air_cleaner_counts):
        """24번 시설물(공기청정기) 상선/하선 개수 설정 저장"""
        config_dir = Path("config")
        config_dir.mkdir(exist_ok=True)
        
        config_file = config_dir / "air_cleaner_counts.json"
        
        try:
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(air_cleaner_counts, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"공기청정기 개수 설정 저장 실패: {e}")
    
    def _load_ventilation_structures(self):
        """환기시설 구조 설정 로드"""
        config_file = Path("config/ventilation_structures.json")
        
        if config_file.exists():
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    self.ventilation_structures = json.load(f)
            except Exception as e:
                print(f"환기시설 구조 로드 실패: {e}")
                self.ventilation_structures = {}
    
    def _save_ventilation_structures(self):
        """환기시설 구조 설정 저장"""
        config_dir = Path("config")
        config_dir.mkdir(exist_ok=True)
        
        config_file = config_dir / "ventilation_structures.json"
        
        try:
            with open(config_file, 'w', encoding='utf-8') as f:
                json.dump(self.ventilation_structures, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"환기시설 구조 저장 실패: {e}")
    
    def _collect_ventilation_data(self):
        """환기시설 GUI에서 현재 설정된 데이터를 수집하여 ventilation_structures에 저장"""
        try:
            # ventilation_entries에 있는 역사들만 처리 (실제로 GUI가 생성된 역사들)
            # 이렇게 하면 현재 대화상자에서 열린 역사들만 처리되어 다른 역사 설정이 변경되지 않음
            for station_key in self.ventilation_entries.keys():
                station_info = self.selected_stations.get(station_key)
                if not station_info:
                    continue
                    
                station_code = str(station_info.station_code)
                
                # ventilation_structures에 해당 역사가 없으면 기본 구조 생성
                if station_code not in self.ventilation_structures:
                    self.ventilation_structures[station_code] = {}
                
                # ventilation_entries에 있는 환기시설 유형들만 처리
                for facility_type in self.ventilation_entries[station_key].keys():
                    if facility_type not in self.ventilation_structures[station_code]:
                        # 기본 구조 생성
                        if facility_type == '38_39':
                            self.ventilation_structures[station_code][facility_type] = {
                                'separators': [
                                    {"code": "A", "name": "환기실A"}, 
                                    {"code": "B", "name": "환기실B"}, 
                                    {"code": "C", "name": "환기실C"}, 
                                    {"code": "D", "name": "환기실D"}, 
                                    {"code": "E", "name": "환기실E"}
                                ],
                                'areas': {},
                                'equipment_counts': {}
                            }
                        else:  # facility_type == '40'
                            self.ventilation_structures[station_code][facility_type] = {
                                'separators': [
                                    {"code": "UP", "name": "상선"}, 
                                    {"code": "DOWN", "name": "하선"}
                                ],
                                'areas': {},
                                'equipment_counts': {}
                            }
                    
                    # 기존 데이터 유지하면서 equipment_counts를 기반으로 areas 보완
                    facility_data = self.ventilation_structures[station_code][facility_type]
                    equipment_counts = facility_data.get('equipment_counts', {})
                    
                    # areas 초기화 (기존 구조 유지)
                    if 'areas' not in facility_data:
                        facility_data['areas'] = {}
                    
                    # equipment_counts에 있는 구분자별로 areas 생성 (사용자가 실제로 설정한 영역만)
                    for separator_code, areas_data in equipment_counts.items():
                        if separator_code not in facility_data['areas']:
                            facility_data['areas'][separator_code] = []
                        
                        # 기존 areas 목록 유지
                        existing_area_codes = [area['code'] for area in facility_data['areas'][separator_code]]
                        
                        # equipment_counts에 있는 영역을 areas에 추가 (사용자가 설정한 것만)
                        for area_code in areas_data.keys():
                            if area_code not in existing_area_codes:
                                area_name = self._get_area_name(area_code)
                                facility_data['areas'][separator_code].append({
                                    "code": area_code,
                                    "name": area_name
                                })
                    
                    # 주의: 기본 AREA1 자동 생성 제거 - 사용자가 실제로 추가한 영역만 저장
                
        except Exception as e:
            print(f"환기시설 데이터 수집 중 오류: {e}")
            
    def _get_area_name(self, area_code: str) -> str:
        """영역 코드에 대응하는 한국어 이름을 반환"""
        area_name_map = {
            "AREA1": "영역1",
            "PLF": "승강장", 
            "WAIT": "대합실",
            "WORK": "역무실",
            "FUNC": "기능실",
            "TOILET": "화장실"
        }
        return area_name_map.get(area_code, area_code)

    def _create_dialog(self):
        """대화상자 생성"""
        self.dialog = tk.Toplevel(self.parent)
        self.dialog.title("시설물 설정")
        # 화면 크기에 따라 동적으로 크기 조정
        screen_width = self.dialog.winfo_screenwidth()
        screen_height = self.dialog.winfo_screenheight()
        width = min(1200, int(screen_width * 0.8))
        height = min(800, int(screen_height * 0.8))
        self.dialog.geometry(f"{width}x{height}")
        # 최소 크기 설정
        self.dialog.minsize(800, 600)
        # 대화상자를 중앙에 배치
        x = (screen_width - width) // 2
        y = (screen_height - height) // 2
        self.dialog.geometry(f"{width}x{height}+{x}+{y}")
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
        
        # 2. 환기시설 설정 탭
        self._create_ventilation_tab(notebook)
        
        # 3. 부속시설물 설정 탭
        self._create_sub_facility_tab(notebook)
        
        # 4. 약칭 설정 탭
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
        
        # 스크롤 가능한 프레임 (마우스휠 지원)
        canvas = tk.Canvas(abbr_frame)
        scrollbar = ttk.Scrollbar(abbr_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        def configure_scroll_region(event):
            canvas.configure(scrollregion=canvas.bbox("all"))
        
        def bind_mousewheel(event):
            canvas.bind_all("<MouseWheel>", on_mousewheel)
        
        def unbind_mousewheel(event):
            canvas.unbind_all("<MouseWheel>")
        
        def on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        scrollable_frame.bind("<Configure>", configure_scroll_region)
        canvas.bind('<Enter>', bind_mousewheel)
        canvas.bind('<Leave>', unbind_mousewheel)
        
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
        
        # 디버깅: 전달받은 데이터 확인 (개발 완료 후 정리됨)
        # print(f"DEBUG: selected_stations 개수: {len(self.selected_stations)}")
        # print(f"DEBUG: selected_stations 내용: {self.selected_stations}")
        # print(f"DEBUG: facility_types 개수: {len(self.facility_types)}")
        # print(f"DEBUG: facility_types 타입: {type(list(self.facility_types.keys())[0] if self.facility_types else 'Empty')}")
        
        # 설명
        ttk.Label(
            count_frame,
            text="각 역사에 설치된 시설물의 개수를 입력하세요. (0이면 해당 시설물 제외)",
            font=("Arial", 9)
        ).pack(pady=5)
        
        # 스크롤 가능한 프레임 (양방향 스크롤)
        # 스크롤 컨테이너 프레임
        scroll_frame = ttk.Frame(count_frame)
        scroll_frame.pack(fill=tk.BOTH, expand=True)
        
        # 캔버스와 스크롤바
        canvas = tk.Canvas(scroll_frame)
        v_scrollbar = ttk.Scrollbar(scroll_frame, orient="vertical", command=canvas.yview)
        h_scrollbar = ttk.Scrollbar(scroll_frame, orient="horizontal", command=canvas.xview)
        scrollable_frame = ttk.Frame(canvas)
        
        def configure_scroll_region(event):
            canvas.configure(scrollregion=canvas.bbox("all"))
        
        def bind_mousewheel(event):
            canvas.bind_all("<MouseWheel>", on_mousewheel)
        
        def unbind_mousewheel(event):
            canvas.unbind_all("<MouseWheel>")
        
        def on_mousewheel(event):
            # Shift + 마우스휠로 가로 스크롤, 일반 마우스휠로 세로 스크롤
            if event.state & 0x1:  # Shift key pressed
                canvas.xview_scroll(int(-1*(event.delta/120)), "units")
            else:
                canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        scrollable_frame.bind("<Configure>", configure_scroll_region)
        canvas.bind('<Enter>', bind_mousewheel)
        canvas.bind('<Leave>', unbind_mousewheel)
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # 스크롤바 배치
        h_scrollbar.pack(side="bottom", fill="x")
        v_scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        
        # 헤더 생성
        ttk.Label(scrollable_frame, text="시설물", font=("Arial", 10, "bold")).grid(row=0, column=0, padx=5, pady=5)
        
        for col_idx, (station_key, station_info) in enumerate(self.selected_stations.items(), 1):
            # 표시는 역사명으로, 실제 키는 호선_약칭
            display_name = f"{station_info.station_name}({station_info.line_number}호선)"
            ttk.Label(scrollable_frame, text=display_name, font=("Arial", 10, "bold")).grid(row=0, column=col_idx, padx=5, pady=5)
        
        self.count_entries = {}
        
        # 고정 수량 시설물 및 환기시설 (사용자 설정 제외)
        fixed_quantity_facilities = {
            "32", "33", "34", "35", "36", "37", "38", "39", "40", "41", "50"
        }
        
        # 각 시설물별 역사별 개수 입력
        row_idx = 1
        self.air_cleaner_entries = {}  # 24번 시설물 상선/하선 입력 저장
        
        for code, name in self.facility_types.items():
            # 고정 수량 시설물은 사용자 설정에서 제외
            if code in fixed_quantity_facilities:
                continue
            # 시설물 이름 (전체 표시)
            ttk.Label(scrollable_frame, text=name).grid(row=row_idx, column=0, padx=5, pady=2, sticky=tk.W)
            
            self.count_entries[code] = {}
            
            # 24번 시설물(공기청정기)은 상선/하선 구분 입력
            if code == "24":
                self.air_cleaner_entries[code] = {}
                for col_idx, (station_key, station_info) in enumerate(self.selected_stations.items(), 1):
                    # 프레임으로 상선/하선 입력 묶기
                    air_frame = ttk.Frame(scrollable_frame)
                    air_frame.grid(row=row_idx, column=col_idx, padx=5, pady=2)
                    
                    # 저장된 값 불러오기 (있으면 사용, 없으면 기본값 1)
                    saved_up = 1
                    saved_down = 1
                    if (code in self.saved_air_cleaner_counts and 
                        station_key in self.saved_air_cleaner_counts[code]):
                        saved_up = self.saved_air_cleaner_counts[code][station_key].get('UP', 1)
                        saved_down = self.saved_air_cleaner_counts[code][station_key].get('DOWN', 1)
                    
                    # 상선 입력
                    ttk.Label(air_frame, text="상선:", font=("Arial", 8)).pack()
                    up_var = tk.IntVar(value=saved_up)
                    up_spin = tk.Spinbox(air_frame, from_=0, to=99, textvariable=up_var, width=3)
                    up_spin.pack()
                    
                    # 하선 입력
                    ttk.Label(air_frame, text="하선:", font=("Arial", 8)).pack()
                    down_var = tk.IntVar(value=saved_down)
                    down_spin = tk.Spinbox(air_frame, from_=0, to=99, textvariable=down_var, width=3)
                    down_spin.pack()
                    
                    self.air_cleaner_entries[code][station_key] = {
                        'UP': up_var,
                        'DOWN': down_var
                    }
                    
                    # 기존 방식도 유지 (총 개수 계산용)
                    total_var = tk.IntVar(value=0)
                    self.count_entries[code][station_key] = total_var
            else:
                # 일반 시설물 처리
                for col_idx, (station_key, station_info) in enumerate(self.selected_stations.items(), 1):
                    # 저장된 값이 있으면 사용, 없으면 기본값 설정
                    # 44,45,46,47,51,53 유형은 기본값 0개, 나머지는 1개
                    default_value = 0 if code in ["44", "45", "46", "47", "51", "53"] else 1
                    saved_value = default_value
                    if code in self.facility_counts and station_key in self.facility_counts[code]:
                        saved_value = self.facility_counts[code][station_key]
                    
                    count_var = tk.IntVar(value=saved_value)
                    spinbox = tk.Spinbox(
                        scrollable_frame, 
                        from_=0, 
                        to=999, 
                        textvariable=count_var, 
                        width=5,
                        command=self._update_sub_facility_counts
                    )
                    spinbox.grid(row=row_idx, column=col_idx, padx=5, pady=2)
                    
                    # 값 변경 이벤트 바인딩 (debounced)
                    # count_var.trace('w', lambda *args: self._update_sub_facility_counts())  # 성능상 비활성화
                    
                    self.count_entries[code][station_key] = count_var
            
            row_idx += 1
    
    def _create_ventilation_tab(self, notebook):
        """환기시설 설정 탭 생성"""
        vent_frame = ttk.Frame(notebook)
        notebook.add(vent_frame, text="환기시설")
        
        # 설명
        desc_frame = ttk.Frame(vent_frame)
        desc_frame.pack(fill=tk.X, pady=5)
        
        ttk.Label(
            desc_frame,
            text="역사별 환기시설 구조를 설정합니다. (38: 급기, 39: 배기, 40: 본선환기)",
            font=("Arial", 9)
        ).pack()
        
        # 역사별 탭
        station_notebook = ttk.Notebook(vent_frame)
        station_notebook.pack(fill=tk.BOTH, expand=True, pady=5)
        
        self.ventilation_entries = {}  # 각 역사별 환기시설 설정 저장
        self.ventilation_widgets = {}  # 각 역사별 환기시설 위젯 추적용
        
        for station_key, station_info in self.selected_stations.items():
            self._create_station_ventilation_tab(station_notebook, station_key, station_info)
    
    def _create_station_ventilation_tab(self, notebook, station_key, station_info):
        """개별 역사의 환기시설 설정 탭"""
        station_frame = ttk.Frame(notebook)
        display_name = f"{station_info.station_name}({station_info.line_number}호선)"
        notebook.add(station_frame, text=display_name)
        
        # 스크롤 가능한 프레임
        canvas = tk.Canvas(station_frame)
        scrollbar = ttk.Scrollbar(station_frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        def configure_scroll_region(event):
            canvas.configure(scrollregion=canvas.bbox("all"))
        
        def bind_mousewheel(event):
            canvas.bind_all("<MouseWheel>", on_mousewheel)
        
        def unbind_mousewheel(event):
            canvas.unbind_all("<MouseWheel>")
        
        def on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        scrollable_frame.bind("<Configure>", configure_scroll_region)
        canvas.bind('<Enter>', bind_mousewheel)
        canvas.bind('<Leave>', unbind_mousewheel)
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # 환기시설 유형별 설정 섹션
        self.ventilation_entries[station_key] = {}
        self.ventilation_widgets[station_key] = {}  # 위젯 추적용
        
        # 38번+39번: 환기실 (공조기,급기,배기 통합)
        self._create_unified_facility_section(scrollable_frame, station_key, "38_39", "환기실", 
                                            [
                                                {"code": "A", "name": "환기실A"}, 
                                                {"code": "B", "name": "환기실B"}, 
                                                {"code": "C", "name": "환기실C"}, 
                                                {"code": "D", "name": "환기실D"}, 
                                                {"code": "E", "name": "환기실E"}
                                            ], 
                                            ["공조기", "급기", "배기"])
        
        # 40번: 본선환기
        self._create_facility_section(scrollable_frame, station_key, "40", "본선환기",
                                    [
                                        {"code": "UP", "name": "상선"}, 
                                        {"code": "DN", "name": "하선"}
                                    ], 
                                    ["송풍기"])
    
    def _create_unified_facility_section(self, parent, station_key, facility_type, title, available_separators, available_equipment):
        """통합 환기시설 섹션 생성 (38+39번)"""
        # 메인 프레임
        main_frame = ttk.LabelFrame(parent, text=f"{title} (38+39번)", padding="10")
        main_frame.pack(fill=tk.X, pady=5, padx=5)
        
        # 저장된 데이터 불러오기 (데이터 구조 초기화)
        if station_key not in self.ventilation_structures:
            self.ventilation_structures[station_key] = {}
        if facility_type not in self.ventilation_structures[station_key]:
            self.ventilation_structures[station_key][facility_type] = {
                "separators": [],
                "areas": {},
                "equipment_counts": {}
            }
        
        saved_data = self.ventilation_structures[station_key][facility_type]
        
        self.ventilation_entries[station_key][facility_type] = {
            "separators": [],
            "areas": {},
            "equipment_counts": {},
            "widgets": {}
        }
        
        # 구분자 설정 프레임
        sep_frame = ttk.LabelFrame(main_frame, text="구분자 설정", padding="5")
        sep_frame.pack(fill=tk.X, pady=2)
        
        # 구분자 목록 프레임 (스크롤 가능)
        sep_canvas = tk.Canvas(sep_frame, height=150)
        sep_scrollbar = ttk.Scrollbar(sep_frame, orient="vertical", command=sep_canvas.yview)
        sep_scrollable = ttk.Frame(sep_canvas)
        
        sep_canvas.create_window((0, 0), window=sep_scrollable, anchor="nw")
        sep_canvas.configure(yscrollcommand=sep_scrollbar.set)
        
        sep_canvas.pack(side="left", fill="both", expand=True)
        sep_scrollbar.pack(side="right", fill="y")
        
        # 구분자 추가 버튼
        add_sep_btn = ttk.Button(sep_frame, text="+ 구분자 추가", 
                                command=lambda: self._add_separator(station_key, facility_type))
        add_sep_btn.pack(pady=2)
        
        self.ventilation_entries[station_key][facility_type]["widgets"]["separators_frame"] = sep_scrollable
        self.ventilation_entries[station_key][facility_type]["available_equipment"] = available_equipment
        
        # 구분자별 영역 설정 프레임
        areas_frame = ttk.LabelFrame(main_frame, text="영역 및 설비 설정", padding="5")
        areas_frame.pack(fill=tk.BOTH, expand=True, pady=2)
        
        self.ventilation_entries[station_key][facility_type]["widgets"]["areas_frame"] = areas_frame
        
        # 초기 구분자 설정 생성
        self._update_separators_frame(station_key, facility_type, saved_data, available_separators)
        
        # 초기 영역 설정 생성
        self._update_areas_frame(station_key, facility_type, saved_data)

    def _create_facility_section(self, parent, station_key, facility_type, title, available_separators, available_equipment):
        """개별 환기시설 유형 섹션 생성"""
        # 메인 프레임
        main_frame = ttk.LabelFrame(parent, text=f"{title} ({facility_type}번)", padding="10")
        main_frame.pack(fill=tk.X, pady=5, padx=5)
        
        # 저장된 데이터 불러오기 (데이터 구조 초기화)
        if station_key not in self.ventilation_structures:
            self.ventilation_structures[station_key] = {}
        if facility_type not in self.ventilation_structures[station_key]:
            self.ventilation_structures[station_key][facility_type] = {
                "separators": [],
                "areas": {},
                "equipment_counts": {}
            }
        
        saved_data = self.ventilation_structures[station_key][facility_type]
        
        self.ventilation_entries[station_key][facility_type] = {
            "separators": [],
            "areas": {},
            "equipment_counts": {},
            "widgets": {}
        }
        
        # 구분자 설정 프레임
        sep_frame = ttk.LabelFrame(main_frame, text="구분자 설정", padding="5")
        sep_frame.pack(fill=tk.X, pady=2)
        
        # 구분자 목록 프레임 (스크롤 가능)
        sep_canvas = tk.Canvas(sep_frame, height=100)
        sep_scrollbar = ttk.Scrollbar(sep_frame, orient="vertical", command=sep_canvas.yview)
        sep_scrollable = ttk.Frame(sep_canvas)
        
        sep_canvas.create_window((0, 0), window=sep_scrollable, anchor="nw")
        sep_canvas.configure(yscrollcommand=sep_scrollbar.set)
        
        sep_canvas.pack(side="left", fill="both", expand=True)
        sep_scrollbar.pack(side="right", fill="y")
        
        # 구분자 추가 버튼
        add_sep_btn = ttk.Button(sep_frame, text="+ 구분자 추가", 
                                command=lambda: self._add_separator(station_key, facility_type))
        add_sep_btn.pack(pady=2)
        
        self.ventilation_entries[station_key][facility_type]["widgets"]["separators_frame"] = sep_scrollable
        self.ventilation_entries[station_key][facility_type]["available_equipment"] = available_equipment
        
        # 구분자별 영역 설정 프레임
        areas_frame = ttk.LabelFrame(main_frame, text="영역 및 설비 설정", padding="5")
        areas_frame.pack(fill=tk.BOTH, expand=True, pady=2)
        
        self.ventilation_entries[station_key][facility_type]["widgets"]["areas_frame"] = areas_frame
        
        # 초기 구분자 설정 생성
        self._update_separators_frame(station_key, facility_type, saved_data, available_separators)
        
        # 초기 영역 설정 생성
        self._update_areas_frame(station_key, facility_type, saved_data)
    
    def _add_separator(self, station_key, facility_type):
        """구분자 추가"""
        # 입력 다이얼로그
        dialog = tk.Toplevel(self.dialog)
        dialog.title("구분자 추가")
        dialog.geometry("300x150")
        dialog.transient(self.dialog)
        dialog.grab_set()
        
        # 중앙에 배치
        dialog.update_idletasks()
        x = dialog.winfo_reqwidth() // 2
        y = dialog.winfo_reqheight() // 2
        dialog.geometry(f"300x150+{x}+{y}")
        
        frame = ttk.Frame(dialog, padding="10")
        frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(frame, text="구분자 코드 (영문):").pack(anchor=tk.W)
        code_var = tk.StringVar()
        code_entry = ttk.Entry(frame, textvariable=code_var, width=20)
        code_entry.pack(fill=tk.X, pady=2)
        code_entry.focus()
        
        ttk.Label(frame, text="구분자 이름:").pack(anchor=tk.W, pady=(10, 0))
        name_var = tk.StringVar()
        name_entry = ttk.Entry(frame, textvariable=name_var, width=20)
        name_entry.pack(fill=tk.X, pady=2)
        
        def save_separator():
            code = code_var.get().strip().upper()
            name = name_var.get().strip()
            
            if not code or not name:
                messagebox.showerror("오류", "코드와 이름을 모두 입력해주세요.")
                return
            
            if not code.replace('_', '').isalnum():
                messagebox.showerror("오류", "코드는 영문, 숫자, 언더스코어만 가능합니다.")
                return
            
            # 데이터 구조 초기화 (기존 데이터 보존)
            if station_key not in self.ventilation_structures:
                self.ventilation_structures[station_key] = {}
            if facility_type not in self.ventilation_structures[station_key]:
                self.ventilation_structures[station_key][facility_type] = {
                    "separators": [],
                    "areas": {},
                    "equipment_counts": {}
                }
            
            # 개별 키가 없는 경우에만 초기화
            if "separators" not in self.ventilation_structures[station_key][facility_type]:
                self.ventilation_structures[station_key][facility_type]["separators"] = []
            if "areas" not in self.ventilation_structures[station_key][facility_type]:
                self.ventilation_structures[station_key][facility_type]["areas"] = {}
            if "equipment_counts" not in self.ventilation_structures[station_key][facility_type]:
                self.ventilation_structures[station_key][facility_type]["equipment_counts"] = {}
            
            # 구분자 정보 저장
            separator_info = {"code": code, "name": name}
            self.ventilation_structures[station_key][facility_type]["separators"].append(separator_info)
            
            # 기본 영역 추가
            self.ventilation_structures[station_key][facility_type]["areas"][code] = [{"code": "AREA1", "name": "영역1"}]
            
            # UI 업데이트
            available_separators = self.ventilation_entries[station_key][facility_type].get("default_separators", [])
            self._update_separators_frame(station_key, facility_type, 
                                        self.ventilation_structures[station_key][facility_type], 
                                        available_separators)
            self._update_areas_frame(station_key, facility_type, 
                                   self.ventilation_structures[station_key][facility_type])
            
            dialog.destroy()
        
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Button(btn_frame, text="확인", command=save_separator).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(btn_frame, text="취소", command=dialog.destroy).pack(side=tk.RIGHT)

    def _update_separators_frame(self, station_key, facility_type, data, default_separators):
        """구분자 프레임 업데이트"""
        separators_frame = self.ventilation_entries[station_key][facility_type]["widgets"]["separators_frame"]
        
        # 기존 위젯 제거
        for widget in separators_frame.winfo_children():
            widget.destroy()
        
        # 기본 구분자들 저장 (참조용)
        self.ventilation_entries[station_key][facility_type]["default_separators"] = default_separators
        
        current_separators = data.get("separators", [])
        
        # 기본 구분자가 없으면 기본값 추가
        if not current_separators:
            for sep in default_separators:
                current_separators.append(sep)
            # 실제 데이터에도 저장
            data["separators"] = current_separators
            # ventilation_structures에도 저장
            if station_key not in self.ventilation_structures:
                self.ventilation_structures[station_key] = {}
            if facility_type not in self.ventilation_structures[station_key]:
                self.ventilation_structures[station_key][facility_type] = {}
            self.ventilation_structures[station_key][facility_type]["separators"] = current_separators
        
        row_idx = 0
        for sep_info in current_separators:
            frame = ttk.Frame(separators_frame)
            frame.pack(fill=tk.X, pady=2)
            
            # 구분자 정보 표시/편집
            ttk.Label(frame, text="코드:", width=8).pack(side=tk.LEFT)
            
            code_var = tk.StringVar(value=sep_info.get("code", ""))
            code_entry = ttk.Entry(frame, textvariable=code_var, width=8)
            code_entry.pack(side=tk.LEFT, padx=2)
            
            ttk.Label(frame, text="이름:", width=8).pack(side=tk.LEFT, padx=(10, 0))
            
            name_var = tk.StringVar(value=sep_info.get("name", ""))
            name_entry = ttk.Entry(frame, textvariable=name_var, width=15)
            name_entry.pack(side=tk.LEFT, padx=2)
            
            # 변경 감지 (성능상 비활성화)
            def on_separator_edit(code_var=code_var, name_var=name_var, old_code=sep_info.get("code", "")):
                new_code = code_var.get().strip().upper()
                new_name = name_var.get().strip()
                
                if new_code and new_name:
                    # 기존 구분자 정보 업데이트
                    for i, sep in enumerate(current_separators):
                        if sep.get("code") == old_code:
                            current_separators[i] = {"code": new_code, "name": new_name}
                            
                            # 영역 데이터도 업데이트 (키 변경)
                            if old_code != new_code:
                                areas_data = data.get("areas", {})
                                equipment_data = data.get("equipment_counts", {})
                                
                                if old_code in areas_data:
                                    areas_data[new_code] = areas_data.pop(old_code)
                                if old_code in equipment_data:
                                    equipment_data[new_code] = equipment_data.pop(old_code)
                            
                            break
            
            # 성능상 trace 비활성화 - 사용자가 Enter 키를 누르거나 포커스를 잃을 때만 업데이트
            # code_var.trace('w', lambda *args, func=on_separator_edit: func())
            # name_var.trace('w', lambda *args, func=on_separator_edit: func())
            
            # 대신 포커스 이벤트 사용
            code_entry.bind('<FocusOut>', lambda e, func=on_separator_edit: func())
            name_entry.bind('<FocusOut>', lambda e, func=on_separator_edit: func())
            code_entry.bind('<Return>', lambda e, func=on_separator_edit: func())
            name_entry.bind('<Return>', lambda e, func=on_separator_edit: func())
            
            # 삭제 버튼
            if len(current_separators) > 1:  # 최소 1개는 유지
                sep_code_to_delete = sep_info.get("code", "")
                delete_btn = ttk.Button(frame, text="❌", width=3,
                          command=lambda code=sep_code_to_delete: self._remove_separator(station_key, facility_type, code))
                delete_btn.pack(side=tk.RIGHT)
            
            row_idx += 1

    def _remove_separator(self, station_key, facility_type, separator_code):
        """구분자 제거"""
        print(f"DEBUG: 구분자 제거 시도 - station: {station_key}, facility: {facility_type}, code: {separator_code}")
        
        # 데이터 구조 초기화 (없으면 생성)
        if station_key not in self.ventilation_structures:
            self.ventilation_structures[station_key] = {}
        if facility_type not in self.ventilation_structures[station_key]:
            self.ventilation_structures[station_key][facility_type] = {
                "separators": [],
                "areas": {},
                "equipment_counts": {}
            }
        
        data = self.ventilation_structures[station_key][facility_type]
        separators = data.get("separators", [])
        
        print(f"DEBUG: 제거 전 구분자 목록: {separators}")
        
        # 구분자 제거 (최소 1개는 유지)
        remaining_separators = [sep for sep in separators if sep.get("code") != separator_code]
        
        if len(remaining_separators) > 0:  # 최소 1개는 유지
            data["separators"] = remaining_separators
            
            # 관련 데이터 제거
            if separator_code in data.get("areas", {}):
                del data["areas"][separator_code]
            if separator_code in data.get("equipment_counts", {}):
                del data["equipment_counts"][separator_code]
            
            print(f"DEBUG: 제거 후 구분자 목록: {data['separators']}")
            
            # UI 업데이트
            available_separators = self.ventilation_entries[station_key][facility_type].get("default_separators", [])
            self._update_separators_frame(station_key, facility_type, data, available_separators)
            self._update_areas_frame(station_key, facility_type, data)
        else:
            print("DEBUG: 최소 1개 구분자는 유지해야 합니다")
    
    def _update_areas_frame(self, station_key, facility_type, data):
        """구분자별 영역 설정 프레임 업데이트"""
        areas_frame = self.ventilation_entries[station_key][facility_type]["widgets"]["areas_frame"]
        
        # 기존 위젯 제거
        for widget in areas_frame.winfo_children():
            widget.destroy()
        
        separators = data.get("separators", [])
        available_equipment = self.ventilation_entries[station_key][facility_type]["available_equipment"]
        
        for sep_info in separators:
            sep_code = sep_info.get("code", "") if isinstance(sep_info, dict) else str(sep_info)
            sep_name = sep_info.get("name", sep_code) if isinstance(sep_info, dict) else str(sep_info)
            
            # 구분자별 프레임
            sep_frame = ttk.LabelFrame(areas_frame, text=f"구분자: {sep_name} ({sep_code})", padding="5")
            sep_frame.pack(fill=tk.X, pady=2)
            
            # 영역 목록 프레임
            areas_list_frame = ttk.Frame(sep_frame)
            areas_list_frame.pack(fill=tk.X, pady=2)
            
            ttk.Label(areas_list_frame, text="영역 목록:", font=("Arial", 9, "bold")).pack(anchor=tk.W)
            
            # 영역 추가 버튼
            btn_frame = ttk.Frame(areas_list_frame)
            btn_frame.pack(fill=tk.X, pady=2)
            
            ttk.Button(btn_frame, text="+ 영역 추가", 
                      command=lambda s=sep_code: self._add_area(station_key, facility_type, s)).pack(side=tk.LEFT)
            
            # 영역별 설비 설정
            areas = data.get("areas", {}).get(sep_code, [{"code": "AREA1", "name": "영역1"}])
            equipment_counts = data.get("equipment_counts", {}).get(sep_code, {})
            
            for area_info in areas:
                area_code = area_info.get("code", "") if isinstance(area_info, dict) else str(area_info)
                area_name = area_info.get("name", area_code) if isinstance(area_info, dict) else str(area_info)
                
                print(f"DEBUG: 영역 UI 생성 - {sep_code}: {area_code} -> {area_name} (원본: {area_info})")
                
                area_frame = ttk.Frame(areas_list_frame)
                area_frame.pack(fill=tk.X, pady=1)
                
                # 영역명 편집 가능한 입력
                area_edit_frame = ttk.Frame(area_frame)
                area_edit_frame.pack(side=tk.LEFT)
                
                ttk.Label(area_edit_frame, text="코드:", font=("Arial", 8)).pack(side=tk.LEFT)
                area_code_var = tk.StringVar(value=area_code)
                area_code_entry = ttk.Entry(area_edit_frame, textvariable=area_code_var, width=8)
                area_code_entry.pack(side=tk.LEFT, padx=2)
                
                ttk.Label(area_edit_frame, text="이름:", font=("Arial", 8)).pack(side=tk.LEFT, padx=(5, 0))
                area_name_var = tk.StringVar(value=area_name)
                area_name_entry = ttk.Entry(area_edit_frame, textvariable=area_name_var, width=10)
                area_name_entry.pack(side=tk.LEFT, padx=2)
                
                # print(f"DEBUG: Entry 위젯 값 설정 완료 - 코드: '{area_code_var.get()}', 이름: '{area_name_var.get()}'")
                
                # 영역 정보 변경 감지 (실시간 저장) - 클로저로 변수 캡처
                # 각 영역마다 고유한 핸들러를 생성하기 위해 함수를 즉시 호출하여 클로저 생성
                def create_area_edit_handler(sep_code_captured, area_code_var_captured, area_name_var_captured, area_code_entry_captured, area_name_entry_captured):
                    # 캡처된 값들을 로컬 변수로 고정
                    local_sep_code = sep_code_captured
                    local_area_code_var = area_code_var_captured
                    local_area_name_var = area_name_var_captured
                    local_area_code_entry = area_code_entry_captured
                    local_area_name_entry = area_name_entry_captured
                    
                    # 클로저 생성 시점에서의 값 확인 (개발 완료 후 정리됨)
                    # print(f"DEBUG: 클로저 캡처 - 구분자: {local_sep_code}, 코드: '{local_area_code_var.get()}', 이름: '{local_area_name_var.get()}'")
                    captured_code = local_area_code_var.get()
                    captured_name = local_area_name_var.get()
                    
                    def on_area_edit():
                        # 두 가지 방법으로 값을 읽어서 비교 - 로컬 변수 사용
                        var_code = local_area_code_var.get().strip().upper()
                        var_name = local_area_name_var.get().strip()
                        
                        entry_code = local_area_code_entry.get().strip().upper()
                        entry_name = local_area_name_entry.get().strip()
                        
                        print(f"DEBUG: 영역 편집 감지 - 구분자: {local_sep_code}")
                        print(f"DEBUG:   StringVar 값 - 코드: '{var_code}', 이름: '{var_name}'")
                        print(f"DEBUG:   Entry 값 - 코드: '{entry_code}', 이름: '{entry_name}'")
                        
                        # 실제 Entry 위젯의 값을 사용
                        new_code = entry_code
                        new_name = entry_name
                        
                        if new_code and new_name:
                            print(f"DEBUG: 영역 편집 시도 - 새값: {new_code} ({new_name})")
                            
                            # 현재 위젯의 원래 값을 찾기 위해 data에서 현재 영역의 인덱스 찾기
                            areas_list = data.get("areas", {}).get(local_sep_code, [])
                            vs_areas = None
                            
                            if (station_key in self.ventilation_structures and 
                                facility_type in self.ventilation_structures[station_key] and
                                "areas" in self.ventilation_structures[station_key][facility_type] and
                                local_sep_code in self.ventilation_structures[station_key][facility_type]["areas"]):
                                vs_areas = self.ventilation_structures[station_key][facility_type]["areas"][local_sep_code]
                            
                            # 현재 영역의 인덱스를 찾기 (위젯의 위치 기준)
                            current_index = None
                            widget_parent = local_area_code_entry.master.master  # area_frame
                            parent_children = list(widget_parent.master.winfo_children())  # areas_list_frame의 자식들
                            
                            for i, child in enumerate(parent_children):
                                if child == widget_parent:
                                    # "영역 목록:" 라벨과 버튼 프레임을 제외하고 실제 영역 인덱스 계산
                                    area_widgets = [w for w in parent_children if isinstance(w, ttk.Frame) and any(isinstance(c, ttk.Frame) for c in w.winfo_children())]
                                    if widget_parent in area_widgets:
                                        current_index = area_widgets.index(widget_parent)
                                        break
                            
                            if current_index is not None and areas_list:
                                # data 업데이트
                                if current_index < len(areas_list):
                                    old_area_info = areas_list[current_index]
                                    old_code = old_area_info.get("code", "") if isinstance(old_area_info, dict) else str(old_area_info)
                                    
                                    areas_list[current_index] = {"code": new_code, "name": new_name}
                                    print(f"DEBUG: data 업데이트 완료 - {old_code} -> {new_code}")
                                    
                                    # 설비 개수 데이터 키 변경  
                                    equipment_counts = data.get("equipment_counts", {}).get(local_sep_code, {})
                                    if old_code != new_code and old_code in equipment_counts:
                                        equipment_counts[new_code] = equipment_counts.pop(old_code)
                                
                                # self.ventilation_structures 업데이트
                                if vs_areas and current_index < len(vs_areas):
                                    old_area_info = vs_areas[current_index]
                                    old_code = old_area_info.get("code", "") if isinstance(old_area_info, dict) else str(old_area_info)
                                    
                                    vs_areas[current_index] = {"code": new_code, "name": new_name}
                                    print(f"DEBUG: ventilation_structures 업데이트 완료 - {old_code} -> {new_code}")
                    
                    # 이벤트 핸들러들도 로컬 변수 사용
                    def delayed_save(*args):
                        print(f"DEBUG: trace 이벤트 트리거됨 - 구분자: {local_sep_code}, 코드: '{local_area_code_var.get()}', 이름: '{local_area_name_var.get()}'")
                        self.dialog.after_idle(on_area_edit)
                    
                    def on_focus_out(event, entry_type):
                        # 실제 이벤트가 발생한 위젯이 캡처된 위젯과 같은지 확인
                        actual_widget = event.widget
                        if actual_widget == local_area_code_entry or actual_widget == local_area_name_entry:
                            print(f"DEBUG: {entry_type} FocusOut 이벤트 - 구분자: {local_sep_code}, 코드: '{local_area_code_var.get()}', 이름: '{local_area_name_var.get()}'")
                            print(f"DEBUG: 올바른 위젯에서 이벤트 발생 - {actual_widget}")
                            on_area_edit()
                        else:
                            print(f"DEBUG: 잘못된 위젯에서 이벤트 발생 - 실제: {actual_widget}, 예상: {local_area_code_entry} / {local_area_name_entry}")
                            # 잘못된 이벤트는 무시
                    
                    def on_return(event, entry_type):
                        # 실제 이벤트가 발생한 위젯이 캡처된 위젯과 같은지 확인
                        actual_widget = event.widget
                        if actual_widget == local_area_code_entry or actual_widget == local_area_name_entry:
                            print(f"DEBUG: {entry_type} Return 이벤트 - 구분자: {local_sep_code}, 코드: '{local_area_code_var.get()}', 이름: '{local_area_name_var.get()}'")
                            print(f"DEBUG: 올바른 위젯에서 이벤트 발생 - {actual_widget}")
                            on_area_edit()
                        else:
                            print(f"DEBUG: 잘못된 위젯에서 Return 이벤트 발생 - 무시")
                            # 잘못된 이벤트는 무시
                    
                    # 각 Entry별 개별 이벤트 핸들러 생성 (클로저 내부)
                    def create_code_focus_out_handler():
                        def handler(event):
                            on_focus_out(event, '코드')
                        return handler
                    
                    def create_name_focus_out_handler():
                        def handler(event):
                            on_focus_out(event, '이름')
                        return handler
                    
                    def create_code_return_handler():
                        def handler(event):
                            on_return(event, '코드')
                        return handler
                    
                    def create_name_return_handler():
                        def handler(event):
                            on_return(event, '이름')
                        return handler
                    
                    return (on_area_edit, delayed_save, on_focus_out, on_return,
                            create_code_focus_out_handler(), create_name_focus_out_handler(),
                            create_code_return_handler(), create_name_return_handler())
                
                # 실제 핸들러 생성 (모든 함수를 반환받음) - 디버그 정보 추가
                # print(f"DEBUG: 핸들러 생성 중 - 구분자: {sep_code}, 영역: {area_code} ({area_name})")
                (on_area_edit, delayed_save, on_focus_out, on_return,
                 code_focus_out_handler, name_focus_out_handler,
                 code_return_handler, name_return_handler) = create_area_edit_handler(sep_code, area_code_var, area_name_var, area_code_entry, area_name_entry)
                
                area_code_var.trace('w', delayed_save)
                area_name_var.trace('w', delayed_save)
                
                # 클로저에서 반환된 개별 핸들러들을 직접 바인딩
                area_code_entry.bind('<FocusOut>', code_focus_out_handler)
                area_name_entry.bind('<FocusOut>', name_focus_out_handler)
                area_code_entry.bind('<Return>', code_return_handler)
                area_name_entry.bind('<Return>', name_return_handler)
                
                # print(f"DEBUG: 이벤트 바인딩 완료 - 코드: '{area_code}', 이름: '{area_name}'")
                
                # 설비별 개수 설정
                for equipment in available_equipment:
                    eq_frame = ttk.Frame(area_frame)
                    eq_frame.pack(side=tk.LEFT, padx=5)
                    
                    ttk.Label(eq_frame, text=f"{equipment}:", font=("Arial", 8)).pack(side=tk.LEFT)
                    
                    saved_count = equipment_counts.get(area_code, {}).get(equipment, 0)
                    count_var = tk.IntVar(value=saved_count)
                    
                    spinbox = tk.Spinbox(eq_frame, from_=0, to=20, textvariable=count_var, width=3,
                                       command=lambda s=sep_code, a=area_code, e=equipment, v=count_var: 
                                       self._on_equipment_count_changed(station_key, facility_type, s, a, e, v))
                    spinbox.pack(side=tk.LEFT)
                    
                    # 변경 감지 추가 (성능상 비활성화 - 나중에 저장시 처리)
                    # count_var.trace('w', lambda *args, s=sep_code, a=area_code, e=equipment, v=count_var: 
                    #                self._on_equipment_count_changed(station_key, facility_type, s, a, e, v))
                
                # 영역 제거 버튼
                if len(areas) > 1:  # 최소 1개 영역은 유지
                    ttk.Button(area_frame, text="❌", width=3,
                             command=lambda s=sep_code, a=area_code: self._remove_area(station_key, facility_type, s, a)).pack(side=tk.RIGHT)
    
    def _add_area(self, station_key, facility_type, separator):
        """영역 추가 (입력 다이얼로그 포함)"""
        print(f"DEBUG: 영역 추가 시작 - {separator}")
        
        # ★ 중요: 데이터 구조 초기화 및 현재 UI의 모든 영역 값을 먼저 동기화
        
        # 1. 현재 UI에 표시된 구분자들로 데이터 구조 재구성
        if station_key not in self.ventilation_structures:
            self.ventilation_structures[station_key] = {}
        if facility_type not in self.ventilation_structures[station_key]:
            self.ventilation_structures[station_key][facility_type] = {"separators": [], "areas": {}, "equipment_counts": {}}
        
        # 2. 현재 UI에서 구분자들 찾기
        current_separators = []
        areas_frame = self.ventilation_entries[station_key][facility_type]["widgets"].get("areas_frame")
        if areas_frame:
            for widget in areas_frame.winfo_children():
                if isinstance(widget, ttk.LabelFrame):
                    sep_text = widget.cget("text")
                    if "(" in sep_text and ")" in sep_text:
                        sep_code = sep_text.split("(")[-1].replace(")", "").strip()
                        sep_name = sep_text.split("(")[0].replace("구분자:", "").strip()
                        current_separators.append({"code": sep_code, "name": sep_name})
                        
                        # areas 딕셔너리에 구분자 추가 (기본 영역 포함)
                        if sep_code not in self.ventilation_structures[station_key][facility_type]["areas"]:
                            self.ventilation_structures[station_key][facility_type]["areas"][sep_code] = [{"code": "AREA1", "name": "영역1"}]
        
        # 3. separators 목록도 업데이트
        self.ventilation_structures[station_key][facility_type]["separators"] = current_separators
        
        print(f"DEBUG: 데이터 구조 재구성 완료 - 구분자들: {[s['code'] for s in current_separators]}")
        
        # 4. UI 값 동기화
        self._sync_all_area_values_from_ui(station_key, facility_type)
        
        # 현재 상태 출력
        print(f"DEBUG: 동기화 후 현재 영역 목록:")
        if (station_key in self.ventilation_structures and 
            facility_type in self.ventilation_structures[station_key] and
            "areas" in self.ventilation_structures[station_key][facility_type] and
            separator in self.ventilation_structures[station_key][facility_type]["areas"]):
            for area in self.ventilation_structures[station_key][facility_type]["areas"][separator]:
                print(f"  - {area}")
        
        # 입력 다이얼로그
        dialog = tk.Toplevel(self.dialog)
        dialog.title("영역 추가")
        dialog.geometry("300x150")
        dialog.transient(self.dialog)
        dialog.grab_set()
        
        # 중앙에 배치
        dialog.update_idletasks()
        x = dialog.winfo_reqwidth() // 2
        y = dialog.winfo_reqheight() // 2
        dialog.geometry(f"300x150+{x}+{y}")
        
        frame = ttk.Frame(dialog, padding="10")
        frame.pack(fill=tk.BOTH, expand=True)
        
        ttk.Label(frame, text="영역 코드 (영문):").pack(anchor=tk.W)
        code_var = tk.StringVar()
        code_entry = ttk.Entry(frame, textvariable=code_var, width=20)
        code_entry.pack(fill=tk.X, pady=2)
        code_entry.focus()
        
        ttk.Label(frame, text="영역 이름:").pack(anchor=tk.W, pady=(10, 0))
        name_var = tk.StringVar()
        name_entry = ttk.Entry(frame, textvariable=name_var, width=20)
        name_entry.pack(fill=tk.X, pady=2)
        
        def save_area():
            code = code_var.get().strip().upper()
            name = name_var.get().strip()
            
            if not code or not name:
                messagebox.showerror("오류", "코드와 이름을 모두 입력해주세요.")
                return
            
            if not code.replace('_', '').isalnum():
                messagebox.showerror("오류", "코드는 영문, 숫자, 언더스코어만 가능합니다.")
                return
            
            # 데이터 구조 초기화 (기존 데이터 보존)
            if station_key not in self.ventilation_structures:
                self.ventilation_structures[station_key] = {}
            if facility_type not in self.ventilation_structures[station_key]:
                self.ventilation_structures[station_key][facility_type] = {"separators": [], "areas": {}, "equipment_counts": {}}
            
            # areas 딕셔너리 초기화 (기존 데이터 보존)
            if "areas" not in self.ventilation_structures[station_key][facility_type]:
                self.ventilation_structures[station_key][facility_type]["areas"] = {}
            
            if separator not in self.ventilation_structures[station_key][facility_type]["areas"]:
                self.ventilation_structures[station_key][facility_type]["areas"][separator] = []
            
            # 영역 정보 저장
            area_info = {"code": code, "name": name}
            self.ventilation_structures[station_key][facility_type]["areas"][separator].append(area_info)
            
            print(f"DEBUG: 영역 추가 완료 - {separator}:")
            print(f"  추가된 영역: {area_info}")
            print(f"  전체 영역 목록: {self.ventilation_structures[station_key][facility_type]['areas'][separator]}")
            
            # UI 업데이트
            self._update_areas_frame(station_key, facility_type, 
                                    self.ventilation_structures[station_key][facility_type])
            
            dialog.destroy()
        
        btn_frame = ttk.Frame(frame)
        btn_frame.pack(fill=tk.X, pady=(10, 0))
        
        ttk.Button(btn_frame, text="확인", command=save_area).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(btn_frame, text="취소", command=dialog.destroy).pack(side=tk.RIGHT)
    

    def _remove_area(self, station_key, facility_type, separator, area_code):
        """영역 제거"""
        if (station_key in self.ventilation_structures and 
            facility_type in self.ventilation_structures[station_key] and
            separator in self.ventilation_structures[station_key][facility_type]["areas"]):
            
            areas = self.ventilation_structures[station_key][facility_type]["areas"][separator]
            
            # 영역 제거 (코드로 찾기)
            areas[:] = [area for area in areas if 
                       (isinstance(area, dict) and area.get("code") != area_code) or 
                       (isinstance(area, str) and area != area_code)]
            
            # 최소 1개 영역은 유지
            if len(areas) == 0:
                areas.append({"code": "AREA1", "name": "영역1"})
            
            # 관련 설비 개수 데이터도 제거
            if separator in self.ventilation_structures[station_key][facility_type]["equipment_counts"]:
                if area_code in self.ventilation_structures[station_key][facility_type]["equipment_counts"][separator]:
                    del self.ventilation_structures[station_key][facility_type]["equipment_counts"][separator][area_code]
            
            # 프레임 업데이트
            self._update_areas_frame(station_key, facility_type, 
                                    self.ventilation_structures[station_key][facility_type])
    
    def _sync_all_area_values_from_ui(self, station_key, facility_type):
        """현재 UI에 있는 모든 영역의 편집된 값을 ventilation_structures에 동기화"""
        print(f"DEBUG: 영역 값 동기화 시작 - {station_key}, {facility_type}")
        
        # 데이터 구조 초기화 확인
        if (station_key not in self.ventilation_structures or
            facility_type not in self.ventilation_structures[station_key] or
            "areas" not in self.ventilation_structures[station_key][facility_type]):
            print("DEBUG: ventilation_structures 데이터 구조가 초기화되지 않음")
            return
        
        # 현재 ventilation_structures 상태 출력
        areas_data = self.ventilation_structures[station_key][facility_type]["areas"]
        print(f"DEBUG: 현재 ventilation_structures의 구분자들: {list(areas_data.keys())}")
        for sep, areas in areas_data.items():
            print(f"DEBUG:   {sep}: {areas}")
        
        # 모든 Entry 위젯을 재귀적으로 찾는 함수
        def find_all_entries(widget, path=""):
            entries = []
            for child in widget.winfo_children():
                child_path = f"{path}/{child.winfo_class()}"
                if isinstance(child, ttk.Entry):
                    entries.append((child, child_path))
                else:
                    entries.extend(find_all_entries(child, child_path))
            return entries
        
        # areas_frame에서 모든 Entry 위젯 찾기
        areas_frame = self.ventilation_entries[station_key][facility_type]["widgets"].get("areas_frame")
        if not areas_frame:
            print("DEBUG: areas_frame을 찾을 수 없음")
            return
        
        all_entries = find_all_entries(areas_frame)
        print(f"DEBUG: 총 {len(all_entries)} 개의 Entry 위젯 발견")
        
        # Entry 위젯들을 구분자별로 그룹화
        separator_entries = {}
        
        for entry, path in all_entries:
            # Entry의 값 읽기
            entry_value = entry.get().strip()
            
            # 부모 위젯들을 순회하면서 구분자 찾기
            parent = entry.master
            separator_code = None
            
            while parent and parent != areas_frame:
                if isinstance(parent, ttk.LabelFrame):
                    text = parent.cget("text")
                    if "(" in text and ")" in text:
                        separator_code = text.split("(")[-1].replace(")", "").strip()
                        break
                parent = parent.master
            
            if separator_code:
                if separator_code not in separator_entries:
                    separator_entries[separator_code] = []
                separator_entries[separator_code].append((entry, entry_value))
                print(f"DEBUG: Entry 발견 - 구분자: {separator_code}, 값: '{entry_value}'")
        
        # 구분자별로 Entry 쌍을 만들어서 영역 데이터 업데이트
        for separator, entries in separator_entries.items():
            if separator not in self.ventilation_structures[station_key][facility_type]["areas"]:
                print(f"DEBUG: 구분자 {separator}가 데이터 구조에 없음")
                continue
            
            # Entry들을 코드/이름 쌍으로 그룹화 (연속된 두 개씩)
            areas_data = self.ventilation_structures[station_key][facility_type]["areas"][separator]
            
            for i in range(0, len(entries), 2):
                if i + 1 < len(entries):
                    code_entry, code_value = entries[i]
                    name_entry, name_value = entries[i + 1]
                    
                    area_index = i // 2
                    if area_index < len(areas_data) and code_value and name_value:
                        old_area = areas_data[area_index]
                        areas_data[area_index] = {
                            "code": code_value.upper(),
                            "name": name_value
                        }
                        print(f"DEBUG: 영역 동기화 - {separator}[{area_index}]: {old_area} -> {code_value.upper()} ({name_value})")
        
        print(f"DEBUG: 영역 값 동기화 완료")
    
    def _on_equipment_count_changed(self, station_key, facility_type, separator, area, equipment, var):
        """설비 개수 변경 시 호출"""
        if station_key not in self.ventilation_structures:
            self.ventilation_structures[station_key] = {}
        if facility_type not in self.ventilation_structures[station_key]:
            self.ventilation_structures[station_key][facility_type] = {"separators": [], "areas": {}, "equipment_counts": {}}
        if separator not in self.ventilation_structures[station_key][facility_type]["equipment_counts"]:
            self.ventilation_structures[station_key][facility_type]["equipment_counts"][separator] = {}
        if area not in self.ventilation_structures[station_key][facility_type]["equipment_counts"][separator]:
            self.ventilation_structures[station_key][facility_type]["equipment_counts"][separator][area] = {}
        
        self.ventilation_structures[station_key][facility_type]["equipment_counts"][separator][area][equipment] = var.get()
    
    def _create_sub_facility_tab(self, notebook):
        """부속시설물 설정 탭 생성"""
        sub_frame = ttk.Frame(notebook)
        notebook.add(sub_frame, text="부속시설물 설정")
        
        # 설명
        ttk.Label(
            sub_frame,
            text="각 시설물별로 부속시설물(펌프) 개수를 직접 설정할 수 있습니다.",
            font=("Arial", 9)
        ).pack(pady=5)
        
        # 스크롤 가능한 프레임 (양방향 스크롤 + 마우스휠)
        scroll_container = ttk.Frame(sub_frame)
        scroll_container.pack(fill=tk.BOTH, expand=True)
        
        canvas = tk.Canvas(scroll_container)
        v_scrollbar = ttk.Scrollbar(scroll_container, orient="vertical", command=canvas.yview)
        h_scrollbar = ttk.Scrollbar(scroll_container, orient="horizontal", command=canvas.xview)
        scrollable_frame = ttk.Frame(canvas)
        
        def configure_scroll_region(event):
            canvas.configure(scrollregion=canvas.bbox("all"))
        
        def bind_mousewheel(event):
            canvas.bind_all("<MouseWheel>", on_mousewheel)
        
        def unbind_mousewheel(event):
            canvas.unbind_all("<MouseWheel>")
        
        def on_mousewheel(event):
            # Shift + 마우스휠로 가로 스크롤, 일반 마우스휠로 세로 스크롤
            if event.state & 0x1:  # Shift key pressed
                canvas.xview_scroll(int(-1*(event.delta/120)), "units")
            else:
                canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        scrollable_frame.bind("<Configure>", configure_scroll_region)
        canvas.bind('<Enter>', bind_mousewheel)
        canvas.bind('<Leave>', unbind_mousewheel)
        
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=v_scrollbar.set, xscrollcommand=h_scrollbar.set)
        
        # 스크롤바 배치
        h_scrollbar.pack(side="bottom", fill="x")
        v_scrollbar.pack(side="right", fill="y")
        canvas.pack(side="left", fill="both", expand=True)
        
        # 부속시설물이 있는 시설물들
        sub_facilities = {
            "15": "물탱크", 
            "16": "소방탱크",
            "17": "오수탱크", 
            "19": "역사배수조", 
            "21": "본선배수조", 
            "23": "연결통로배수조"
        }
        
        self.sub_count_entries = {}  # 부속시설물 개수 입력 필드들
        self.sub_facility_frames = {}  # 부속시설물 설정 프레임들 (동적 업데이트용)
        
        row_idx = 0
        for code, name in sub_facilities.items():
            if code in self.facility_types:
                # 메인 프레임
                main_frame = ttk.LabelFrame(scrollable_frame, text=name, padding="10")
                main_frame.grid(row=row_idx, column=0, columnspan=3, sticky="ew", pady=5, padx=5)
                
                # 부속시설물명 결정
                if code in ["19", "21", "23"]:  # 배수조류
                    sub_facility_name = "배수펌프"
                else:  # 15, 16, 17 (탱크류)
                    sub_facility_name = "펌프"
                
                # 각 역사별 부속시설물 설정
                for col_idx, (station_key, station_info) in enumerate(self.selected_stations.items()):
                    station_frame = ttk.Frame(main_frame)
                    station_frame.pack(fill=tk.X, pady=3)
                    
                    display_name = f"{station_info.station_name}({station_info.line_number}호선)"
                    ttk.Label(station_frame, text=display_name, width=20).pack(side=tk.LEFT)
                    
                    # 부속시설물 설정 영역을 위한 내부 프레임
                    sub_config_frame = ttk.Frame(station_frame)
                    sub_config_frame.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(10, 0))
                    
                    # 시설물별 부속시설물 개수 입력 필드들을 저장할 딕셔너리 초기화
                    if code not in self.sub_count_entries:
                        self.sub_count_entries[code] = {}
                    if station_key not in self.sub_count_entries[code]:
                        self.sub_count_entries[code][station_key] = []
                    
                    # 부속시설물 설정 프레임 저장 (나중에 동적 업데이트를 위해)
                    if code not in self.sub_facility_frames:
                        self.sub_facility_frames[code] = {}
                    self.sub_facility_frames[code][station_key] = {
                        'frame': sub_config_frame,
                        'sub_facility_name': sub_facility_name
                    }
                    
                    # 초기 부속시설물 설정 영역 생성 (시설물 개수에 따라 동적으로 업데이트됨)
                    self._update_sub_facility_inputs(code, station_key)
                
                row_idx += 1
    
    def _update_sub_facility_inputs(self, facility_code, station_key):
        """부속시설물 개수 입력 필드들을 동적으로 업데이트"""
        if (facility_code not in self.sub_facility_frames or 
            station_key not in self.sub_facility_frames[facility_code]):
            return
        
        frame_info = self.sub_facility_frames[facility_code][station_key]
        parent_frame = frame_info['frame']
        sub_facility_name = frame_info['sub_facility_name']
        
        # 기존 입력 필드들 제거
        for widget in parent_frame.winfo_children():
            widget.destroy()
        
        # 현재 시설물 개수 가져오기
        facility_count = 0
        if (hasattr(self, 'count_entries') and 
            facility_code in self.count_entries and 
            station_key in self.count_entries[facility_code]):
            facility_count = self.count_entries[facility_code][station_key].get()
        
        # 시설물별 부속시설물 개수 입력 필드 초기화
        self.sub_count_entries[facility_code][station_key] = []
        
        if facility_count <= 0:
            # 시설물이 없으면 "시설물 없음" 표시
            ttk.Label(parent_frame, text="시설물 없음", foreground="gray").pack(side=tk.LEFT)
            return
        
        # 각 시설물별로 부속시설물 개수 입력 필드 생성
        facility_name = self.facility_types[facility_code]
        
        for i in range(facility_count):
            facility_num = i + 1
            
            # 시설물별 프레임
            facility_frame = ttk.LabelFrame(parent_frame, text=f"{facility_name}{facility_num}", padding="5")
            facility_frame.pack(side=tk.LEFT, padx=5, pady=2)
            
            # 라벨과 입력 필드
            ttk.Label(facility_frame, text=f"{sub_facility_name}:").pack(side=tk.LEFT)
            
            # 저장된 값이 있으면 사용, 없으면 기본값 2
            saved_value = 2
            if (facility_code in self.individual_sub_counts and 
                station_key in self.individual_sub_counts[facility_code] and
                len(self.individual_sub_counts[facility_code][station_key]) > i):
                saved_value = self.individual_sub_counts[facility_code][station_key][i]
            
            count_var = tk.IntVar(value=saved_value)
            spinbox = tk.Spinbox(
                facility_frame, 
                from_=0, 
                to=50, 
                textvariable=count_var, 
                width=5
            )
            spinbox.pack(side=tk.LEFT, padx=(5, 0))
            
            # 변경 시 자동 저장을 위한 이벤트 바인딩
            count_var.trace_add('write', lambda *args, fc=facility_code, sk=station_key: self._save_sub_facility_counts(fc, sk))
            
            self.sub_count_entries[facility_code][station_key].append(count_var)
        
        # 초기 저장
        self._save_sub_facility_counts(facility_code, station_key)
    
    def _save_sub_facility_counts(self, facility_code, station_key):
        """부속시설물 개수를 individual_sub_counts에 저장"""
        if (facility_code not in self.sub_count_entries or 
            station_key not in self.sub_count_entries[facility_code]):
            return
        
        if facility_code not in self.individual_sub_counts:
            self.individual_sub_counts[facility_code] = {}
        
        # 현재 입력된 값들을 수집
        counts = []
        for count_var in self.sub_count_entries[facility_code][station_key]:
            counts.append(count_var.get())
        
        self.individual_sub_counts[facility_code][station_key] = counts
    
    def _update_sub_facility_counts(self):
        """시설물 개수 변경 시 부속시설물 설정 탭 업데이트"""
        if hasattr(self, 'sub_facility_frames'):
            for facility_code in self.sub_facility_frames:
                for station_key in self.sub_facility_frames[facility_code]:
                    # 부속시설물 입력 필드들을 동적으로 업데이트
                    self._update_sub_facility_inputs(facility_code, station_key)
    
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
            
            # 개수 수집 (기존 데이터 유지하면서 현재 선택된 역사들만 업데이트)
            for code, station_vars in self.count_entries.items():
                if code != "24":  # 24번은 별도 처리
                    if code not in self.facility_counts:
                        self.facility_counts[code] = {}
                    for station, var in station_vars.items():
                        self.facility_counts[code][station] = var.get()
            
            # 24번 시설물 상선/하선 개수 수집 및 저장
            air_cleaner_sub_counts = {}
            if "24" in self.air_cleaner_entries:
                air_cleaner_sub_counts["24"] = {}
                for station_key, up_down_vars in self.air_cleaner_entries["24"].items():
                    air_cleaner_sub_counts["24"][station_key] = {
                        'UP': up_down_vars['UP'].get(),
                        'DOWN': up_down_vars['DOWN'].get()
                    }
                
                # 24번 시설물 상선/하선 데이터 저장
                self._save_air_cleaner_counts(air_cleaner_sub_counts)
            
            # 부속시설물 개수 수집 (새로운 방식 - 개별 시설물별)
            # individual_sub_counts가 이미 _save_sub_facility_counts에서 관리되므로 별도 처리 불필요
            # 기존 sub_facility_counts는 하위 호환성을 위해 빈 딕셔너리로 유지
            self.sub_facility_counts = {}
            
            # 환기시설 구조 데이터 수집 (GUI에 표시된 모든 내용 수집)
            self._collect_ventilation_data()
            
            # 약칭 설정 저장
            self._save_abbreviations()
            
            # 개수 설정 저장
            self._save_facility_counts()
            
            # 환기시설 구조 저장
            self._save_ventilation_structures()
            
            self.result = {
                'abbreviations': self.facility_abbreviations,
                'counts': self.facility_counts,
                'sub_counts': self.sub_facility_counts,
                'air_cleaner_counts': air_cleaner_sub_counts,  # 24번 시설물 상선/하선 정보
                'individual_sub_counts': self.individual_sub_counts,  # 개별 부속시설물 정보
                'ventilation_structures': self.ventilation_structures  # 환기시설 구조 정보 추가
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