"""
시설물 설정 대화상자 - 성능 개선 버전
"""

import tkinter as tk
from tkinter import ttk, messagebox
from typing import Dict, List, Tuple, Optional
import json
from pathlib import Path

class FacilityConfigDialogSimple:
    """시설물 설정 대화상자 - 성능 개선 버전"""
    
    def __init__(self, parent, facility_types: Dict[str, str], selected_stations: Dict):
        self.parent = parent
        self.facility_types = facility_types
        self.selected_stations = selected_stations
        self.result = None
        
        # 설정 저장용
        self.facility_abbreviations = {}
        self.facility_counts = {}
        self.ventilation_structures = {}
        
        # 기본 데이터 로드
        self._load_data()
        self._create_dialog()
        
    def _load_data(self):
        """기본 데이터 로드"""
        # 기본 약칭들
        defaults = {
            "07": "TEMP_PF", "08": "TEMP_WR", "09": "TEMP_OUT",
            "38": "VENT_AIR", "39": "VENT_EXH", "40": "VENT_ML"
        }
        
        config_file = Path("config/facility_abbreviations.json")
        if config_file.exists():
            try:
                with open(config_file, 'r', encoding='utf-8') as f:
                    saved_abbr = json.load(f)
                    self.facility_abbreviations.update(saved_abbr)
            except:
                pass
        
        for code, abbr in defaults.items():
            if code not in self.facility_abbreviations:
                self.facility_abbreviations[code] = abbr
    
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
        ttk.Label(main_frame, text="🏗️ 시설물 설정", font=("Arial", 14, "bold")).pack(pady=(0, 10))
        
        # 탭 생성
        notebook = ttk.Notebook(main_frame)
        notebook.pack(fill=tk.BOTH, expand=True, pady=(0, 10))
        
        # 1. 약칭 설정 탭
        self._create_abbreviation_tab(notebook)
        
        # 2. 환기시설 설정 탭 (간단 버전)
        self._create_ventilation_simple_tab(notebook)
        
        # 버튼
        button_frame = ttk.Frame(main_frame)
        button_frame.pack(fill=tk.X)
        
        ttk.Button(button_frame, text="확인", command=self._ok_clicked).pack(side=tk.RIGHT, padx=(10, 0))
        ttk.Button(button_frame, text="취소", command=self._cancel_clicked).pack(side=tk.RIGHT)
    
    def _create_abbreviation_tab(self, notebook):
        """약칭 설정 탭"""
        frame = ttk.Frame(notebook)
        notebook.add(frame, text="약칭 설정")
        
        # 간단한 스크롤 프레임
        canvas = tk.Canvas(frame)
        scrollbar = ttk.Scrollbar(frame, orient="vertical", command=canvas.yview)
        scrollable_frame = ttk.Frame(canvas)
        
        scrollable_frame.bind("<Configure>", lambda e: canvas.configure(scrollregion=canvas.bbox("all")))
        canvas.create_window((0, 0), window=scrollable_frame, anchor="nw")
        canvas.configure(yscrollcommand=scrollbar.set)
        
        # 마우스휠 (성능 개선)
        def on_mousewheel(event):
            canvas.yview_scroll(int(-1*(event.delta/120)), "units")
        
        canvas.bind("<MouseWheel>", on_mousewheel)
        
        canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        
        # 헤더
        ttk.Label(scrollable_frame, text="시설물 유형", font=("Arial", 10, "bold")).grid(row=0, column=0, padx=5, pady=5, sticky=tk.W)
        ttk.Label(scrollable_frame, text="약칭 (영문)", font=("Arial", 10, "bold")).grid(row=0, column=1, padx=5, pady=5, sticky=tk.W)
        
        # 약칭 입력
        self.abbr_entries = {}
        row_idx = 1
        for code, name in self.facility_types.items():
            ttk.Label(scrollable_frame, text=f"{name} ({code})").grid(row=row_idx, column=0, padx=5, pady=2, sticky=tk.W)
            
            abbr_var = tk.StringVar(value=self.facility_abbreviations.get(code, ""))
            entry = ttk.Entry(scrollable_frame, textvariable=abbr_var, width=20)
            entry.grid(row=row_idx, column=1, padx=5, pady=2)
            
            self.abbr_entries[code] = abbr_var
            row_idx += 1
    
    def _create_ventilation_simple_tab(self, notebook):
        """환기시설 설정 탭 - 간단 버전"""
        frame = ttk.Frame(notebook)
        notebook.add(frame, text="🌬️ 환기시설")
        
        ttk.Label(frame, text="환기시설 구조 설정 (간단 버전)", font=("Arial", 12, "bold")).pack(pady=10)
        
        # 역사별 설정
        self.vent_data = {}
        
        for station_key, station_info in self.selected_stations.items():
            station_frame = ttk.LabelFrame(frame, text=f"{station_info.station_name}역", padding="10")
            station_frame.pack(fill=tk.X, pady=5, padx=10)
            
            self.vent_data[station_key] = {}
            
            # 환기실 (38+39)
            vent_room_frame = ttk.LabelFrame(station_frame, text="환기실 (38급기 + 39배기)", padding="5")
            vent_room_frame.pack(fill=tk.X, pady=2)
            
            ttk.Label(vent_room_frame, text="구분자:").pack(side=tk.LEFT)
            separators_var = tk.StringVar(value="A,B,C")
            ttk.Entry(vent_room_frame, textvariable=separators_var, width=20).pack(side=tk.LEFT, padx=5)
            ttk.Label(vent_room_frame, text="(쉼표로 구분)").pack(side=tk.LEFT)
            
            self.vent_data[station_key]["38_39_separators"] = separators_var
            
            # 본선환기 (40)
            main_frame = ttk.LabelFrame(station_frame, text="본선환기 (40번)", padding="5")
            main_frame.pack(fill=tk.X, pady=2)
            
            ttk.Label(main_frame, text="구분자:").pack(side=tk.LEFT)
            main_separators_var = tk.StringVar(value="UP,DOWN")
            ttk.Entry(main_frame, textvariable=main_separators_var, width=20).pack(side=tk.LEFT, padx=5)
            
            self.vent_data[station_key]["40_separators"] = main_separators_var
    
    def _ok_clicked(self):
        """확인 버튼"""
        try:
            # 약칭 수집
            for code, var in self.abbr_entries.items():
                abbr = var.get().strip().upper()
                if not abbr:
                    messagebox.showerror("오류", f"시설물 유형 {code}의 약칭을 입력해주세요.")
                    return
                self.facility_abbreviations[code] = abbr
            
            # 환기시설 구조 수집 (간단 버전)
            for station_key, data in self.vent_data.items():
                if station_key not in self.ventilation_structures:
                    self.ventilation_structures[station_key] = {}
                
                # 환기실 구분자
                separators_38_39 = data["38_39_separators"].get().strip()
                if separators_38_39:
                    sep_list = [s.strip() for s in separators_38_39.split(",") if s.strip()]
                    self.ventilation_structures[station_key]["38_39"] = {
                        "separators": [{"code": sep, "name": f"구분자{sep}"} for sep in sep_list],
                        "areas": {sep: [{"code": "AREA1", "name": "영역1"}] for sep in sep_list},
                        "equipment_counts": {sep: {"AREA1": {"38급기": 1, "39배기": 1}} for sep in sep_list}
                    }
                
                # 본선환기 구분자
                separators_40 = data["40_separators"].get().strip()
                if separators_40:
                    sep_list = [s.strip() for s in separators_40.split(",") if s.strip()]
                    self.ventilation_structures[station_key]["40"] = {
                        "separators": [{"code": sep, "name": f"구분자{sep}"} for sep in sep_list],
                        "areas": {sep: [{"code": "AREA1", "name": "영역1"}] for sep in sep_list},
                        "equipment_counts": {sep: {"AREA1": {"송풍기": 1}} for sep in sep_list}
                    }
            
            # 저장
            self._save_data()
            
            self.result = {
                'abbreviations': self.facility_abbreviations,
                'ventilation_structures': self.ventilation_structures
            }
            
            self.dialog.destroy()
            
        except Exception as e:
            messagebox.showerror("오류", f"설정 저장 중 오류: {e}")
    
    def _save_data(self):
        """데이터 저장"""
        config_dir = Path("config")
        config_dir.mkdir(exist_ok=True)
        
        # 약칭 저장
        try:
            with open(config_dir / "facility_abbreviations.json", 'w', encoding='utf-8') as f:
                json.dump(self.facility_abbreviations, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"약칭 저장 실패: {e}")
        
        # 환기시설 구조 저장
        try:
            with open(config_dir / "ventilation_structures.json", 'w', encoding='utf-8') as f:
                json.dump(self.ventilation_structures, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"환기시설 구조 저장 실패: {e}")
    
    def _cancel_clicked(self):
        """취소 버튼"""
        self.result = None
        self.dialog.destroy()
    
    def show(self):
        """대화상자 표시"""
        self.dialog.wait_window()
        return self.result