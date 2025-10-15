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
        
        # 고정 수량 시설물 (사용자 설정 제외)
        fixed_quantity_facilities = {
            "32", "33", "34", "35", "36", "37", "41"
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
                    
                    # 상선 입력
                    ttk.Label(air_frame, text="상선:", font=("Arial", 8)).pack()
                    up_var = tk.IntVar(value=1)
                    up_spin = tk.Spinbox(air_frame, from_=0, to=99, textvariable=up_var, width=3)
                    up_spin.pack()
                    
                    # 하선 입력
                    ttk.Label(air_frame, text="하선:", font=("Arial", 8)).pack()
                    down_var = tk.IntVar(value=1)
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
                    # 44,45,46,47,51,52,53 유형은 기본값 0개, 나머지는 1개
                    default_value = 0 if code in ["44", "45", "46", "47", "51", "52", "53"] else 1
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
                    
                    # 값 변경 이벤트 바인딩
                    count_var.trace('w', lambda *args: self._update_sub_facility_counts())
                    
                    self.count_entries[code][station_key] = count_var
            
            row_idx += 1
    
    def _create_sub_facility_tab(self, notebook):
        """부속시설물 설정 탭 생성"""
        sub_frame = ttk.Frame(notebook)
        notebook.add(sub_frame, text="부속시설물 설정")
        
        # 설명
        ttk.Label(
            sub_frame,
            text="각 시설물별로 부속시설물 개수를 개별 설정할 수 있습니다.",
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
        
        self.sub_count_entries = {}
        self.sub_detail_buttons = {}  # 상세 설정 버튼들
        self.individual_sub_counts = {}  # 개별 시설물별 부속시설물 개수 저장
        
        row_idx = 0
        for code, name in sub_facilities.items():
            if code in self.facility_types:
                # 메인 프레임
                main_frame = ttk.LabelFrame(scrollable_frame, text=name, padding="10")
                main_frame.grid(row=row_idx, column=0, columnspan=3, sticky="ew", pady=5, padx=5)
                
                # 각 역사별 상세 설정 버튼
                for col_idx, (station_key, station_info) in enumerate(self.selected_stations.items()):
                    station_frame = ttk.Frame(main_frame)
                    station_frame.pack(fill=tk.X, pady=2)
                    
                    display_name = f"{station_info.station_name}({station_info.line_number}호선)"
                    ttk.Label(station_frame, text=display_name, width=20).pack(side=tk.LEFT)
                    
                    # 해당 역사에 이 시설물이 있는지 확인
                    facility_count = 0
                    if hasattr(self, 'count_entries') and code in self.count_entries and station_key in self.count_entries[code]:
                        # 일단 기본값 1로 설정 (나중에 업데이트됨)
                        facility_count = 1
                    
                    count_label = ttk.Label(station_frame, text=f"시설물 개수: {facility_count}개")
                    count_label.pack(side=tk.LEFT, padx=(10, 0))
                    
                    # 상세 설정 버튼
                    detail_btn = ttk.Button(
                        station_frame,
                        text="상세 설정",
                        command=lambda c=code, s=station_key, si=station_info: self._open_sub_detail_dialog(c, s, si)
                    )
                    detail_btn.pack(side=tk.RIGHT)
                    
                    # 버튼과 라벨 저장
                    if code not in self.sub_detail_buttons:
                        self.sub_detail_buttons[code] = {}
                    self.sub_detail_buttons[code][station_key] = {
                        'button': detail_btn,
                        'label': count_label
                    }
                
                row_idx += 1
    
    def _open_sub_detail_dialog(self, facility_code, station_key, station_info):
        """개별 시설물별 부속시설물 상세 설정 다이얼로그"""
        # 현재 시설물 개수 가져오기
        facility_count = 0
        if hasattr(self, 'count_entries') and facility_code in self.count_entries and station_key in self.count_entries[facility_code]:
            facility_count = self.count_entries[facility_code][station_key].get()
        
        if facility_count <= 0:
            messagebox.showinfo("알림", "먼저 시설물 개수를 1개 이상으로 설정해주세요.")
            return
        
        # 시설물명과 부속시설물명 결정
        facility_name = self.facility_types[facility_code]
        if facility_code in ["19", "21", "23"]:  # 배수조류
            sub_facility_prefix = "배수펌프"
        else:  # 15, 16, 17 (탱크류)
            sub_facility_prefix = "펌프"
        
        # 다이얼로그 생성
        detail_dialog = tk.Toplevel(self.dialog)
        detail_dialog.title(f"{facility_name} 부속시설물 설정")
        detail_dialog.geometry("400x500")
        detail_dialog.transient(self.dialog)
        detail_dialog.grab_set()
        
        # 메인 프레임
        main_frame = ttk.Frame(detail_dialog, padding="10")
        main_frame.pack(fill=tk.BOTH, expand=True)
        
        # 제목
        title_text = f"{station_info.station_name}역 - {facility_name} 부속시설물 설정"
        ttk.Label(main_frame, text=title_text, font=("Arial", 12, "bold")).pack(pady=(0, 10))
        
        # 설명
        desc_text = f"각 {facility_name}별로 {sub_facility_prefix} 개수를 설정하세요."
        ttk.Label(main_frame, text=desc_text, font=("Arial", 9)).pack(pady=(0, 10))
        
        # 스크롤 가능한 프레임 (마우스휠 지원)
        scroll_container = ttk.Frame(main_frame)
        scroll_container.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        canvas = tk.Canvas(scroll_container)
        scrollbar = ttk.Scrollbar(scroll_container, orient="vertical", command=canvas.yview)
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
        
        # 각 시설물별 부속시설물 개수 입력
        sub_entries = []
        for i in range(facility_count):
            facility_num = i + 1
            frame = ttk.LabelFrame(scrollable_frame, text=f"{facility_name}{facility_num}", padding="5")
            frame.pack(fill=tk.X, pady=2, padx=5)
            
            ttk.Label(frame, text=f"{sub_facility_prefix} 개수:").pack(side=tk.LEFT)
            
            # 저장된 값이 있으면 사용, 없으면 기본값 2
            saved_value = 2
            if (facility_code in self.individual_sub_counts and 
                station_key in self.individual_sub_counts[facility_code] and
                len(self.individual_sub_counts[facility_code][station_key]) > i):
                saved_value = self.individual_sub_counts[facility_code][station_key][i]
            
            count_var = tk.IntVar(value=saved_value)
            spinbox = tk.Spinbox(frame, from_=0, to=50, textvariable=count_var, width=5)
            spinbox.pack(side=tk.RIGHT)
            
            sub_entries.append(count_var)
        
        # 버튼 프레임
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        def save_sub_details():
            # 개별 부속시설물 개수 저장
            if facility_code not in self.individual_sub_counts:
                self.individual_sub_counts[facility_code] = {}
            
            self.individual_sub_counts[facility_code][station_key] = [var.get() for var in sub_entries]
            
            # 버튼 상태 업데이트 (설정 완료 표시)
            if (facility_code in self.sub_detail_buttons and 
                station_key in self.sub_detail_buttons[facility_code]):
                self.sub_detail_buttons[facility_code][station_key]['button'].config(text="설정 완료 ✓")
            
            detail_dialog.destroy()
        
        ttk.Button(button_frame, text="확인", command=save_sub_details).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(button_frame, text="취소", command=detail_dialog.destroy).pack(side=tk.RIGHT)
    
    def _update_sub_facility_counts(self):
        """시설물 개수 변경 시 부속시설물 설정 탭 업데이트"""
        if hasattr(self, 'sub_detail_buttons'):
            for facility_code in self.sub_detail_buttons:
                for station_key in self.sub_detail_buttons[facility_code]:
                    # 현재 시설물 개수 가져오기
                    facility_count = 0
                    if (hasattr(self, 'count_entries') and 
                        facility_code in self.count_entries and 
                        station_key in self.count_entries[facility_code]):
                        facility_count = self.count_entries[facility_code][station_key].get()
                    
                    # 라벨 업데이트
                    label = self.sub_detail_buttons[facility_code][station_key]['label']
                    label.config(text=f"시설물 개수: {facility_count}개")
                    
                    # 버튼 활성화/비활성화
                    button = self.sub_detail_buttons[facility_code][station_key]['button']
                    if facility_count > 0:
                        button.config(state='normal')
                        # 설정 완료 상태 확인
                        if (facility_code in self.individual_sub_counts and 
                            station_key in self.individual_sub_counts[facility_code]):
                            button.config(text="설정 완료 ✓")
                        else:
                            button.config(text="상세 설정")
                    else:
                        button.config(state='disabled', text="상세 설정")
    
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
                if code != "24":  # 24번은 별도 처리
                    self.facility_counts[code] = {}
                    for station, var in station_vars.items():
                        self.facility_counts[code][station] = var.get()
            
            # 24번 시설물 상선/하선 개수 수집
            air_cleaner_sub_counts = {}
            if "24" in self.air_cleaner_entries:
                air_cleaner_sub_counts["24"] = {}
                for station_key, up_down_vars in self.air_cleaner_entries["24"].items():
                    air_cleaner_sub_counts["24"][station_key] = {
                        'UP': up_down_vars['UP'].get(),
                        'DOWN': up_down_vars['DOWN'].get()
                    }
            
            # 부속시설물 개수 수집 (기존 방식 - 하위 호환성)
            if hasattr(self, 'sub_count_entries'):
                for code, var in self.sub_count_entries.items():
                    self.sub_facility_counts[code] = var.get()
            
            # 약칭 설정 저장
            self._save_abbreviations()
            
            # 개수 설정 저장
            self._save_facility_counts()
            
            self.result = {
                'abbreviations': self.facility_abbreviations,
                'counts': self.facility_counts,
                'sub_counts': self.sub_facility_counts,
                'air_cleaner_counts': air_cleaner_sub_counts,  # 24번 시설물 상선/하선 정보
                'individual_sub_counts': self.individual_sub_counts  # 개별 부속시설물 정보 추가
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