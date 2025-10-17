"""
메인 GUI 윈도우
"""

import tkinter as tk
from tkinter import ttk, filedialog, messagebox
from tkinter.scrolledtext import ScrolledText
import threading
import json
from pathlib import Path
from typing import Optional
import pandas as pd
from typing import List
from datetime import datetime

from ..core.excel_processor import ExcelProcessor
from ..core.metadata_generator import MetadataGenerator
from ..core.facility_metadata_generator import FacilityMetadataGenerator
from ..models.data_models import GenerationConfig
from ..utils.logger import setup_logger
from .facility_config_dialog import FacilityConfigDialog

class MainApplication:
    """메인 애플리케이션 GUI"""
    
    def __init__(self):
        self.logger = setup_logger()
        self.root = tk.Tk()
        self.excel_processor: Optional[ExcelProcessor] = None
        self.metadata_generator = MetadataGenerator()
        self.facility_generator = FacilityMetadataGenerator()
        self.last_generated_metadata: List = []  # 마지막 생성된 메타데이터 저장
        self.facility_config = None  # 시설물 설정 정보
        
        self.setup_variables()
        self.setup_ui()
        
        # 프로그램 시작 시 자동으로 Excel 파일 로드
        self.auto_load_excel()
        
        # 저장된 시설물 설정 자동 로드
        self.auto_load_facility_config()
        
    def setup_variables(self):
        """GUI 변수들 초기화"""
        self.excel_file_path = tk.StringVar()
        self.output_directory = tk.StringVar(value=str(Path.cwd() / "output"))
        self.selected_stations = set()  # 선택된 역사들 저장
        self.selected_facilities = set()  # 선택된 시설물들 저장
        
    def setup_ui(self):
        """UI 구성 요소 설정"""
        self.root.title("지하철 PLC IO 메타데이터 자동화 도구 v1.0")
        self.root.geometry("800x700")
        
        # 메인 프레임
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 제목
        title_label = ttk.Label(
            main_frame, 
            text="🚇 지하철 PLC IO 메타데이터 자동화 도구",
            font=("Arial", 16, "bold")
        )
        title_label.grid(row=0, column=0, columnspan=3, pady=(0, 20))
        
        # 1. 파일 선택 섹션
        self.create_file_section(main_frame, row=1)
        
        # 2. 역사 및 시설물 선택 섹션
        self.create_selection_section(main_frame, row=2)
        
        # 3. 버튼 섹션
        self.create_button_section(main_frame, row=3)
        
        # 4. 로그 출력 섹션
        self.create_log_section(main_frame, row=4)
        
        # 5. 상태바
        self.create_status_section(main_frame, row=5)
        
        # 그리드 가중치 설정
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
    def create_file_section(self, parent, row):
        """파일 선택 섹션 생성"""
        # 파일 선택 프레임
        file_frame = ttk.LabelFrame(parent, text="📁 Excel 파일 선택", padding="10")
        file_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        file_frame.columnconfigure(1, weight=1)
        
        ttk.Label(file_frame, text="기존 Excel 파일:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        ttk.Entry(file_frame, textvariable=self.excel_file_path, width=50).grid(row=0, column=1, sticky=(tk.W, tk.E))
        ttk.Button(file_frame, text="찾아보기", command=self.browse_excel_file).grid(row=0, column=2, padx=(10, 0))
        
        ttk.Label(file_frame, text="출력 디렉토리:").grid(row=1, column=0, sticky=tk.W, padx=(0, 10), pady=(10, 0))
        ttk.Entry(file_frame, textvariable=self.output_directory, width=50).grid(row=1, column=1, sticky=(tk.W, tk.E), pady=(10, 0))
        ttk.Button(file_frame, text="찾아보기", command=self.browse_output_dir).grid(row=1, column=2, padx=(10, 0), pady=(10, 0))
    
    def on_station_select(self, event):
        """역사 선택 이벤트 핸들러"""
        try:
            selected_indices = self.stations_listbox.curselection()
            self.selected_stations.clear()
            
            for i in selected_indices:
                station_text = self.stations_listbox.get(i)
                # "역사명(호선) [station_code]" 형식에서 코드 추출
                station_code = station_text.split("[")[1].split("]")[0]
                self.selected_stations.add(station_code)
            
            # 선택 개수 레이블 업데이트
            count = len(self.selected_stations)
            self.station_count_label.config(text=f"({count}개 선택)")
            
            # 상태바 업데이트
            self.update_status_bar()
                
        except Exception as e:
            # 오류 발생 시 계속 진행
            pass
    
    def on_facility_select(self, event):
        """시설물 유형 선택 이벤트 핸들러"""
        try:
            selected_indices = self.facilities_listbox.curselection()
            self.selected_facilities.clear()
            
            for i in selected_indices:
                facility_text = self.facilities_listbox.get(i)
                
                # 인덱스 매핑 사용 (우선순위)
                if hasattr(self, 'facility_index_to_code') and i in self.facility_index_to_code:
                    facility_code = self.facility_index_to_code[i]
                    self.selected_facilities.add(facility_code)
                else:
                    # 매핑이 없으면 정규식으로 파싱
                    import re
                    match = re.search(r'\((\d+)\)$', facility_text)
                    if match:
                        facility_code = match.group(1)
                        self.selected_facilities.add(facility_code)
                    else:
                        # 정규식도 실패하면 기존 방식
                        facility_code = facility_text.split("(")[1].split(")")[0]
                        self.selected_facilities.add(facility_code)
            
            # 선택 개수 레이블 업데이트
            count = len(self.selected_facilities)
            self.facility_count_label.config(text=f"({count}개 선택)")
            
            # 상태바 업데이트
            self.update_status_bar()
                
        except Exception as e:
            # 오류 발생 시 계속 진행
            pass
    
    def select_all_facilities(self):
        """모든 시설물 유형 선택"""
        try:
            # 모든 항목 선택
            for i in range(self.facilities_listbox.size()):
                self.facilities_listbox.select_set(i)
            
            # 선택된 시설물 업데이트
            self.selected_facilities.clear()
            for i in range(self.facilities_listbox.size()):
                facility_text = self.facilities_listbox.get(i)
                
                # 인덱스 매핑 사용 (우선순위)
                if hasattr(self, 'facility_index_to_code') and i in self.facility_index_to_code:
                    facility_code = self.facility_index_to_code[i]
                    self.selected_facilities.add(facility_code)
                else:
                    # 매핑이 없으면 정규식으로 파싱
                    import re
                    match = re.search(r'\((\d+)\)$', facility_text)
                    if match:
                        facility_code = match.group(1)
                        self.selected_facilities.add(facility_code)
                    else:
                        # 정규식도 실패하면 기존 방식
                        facility_code = facility_text.split("(")[1].split(")")[0]
                        self.selected_facilities.add(facility_code)
            
            # 선택 개수 레이블 업데이트
            count = len(self.selected_facilities)
            self.facility_count_label.config(text=f"({count}개 선택)")
            
            # 상태바 업데이트
            self.update_status_bar()
            
            self.log_message(f"✅ 모든 시설물 유형 선택됨 ({count}개)")
            
        except Exception as e:
            self.logger.error(f"전체 선택 중 오류: {e}")
    
    def deselect_all_facilities(self):
        """모든 시설물 유형 선택 해제"""
        try:
            # 모든 선택 해제
            self.facilities_listbox.select_clear(0, tk.END)
            self.selected_facilities.clear()
            
            # 선택 개수 레이블 업데이트
            self.facility_count_label.config(text="(0개 선택)")
            
            # 상태바 업데이트
            self.update_status_bar()
            
            self.log_message("🔄 모든 시설물 유형 선택 해제됨")
            
        except Exception as e:
            self.logger.error(f"전체 해제 중 오류: {e}")
    
    def update_status_bar(self):
        """상태바 업데이트"""
        status_parts = []
        if self.selected_stations:
            status_parts.append(f"역사: {len(self.selected_stations)}개")
        if self.selected_facilities:
            status_parts.append(f"시설물: {len(self.selected_facilities)}개")
        
        if status_parts:
            self.set_status("선택됨 - " + ", ".join(status_parts))
        else:
            self.set_status("준비")
    
    def select_all_stations(self):
        """모든 역사 선택"""
        try:
            # 모든 항목 선택
            for i in range(self.stations_listbox.size()):
                self.stations_listbox.select_set(i)
            
            # 선택된 역사 업데이트
            self.selected_stations.clear()
            for i in range(self.stations_listbox.size()):
                station_text = self.stations_listbox.get(i)
                # "역사명(호선) [station_code]" 형식에서 코드 추출
                station_code = station_text.split("[")[1].split("]")[0]
                self.selected_stations.add(station_code)
            
            # 선택 개수 레이블 업데이트
            count = len(self.selected_stations)
            self.station_count_label.config(text=f"({count}개 선택)")
            
            # 상태바 업데이트
            self.update_status_bar()
            
            self.log_message(f"✅ 모든 역사 선택됨 ({count}개)")
            
        except Exception as e:
            self.logger.error(f"전체 역사 선택 중 오류: {e}")
    
    def deselect_all_stations(self):
        """모든 역사 선택 해제"""
        try:
            # 모든 선택 해제
            self.stations_listbox.select_clear(0, tk.END)
            self.selected_stations.clear()
            
            # 선택 개수 레이블 업데이트
            self.station_count_label.config(text="(0개 선택)")
            
            # 상태바 업데이트
            self.update_status_bar()
            
            self.log_message("🔄 모든 역사 선택 해제됨")
            
        except Exception as e:
            self.logger.error(f"전체 역사 해제 중 오류: {e}")
        
    def create_selection_section(self, parent, row):
        """역사 및 시설물 선택 섹션 생성"""
        selection_frame = ttk.LabelFrame(parent, text="🎯 생성 대상 선택", padding="10")
        selection_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        selection_frame.columnconfigure(0, weight=1)
        selection_frame.columnconfigure(1, weight=1)
        selection_frame.rowconfigure(1, weight=1)
        
        # 역사 선택
        station_header_frame = ttk.Frame(selection_frame)
        station_header_frame.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        station_header_frame.columnconfigure(0, weight=1)
        
        # 제목과 개수 표시 프레임
        station_title_frame = ttk.Frame(station_header_frame)
        station_title_frame.grid(row=0, column=0, sticky=(tk.W, tk.E))
        ttk.Label(station_title_frame, text="대상 역사:").pack(side=tk.LEFT)
        self.station_count_label = ttk.Label(station_title_frame, text="(0개 선택)", foreground="blue")
        self.station_count_label.pack(side=tk.RIGHT)
        
        # 전체 선택/해제 버튼 프레임
        station_buttons_frame = ttk.Frame(station_header_frame)
        station_buttons_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(5, 0))
        
        # 전체 선택/해제 버튼들 (오른쪽 정렬)
        ttk.Button(
            station_buttons_frame, 
            text="전체 선택", 
            command=self.select_all_stations,
            width=8
        ).pack(side=tk.RIGHT, padx=(5, 0))
        
        ttk.Button(
            station_buttons_frame, 
            text="전체 해제", 
            command=self.deselect_all_stations,
            width=8
        ).pack(side=tk.RIGHT)
        
        self.stations_listbox = tk.Listbox(
            selection_frame, 
            selectmode=tk.MULTIPLE, 
            height=8,
            exportselection=False  # 포커스 잃어도 선택 상태 유지
        )
        self.stations_listbox.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 5))
        self.stations_listbox.bind('<<ListboxSelect>>', self.on_station_select)
        
        # 시설물 유형 선택
        facility_header_frame = ttk.Frame(selection_frame)
        facility_header_frame.grid(row=0, column=1, sticky=(tk.W, tk.E), pady=(0, 5))
        facility_header_frame.columnconfigure(0, weight=1)
        
        # 제목과 개수 표시 프레임
        facility_title_frame = ttk.Frame(facility_header_frame)
        facility_title_frame.grid(row=0, column=0, sticky=(tk.W, tk.E))
        ttk.Label(facility_title_frame, text="대상 시설물 유형:").pack(side=tk.LEFT)
        self.facility_count_label = ttk.Label(facility_title_frame, text="(0개 선택)", foreground="blue")
        self.facility_count_label.pack(side=tk.RIGHT)
        
        # 전체 선택/해제 버튼 프레임
        facility_buttons_frame = ttk.Frame(facility_header_frame)
        facility_buttons_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(5, 0))
        
        # 전체 선택/해제 버튼들 (오른쪽 정렬)
        ttk.Button(
            facility_buttons_frame, 
            text="전체 선택", 
            command=self.select_all_facilities,
            width=8
        ).pack(side=tk.RIGHT, padx=(5, 0))
        
        ttk.Button(
            facility_buttons_frame, 
            text="전체 해제", 
            command=self.deselect_all_facilities,
            width=8
        ).pack(side=tk.RIGHT)
        
        self.facilities_listbox = tk.Listbox(
            selection_frame, 
            selectmode=tk.MULTIPLE, 
            height=8,
            exportselection=False  # 포커스 잃어도 선택 상태 유지
        )
        self.facilities_listbox.grid(row=1, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(5, 0))
        self.facilities_listbox.bind('<<ListboxSelect>>', self.on_facility_select)
        
        # 스크롤바 추가
        stations_scrollbar = ttk.Scrollbar(selection_frame, orient=tk.VERTICAL, command=self.stations_listbox.yview)
        self.stations_listbox.configure(yscrollcommand=stations_scrollbar.set)
        stations_scrollbar.grid(row=1, column=0, sticky=(tk.E, tk.N, tk.S))
        
        facilities_scrollbar = ttk.Scrollbar(selection_frame, orient=tk.VERTICAL, command=self.facilities_listbox.yview)
        self.facilities_listbox.configure(yscrollcommand=facilities_scrollbar.set)
        facilities_scrollbar.grid(row=1, column=1, sticky=(tk.E, tk.N, tk.S))
        
    def create_button_section(self, parent, row):
        """버튼 섹션 생성"""
        button_frame = ttk.Frame(parent)
        button_frame.grid(row=row, column=0, columnspan=3, pady=(0, 10))
        
        ttk.Button(button_frame, text="📊 Excel 분석", command=self.analyze_excel).pack(side=tk.LEFT, padx=(0, 10))
        self.facility_config_button = ttk.Button(button_frame, text="⚙️ 시설물 설정", command=self.open_facility_config, state='disabled')
        self.facility_config_button.pack(side=tk.LEFT, padx=(0, 5))
        
        # 시설물 설정 상태 표시 라벨
        self.config_status_label = ttk.Label(button_frame, text="❌ 설정 없음", foreground="red")
        self.config_status_label.pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Button(button_frame, text="🔄 메타데이터 생성", command=self.generate_metadata).pack(side=tk.LEFT, padx=(0, 10))
        self.export_button = ttk.Button(button_frame, text="📤 내보내기", command=self.export_results, state='disabled')
        self.export_button.pack(side=tk.LEFT, padx=(0, 10))
        ttk.Button(button_frame, text="🗑️ 초기화", command=self.reset_ui).pack(side=tk.LEFT)
        
    def create_log_section(self, parent, row):
        """로그 출력 섹션 생성"""
        log_frame = ttk.LabelFrame(parent, text="📋 작업 로그", padding="10")
        log_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        self.log_text = ScrolledText(log_frame, height=10, width=80)
        self.log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
    def create_status_section(self, parent, row):
        """상태바 섹션 생성"""
        self.status_var = tk.StringVar(value="준비")
        status_label = ttk.Label(parent, textvariable=self.status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_label.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E))
        
    def log_message(self, message: str):
        """로그 메시지 출력"""
        self.log_text.insert(tk.END, f"{message}\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()
        
    def set_status(self, status: str):
        """상태바 업데이트"""
        self.status_var.set(status)
        self.root.update_idletasks()
        
    def browse_excel_file(self):
        """Excel 파일 선택"""
        filename = filedialog.askopenfilename(
            title="Excel 파일 선택",
            filetypes=[("Excel files", "*.xlsx *.xls"), ("All files", "*.*")]
        )
        if filename:
            self.excel_file_path.set(filename)
            
    def browse_output_dir(self):
        """출력 디렉토리 선택"""
        dirname = filedialog.askdirectory(title="출력 디렉토리 선택")
        if dirname:
            self.output_directory.set(dirname)
            
    def analyze_excel(self):
        """Excel 파일 분석"""
        if not self.excel_file_path.get():
            messagebox.showerror("오류", "Excel 파일을 선택해주세요.")
            return
            
        def analyze():
            try:
                self.set_status("Excel 파일 분석 중...")
                self.log_message("📊 Excel 파일 분석 시작...")
                
                # Excel 파일 로드 (필요한 시트만)
                self.excel_processor = ExcelProcessor(self.excel_file_path.get())
                required_sheets = ['시설물유형', '역사정보']  # 시설물 일괄등록에 필요한 시트만
                if not self.excel_processor.load_excel(required_sheets):
                    raise Exception("Excel 파일 로드 실패")
                
                # 시설물 유형 로드
                facility_df = self.excel_processor.get_facility_types_sheet()
                if facility_df is not None:
                    self.metadata_generator.load_facility_types(facility_df)
                    self.update_facilities_listbox()
                    
                # 역사 정보 로드
                station_df = self.excel_processor.get_station_metadata_sheet()
                if station_df is not None:
                    self.metadata_generator.load_stations(station_df)
                    self.update_stations_listbox()
                
                # 시설물 일괄등록에서는 IO 템플릿 생성 과정 생략
                self.log_message("🔍 시설물 일괄등록 모드: IO 시트 분석을 건너뜁니다.")
                self.log_message("  - 시설물 유형별 약칭과 개수 설정만으로 Excel을 생성합니다.")
                
                self.log_message(f"✅ 분석 완료: 시설물 유형 {len(self.metadata_generator.facility_types)}개, 역사 {len(self.metadata_generator.stations)}개")
                self.set_status("분석 완료")
                
                # 시설물 설정 버튼 활성화
                self.facility_config_button.config(state='normal')
                
            except Exception as e:
                self.log_message(f"❌ 분석 실패: {e}")
                self.set_status("분석 실패")
                messagebox.showerror("오류", f"Excel 파일 분석 중 오류가 발생했습니다:\n{e}")
        
        # 백그라운드 스레드에서 실행
        threading.Thread(target=analyze, daemon=True).start()
        
    def get_station_facility_config_status(self, station_code):
        """특정 역사의 시설물 설정 상태 확인 (역사코드 기준)"""
        try:
            config_dir = Path("config")
            
            # 시설물 개수 파일 확인
            counts_file = config_dir / "facility_counts.json"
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
            self.logger.error(f"역사 {station_code} 설정 상태 확인 중 오류: {e}")
            return False, 0
    
    def update_stations_listbox(self):
        """역사 목록 업데이트 (설정 상태 포함)"""
        self.stations_listbox.delete(0, tk.END)
        
        for station_code, station in self.metadata_generator.stations.items():
            # 기본 역사 정보
            base_text = f"{station.station_name}({station.line_number}호선) [{station_code}]"
            
            # 시설물 설정 상태 확인
            has_config, facility_count = self.get_station_facility_config_status(station_code)
            
            if has_config:
                status_text = f" ✅ ({facility_count}개 시설물)"
            else:
                status_text = f" ❌ (설정 필요)"
                
            display_text = base_text + status_text
            self.stations_listbox.insert(tk.END, display_text)
            
    def update_facilities_listbox(self):
        """시설물 유형 목록 업데이트"""
        self.facilities_listbox.delete(0, tk.END)
        # 리스트박스 인덱스와 시설물 코드 매핑을 저장
        self.facility_index_to_code = {}
        
        index = 0
        for code, facility_type in self.metadata_generator.facility_types.items():
            display_text = f"{facility_type.name} ({code})"
            self.facilities_listbox.insert(tk.END, display_text)
            self.facility_index_to_code[index] = code
            index += 1
        
        self.log_message(f"🔍 시설물 매핑 완료: {len(self.facility_index_to_code)}개")
            
    def generate_metadata(self):
        """메타데이터 생성"""
        if not self.excel_processor:
            messagebox.showerror("오류", "먼저 Excel 파일을 분석해주세요.")
            return
            
        # 역사 선택 처리
        if not self.selected_stations:
            # 저장된 선택이 없으면 현재 리스트박스 선택 확인
            for i in self.stations_listbox.curselection():
                station_text = self.stations_listbox.get(i)
                # 역사코드 추출: "[134]" 형식에서 134 추출
                import re
                match = re.search(r'\[(\d+)\]', station_text)
                if match:
                    station_code = match.group(1)
                    self.selected_stations.add(station_code)
                    self.log_message(f"🔍 역사 선택: {station_text} -> 코드: {station_code}")
                else:
                    self.log_message(f"⚠️ 역사코드 추출 실패: {station_text}")
                
        if not self.selected_stations:
            messagebox.showerror("오류", "생성할 역사를 선택해주세요.")
            return
            
        selected_stations = list(self.selected_stations)
        if not selected_stations:
            messagebox.showerror("오류", "역사 정보가 없습니다. 먼저 Excel 파일을 분석해주세요.")
            return
            
        # 선택된 시설물 유형들 가져오기 (저장된 선택 정보 사용)
        if not self.selected_facilities:
            # 저장된 선택이 없으면 현재 리스트박스 선택 확인
            self.log_message(f"🔍 리스트박스 선택 개수: {len(self.facilities_listbox.curselection())}")
            
            for i in self.facilities_listbox.curselection():
                facility_text = self.facilities_listbox.get(i)
                self.log_message(f"🔍 리스트박스 인덱스 {i}: '{facility_text}'")
                
                # 텍스트 파싱 대신 인덱스 매핑 사용
                if hasattr(self, 'facility_index_to_code') and i in self.facility_index_to_code:
                    facility_code_str = self.facility_index_to_code[i]
                    self.selected_facilities.add(facility_code_str)
                    self.log_message(f"🔍 매핑 성공: 인덱스 {i} -> 코드: {facility_code_str}")
                else:
                    # 매핑이 없으면 텍스트 파싱 시도
                    self.log_message(f"⚠️ 매핑 실패, 텍스트 파싱 시도: '{facility_text}'")
                    import re
                    match = re.search(r'\((\d+)\)$', facility_text)
                    if match:
                        facility_code_str = match.group(1)
                        self.selected_facilities.add(facility_code_str)
                        self.log_message(f"🔍 텍스트 파싱 성공: {facility_text} -> 코드: {facility_code_str}")
                    else:
                        self.log_message(f"❌ 텍스트 파싱도 실패: {facility_text}")
                        continue
            
        if not self.selected_facilities:
            messagebox.showerror("오류", "생성할 시설물 유형을 선택해주세요.")
            return
            
        selected_facilities = list(self.selected_facilities)
        
        # 고정 수량 시설물들도 체크된 경우에만 포함 (자동 추가 제거)
        self.log_message(f"� 사용자가 선택한 시설물만 생성: {selected_facilities}")
        
        def generate():
            try:
                self.set_status("메타데이터 생성 중...")
                self.log_message(f"🔄 메타데이터 생성 시작: 역사 {len(selected_stations)}개, 시설물 {len(selected_facilities)}개")
                self.log_message(f"🔍 선택된 역사: {selected_stations}")
                self.log_message(f"🔍 선택된 시설물: {selected_facilities}")
                self.log_message(f"🔍 시설물 설정 상태: {self.facility_config is not None}")
                
                if self.facility_config:
                    self.log_message(f"🔍 시설물 설정 내용: {list(self.facility_config.keys())}")
                else:
                    self.log_message("⚠️ 시설물 설정이 없습니다! '⚙️ 시설물 설정' 버튼을 먼저 클릭하세요.")
                
                # 생성 설정 (시설물 일괄등록용으로 간소화)
                config = GenerationConfig(
                    station_codes=selected_stations,
                    facility_types=selected_facilities
                )
                
                # 시설물 일괄등록용 데이터 생성 (IO 메타데이터가 아닌 시설물 인스턴스)
                if not self.facility_config:
                    self.log_message("🔄 시설물 설정이 없어 자동 로드를 시도합니다...")
                    self.auto_load_facility_config()
                    
                    if not self.facility_config:
                        messagebox.showerror("오류", "시설물 설정이 필요합니다. '⚙️ 시설물 설정' 버튼을 먼저 클릭하여 설정을 완료하세요.")
                        return
                    else:
                        self.log_message("✅ 저장된 시설물 설정을 성공적으로 로드했습니다!")
                
                # facility_config의 counts 내용 확인
                self.log_message(f"🔍 시설물 개수 설정 확인:")
                for fac_type in selected_facilities:
                    if fac_type in self.facility_config['counts']:
                        self.log_message(f"  - {fac_type}: {self.facility_config['counts'][fac_type]}")
                    else:
                        self.log_message(f"  - {fac_type}: 설정 없음")
                
                all_facility_instances = []
                
                for station_code in selected_stations:
                    if station_code in self.metadata_generator.stations:
                        station = self.metadata_generator.stations[station_code]
                        station_key = station_code  # 역사코드 직접 사용
                        
                        self.log_message(f"🔍 역사 처리: {station.station_name}({station_key})")
                        
                        # 해당 역사에서 생성할 시설물 유형들과 개수 정보 수집
                        station_facility_counts = {}
                        
                        for fac_type in selected_facilities:
                            count = self.facility_config['counts'].get(fac_type, {}).get(station_key, 0)
                            self.log_message(f"  🔍 시설물 {fac_type} 설정 확인: {self.facility_config['counts'].get(fac_type, '없음')}")
                            if count > 0:
                                station_facility_counts[fac_type] = count
                                self.log_message(f"  📊 {station.station_name}({station_key}) - 시설물 {fac_type}: {count}개")
                            else:
                                self.log_message(f"  ⚠️ {station.station_name}({station_key}) - 시설물 {fac_type}: {count}개 (제외됨)")
                        
                        self.log_message(f"  🔍 최종 station_facility_counts: {station_facility_counts}")
                        
                        if station_facility_counts:
                            # 시설물 유형 정보를 FacilityMetadataGenerator에 전달
                            self.facility_generator.facility_types = self.metadata_generator.facility_types
                            
                            # 24번 시설물 상선/하선 정보 가져오기
                            air_cleaner_counts = {}
                            if 'air_cleaner_counts' in self.facility_config and '24' in self.facility_config['air_cleaner_counts']:
                                if station_key in self.facility_config['air_cleaner_counts']['24']:
                                    air_cleaner_counts = {'24': self.facility_config['air_cleaner_counts']['24'][station_key]}
                            
                            # 개별 부속시설물 정보 가져오기
                            individual_sub_counts = {}
                            if 'individual_sub_counts' in self.facility_config:
                                for facility_code, station_data in self.facility_config['individual_sub_counts'].items():
                                    if station_key in station_data:
                                        individual_sub_counts[facility_code] = station_data[station_key]
                            
                            # 환기시설 구조 데이터 가져오기
                            ventilation_structures = self.facility_config.get('ventilation_structures', {})
                            
                            # 시설물 인스턴스 생성 (IO 템플릿 없이)
                            instances = self.facility_generator.generate_facility_instances(
                                station,
                                list(station_facility_counts.keys()),
                                {},  # facility_data 빈 딕셔너리 (IO 시트 미사용)
                                self.facility_config['sub_counts'],  # 부속시설물 개수 정보
                                station_facility_counts,  # 시설물 개수 정보
                                air_cleaner_counts,  # 24번 시설물 상선/하선 정보
                                individual_sub_counts,  # 개별 부속시설물 정보
                                ventilation_structures  # 환기시설 구조 정보
                            )
                            all_facility_instances.extend(instances)
                            self.log_message(f"  ✅ {station.station_name}: {len(instances)}개 시설물 인스턴스 생성")
                
                # 생성된 데이터 저장
                self.last_generated_metadata = all_facility_instances  # 시설물 인스턴스를 저장
                self.last_selected_stations = selected_stations
                self.last_selected_facilities = selected_facilities
                
                # 내보내기 버튼 활성화
                self.export_button.config(state='normal')
                
                self.log_message(f"✅ 시설물 데이터 준비 완료: {len(all_facility_instances)}개 인스턴스")
                self.set_status(f"준비 완료: {len(all_facility_instances)}개")
                messagebox.showinfo("완료", f"시설물 {len(all_facility_instances)}개가 준비되었습니다.\n'📤 내보내기' 버튼을 클릭하여 Excel 파일로 저장하세요.")
                    
            except Exception as e:
                self.log_message(f"❌ 생성 실패: {e}")
                self.set_status("생성 실패")
                messagebox.showerror("오류", f"메타데이터 생성 중 오류가 발생했습니다:\n{e}")
        
        # 백그라운드 스레드에서 실행
        threading.Thread(target=generate, daemon=True).start()
        
    def export_results(self):
        """결과 내보내기"""
        if not hasattr(self, 'last_generated_metadata') or not self.last_generated_metadata:
            messagebox.showerror("오류", "내보낼 메타데이터가 없습니다. 먼저 메타데이터를 생성해주세요.")
            return
        
        def export():
            try:
                self.set_status("결과 내보내기 중...")
                self.log_message("📤 시설물 일괄등록 파일 생성 시작...")
                
                # 이미 생성된 시설물 인스턴스 사용
                all_facility_instances = self.last_generated_metadata
                self.log_message(f"🏗️ 시설물 일괄등록 데이터: {len(all_facility_instances)}개 인스턴스")
                
                # 시설물 일괄등록 Excel 파일 생성
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                batch_facility_file = self.facility_generator.output_dir / f"시설물_일괄등록_{timestamp}.xlsx"
                
                if self.facility_generator.export_to_excel(all_facility_instances, str(batch_facility_file)):
                    self.log_message(f"✅ 시설물 일괄등록 파일 생성: {batch_facility_file.name}")
                    self.log_message(f"  - 총 {len(all_facility_instances)}개 시설물 인스턴스 포함")
                else:
                    self.log_message("⚠️ 시설물 일괄등록 파일 생성 실패")
                
                # 원본 파일 보호 정보 로깅
                if self.excel_file_path.get():
                    backup_info = self.facility_generator.create_backup_info(self.excel_file_path.get())
                    self.log_message("🔒 원본 파일 보호 정보:")
                    self.log_message(f"  - 원본 파일: {Path(backup_info['원본파일경로']).name}")
                    self.log_message(f"  - 처리 상태: {backup_info['처리상태']}")
                
                self.set_status("내보내기 완료")
                
                # 완료 메시지와 파일 열기 옵션
                result_msg = f"""시설물 일괄등록 파일 생성이 완료되었습니다!

생성된 파일:
• 시설물 일괄등록: {batch_facility_file.name}

출력 폴더를 여시겠습니까?"""
                
                if messagebox.askyesno("완료", result_msg):
                    # 출력 폴더 열기
                    import subprocess
                    import sys
                    if sys.platform == "win32":
                        subprocess.run(["explorer", str(batch_facility_file.parent)])
                    elif sys.platform == "darwin":
                        subprocess.run(["open", str(batch_facility_file.parent)])
                
            except Exception as e:
                self.log_message(f"❌ 내보내기 실패: {e}")
                self.set_status("내보내기 실패")
                messagebox.showerror("오류", f"결과 내보내기 중 오류가 발생했습니다:\n{e}")
        
        # 백그라운드 스레드에서 실행
        threading.Thread(target=export, daemon=True).start()
    
    def open_facility_config(self):
        """시설물 설정 대화상자 열기"""
        if not self.metadata_generator.facility_types:
            messagebox.showerror("오류", "먼저 Excel 파일을 분석해주세요.")
            return
        
        # 대상 역사 결정 (선택된 역사 사용)
        target_station_codes = list(self.selected_stations)
        
        if not target_station_codes:
            messagebox.showerror("오류", "역사를 선택해주세요.")
            return
        
        # 선택된 역사의 정보 수집 (역사코드 키 사용)
        target_stations = {}  # {station_code: station_info}
        for station_code in target_station_codes:
            if station_code in self.metadata_generator.stations:
                station_info = self.metadata_generator.stations[station_code]
                # 키: 역사코드 직접 사용 (예: 134, 133, 132)
                target_stations[station_code] = station_info
        
        # 시설물 설정 대화상자 열기
        facility_dict = {code: fac.name for code, fac in self.metadata_generator.facility_types.items()}
        
        # 디버그: 로드된 시설물 타입 확인
        self.log_message(f"🔍 로드된 시설물 타입: {sorted(facility_dict.keys())}")
        if "53" in facility_dict:
            self.log_message("✅ 53번이 포함되어 있습니다!")
        else:
            self.log_message("⚠️ 53번이 누락되었습니다!")
        
        # 시설물 유형 유효성 확인 (간소화)
        if not facility_dict:
            self.log_message("⚠️ 시설물 유형이 로드되지 않았습니다.")
            return
        
        dialog = FacilityConfigDialog(
            self.root,
            facility_dict,
            target_stations
        )
        
        result = dialog.show()
        
        if result:
            self.facility_config = result
            self.log_message("✅ 시설물 설정이 완료되었습니다.")
            self.log_message(f"  - 약칭 설정: {len(result['abbreviations'])}개")
            self.log_message(f"  - 개수 설정: {len(result['counts'])}개 시설물")
            self.log_message(f"  - 부속시설물: {len(result['sub_counts'])}개 설정")
            
            # UI 상태 업데이트
            self.update_config_status()
            
            # 역사 목록 새로고침 (설정 상태 업데이트)
            self.update_stations_listbox()
            
            # 시설물 생성기에 설정 적용
            self.facility_generator.facility_abbreviations.update(result['abbreviations'])
        else:
            self.log_message("시설물 설정이 취소되었습니다.")
        
    def reset_ui(self):
        """UI 초기화"""
        self.excel_file_path.set("")
        self.stations_listbox.delete(0, tk.END)
        self.facilities_listbox.delete(0, tk.END)
        self.log_text.delete(1.0, tk.END)
        self.set_status("준비")
        self.excel_processor = None
        self.metadata_generator = MetadataGenerator()
        self.last_generated_metadata = []
        self.selected_stations.clear()
        self.selected_facilities.clear()
        self.station_count_label.config(text="(0개 선택)")
        self.facility_count_label.config(text="(0개 선택)")
        self.export_button.config(state='disabled')
        self.facility_config_button.config(state='disabled')
        self.facility_config = None
        self.log_message("🔄 인터페이스가 초기화되었습니다.")
        
    def auto_load_excel(self):
        """프로그램 시작 시 자동으로 Excel 파일 로드"""
        try:
            # 워크스페이스에서 Excel 파일 찾기
            workspace_path = Path.cwd()
            excel_files = list(workspace_path.glob("*.xlsx"))
            
            # 특정 파일명 우선 순위
            preferred_names = [
                "기준정보.xlsx",
                "IO_Template_v5.7.xlsx", 
                "template.xlsx"
            ]
            
            target_file = None
            
            # 우선순위 파일 먼저 찾기
            for preferred in preferred_names:
                preferred_path = workspace_path / preferred
                if preferred_path.exists():
                    target_file = preferred_path
                    break
            
            # 우선순위 파일이 없으면 첫 번째 xlsx 파일 사용
            if not target_file and excel_files:
                target_file = excel_files[0]
            
            if target_file:
                self.log_message(f"🔍 자동 Excel 파일 발견: {target_file.name}")
                self.excel_file_path.set(str(target_file))
                
                # 파일 분석 실행 (비동기)
                def auto_analyze():
                    self.analyze_excel()
                
                # UI 업데이트 후 분석 실행
                self.root.after(100, auto_analyze)
                
            else:
                self.log_message("📋 Excel 파일을 찾을 수 없습니다. 수동으로 로드해주세요.")
                
        except Exception as e:
            self.log_message(f"⚠️ 자동 로드 중 오류: {e}")

    def auto_load_facility_config(self):
        """저장된 시설물 설정 자동 로드"""
        try:
            config_dir = Path("config")
            if not config_dir.exists():
                self.log_message("📁 설정 폴더가 없습니다. 시설물 설정을 먼저 해주세요.")
                return
            
            # 설정 파일들 확인
            files_to_check = [
                "facility_abbreviations.json",
                "facility_counts.json", 
                "ventilation_structures.json"
            ]
            
            missing_files = []
            for file_name in files_to_check:
                if not (config_dir / file_name).exists():
                    missing_files.append(file_name)
            
            if missing_files:
                self.log_message(f"📋 일부 설정 파일이 누락됨: {', '.join(missing_files)}")
                return
            
            # 설정 파일들 로드
            config_data = {}
            
            # 1. 시설물 개수 설정 로드
            with open(config_dir / "facility_counts.json", 'r', encoding='utf-8') as f:
                counts_data = json.load(f)
                config_data['counts'] = counts_data
            
            # 2. 시설물 약칭 설정 로드  
            with open(config_dir / "facility_abbreviations.json", 'r', encoding='utf-8') as f:
                abbr_data = json.load(f)
                config_data['abbreviations'] = abbr_data
            
            # 3. 환기시설 구조 설정 로드
            with open(config_dir / "ventilation_structures.json", 'r', encoding='utf-8') as f:
                vent_data = json.load(f)
                config_data['ventilation_structures'] = vent_data
            
            # 기본 구조 설정
            config_data['sub_counts'] = {}  # 부속시설물 개수
            config_data['air_cleaner_counts'] = {}  # 24번 시설물 상선/하선
            config_data['individual_sub_counts'] = {}  # 개별 부속시설물
            
            self.facility_config = config_data
            self.log_message("🔧 저장된 시설물 설정을 자동으로 로드했습니다!")
            
            # 설정된 역사와 시설물 정보 표시
            if 'counts' in config_data:
                total_facilities = len(config_data['counts'])
                stations_with_settings = set()
                for facility_type, station_counts in config_data['counts'].items():
                    stations_with_settings.update([k for k, v in station_counts.items() if v > 0])
                
                self.log_message(f"📊 설정 현황: 시설물 {total_facilities}개 유형, 역사 {len(stations_with_settings)}곳")
            
            # UI 상태 업데이트
            self.update_config_status()
            
            # 시설물 생성기에 약칭 설정 적용
            if 'abbreviations' in config_data:
                self.facility_generator.facility_abbreviations.update(config_data['abbreviations'])
                self.log_message(f"📝 시설물 약칭 {len(config_data['abbreviations'])}개 로드 완료")
            
            # 역사 목록 새로고침 (설정 상태 업데이트)
            if hasattr(self, 'stations_listbox') and self.metadata_generator.stations:
                self.update_stations_listbox()
            
        except Exception as e:
            self.log_message(f"⚠️ 시설물 설정 자동 로드 실패: {e}")

    def update_config_status(self):
        """시설물 설정 상태 UI 업데이트"""
        if hasattr(self, 'config_status_label'):
            if self.facility_config:
                # 설정된 역사 개수 계산
                stations_with_settings = set()
                if 'counts' in self.facility_config:
                    for facility_type, station_counts in self.facility_config['counts'].items():
                        stations_with_settings.update([k for k, v in station_counts.items() if v > 0])
                
                total_facilities = len(self.facility_config.get('counts', {}))
                self.config_status_label.config(
                    text=f"✅ 설정 완료 (역사 {len(stations_with_settings)}곳, 시설물 {total_facilities}개)",
                    foreground="green"
                )
            else:
                self.config_status_label.config(text="❌ 설정 없음", foreground="red")

    def run(self):
        """애플리케이션 실행"""
        self.root.mainloop()