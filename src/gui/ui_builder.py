"""
메인 윈도우 UI 구성 요소 관리
"""

import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText
from typing import Callable, Optional

from ..config.constants import UIConstants


class UIBuilder:
    """UI 구성 요소 빌더"""
    
    def __init__(self, root: tk.Tk):
        self.root = root
        self.components = {}
        
    def setup_window(self):
        """메인 윈도우 설정"""
        self.root.title(UIConstants.WINDOW_TITLE)
        self.root.geometry(UIConstants.WINDOW_SIZE)
        
        # 메인 프레임
        main_frame = ttk.Frame(self.root, padding="10")
        main_frame.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        # 그리드 가중치 설정
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(0, weight=1)
        main_frame.columnconfigure(1, weight=1)
        
        return main_frame
    
    def create_title_section(self, parent, row: int):
        """제목 섹션 생성"""
        title_label = ttk.Label(
            parent, 
            text=UIConstants.MAIN_TITLE,
            font=("Arial", 16, "bold")
        )
        title_label.grid(row=row, column=0, columnspan=3, pady=(0, 20))
        return title_label
    
    def create_file_section(self, parent, row: int, excel_file_var: tk.StringVar, 
                           output_dir_var: tk.StringVar, browse_excel_callback: Callable, 
                           browse_output_callback: Callable):
        """파일 선택 섹션 생성"""
        file_frame = ttk.LabelFrame(parent, text="📁 Excel 파일 선택", padding="10")
        file_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        file_frame.columnconfigure(1, weight=1)
        
        # Excel 파일 선택
        ttk.Label(file_frame, text="기존 Excel 파일:").grid(row=0, column=0, sticky=tk.W, padx=(0, 10))
        ttk.Entry(file_frame, textvariable=excel_file_var, width=50).grid(row=0, column=1, sticky=(tk.W, tk.E))
        ttk.Button(file_frame, text="찾아보기", command=browse_excel_callback).grid(row=0, column=2, padx=(10, 0))
        
        # 출력 디렉토리 선택
        ttk.Label(file_frame, text="출력 디렉토리:").grid(row=1, column=0, sticky=tk.W, padx=(0, 10), pady=(10, 0))
        ttk.Entry(file_frame, textvariable=output_dir_var, width=50).grid(row=1, column=1, sticky=(tk.W, tk.E), pady=(10, 0))
        ttk.Button(file_frame, text="찾아보기", command=browse_output_callback).grid(row=1, column=2, padx=(10, 0), pady=(10, 0))
        
        return file_frame
    
    def create_listbox_with_controls(self, parent, title: str, select_all_callback: Callable,
                                   deselect_all_callback: Callable, selection_callback: Callable):
        """리스트박스와 제어 버튼이 있는 섹션 생성"""
        # 헤더 프레임
        header_frame = ttk.Frame(parent)
        header_frame.columnconfigure(0, weight=1)
        
        # 제목과 개수 표시 프레임
        title_frame = ttk.Frame(header_frame)
        title_frame.grid(row=0, column=0, sticky=(tk.W, tk.E))
        ttk.Label(title_frame, text=title).pack(side=tk.LEFT)
        
        count_label = ttk.Label(title_frame, text="(0개 선택)", foreground="blue")
        count_label.pack(side=tk.RIGHT)
        
        # 전체 선택/해제 버튼 프레임
        buttons_frame = ttk.Frame(header_frame)
        buttons_frame.grid(row=1, column=0, sticky=(tk.W, tk.E), pady=(5, 0))
        
        ttk.Button(
            buttons_frame, 
            text="전체 선택", 
            command=select_all_callback,
            width=8
        ).pack(side=tk.RIGHT, padx=(5, 0))
        
        ttk.Button(
            buttons_frame, 
            text="전체 해제", 
            command=deselect_all_callback,
            width=8
        ).pack(side=tk.RIGHT)
        
        # 리스트박스
        listbox = tk.Listbox(
            parent, 
            selectmode=tk.MULTIPLE, 
            height=8,
            exportselection=False
        )
        listbox.bind('<<ListboxSelect>>', selection_callback)
        
        # 스크롤바
        scrollbar = ttk.Scrollbar(parent, orient=tk.VERTICAL, command=listbox.yview)
        listbox.configure(yscrollcommand=scrollbar.set)
        
        return header_frame, listbox, scrollbar, count_label
    
    def create_button_section(self, parent, row: int, callbacks: dict):
        """버튼 섹션 생성 - 의존성에 따라 구분"""
        # 메인 버튼 프레임
        main_button_frame = ttk.LabelFrame(parent, text="🔧 작업 실행", padding="10")
        main_button_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E), pady=(0, 10))
        
        # 첫 번째 줄: 기본 분석 및 설정
        first_row = ttk.Frame(main_button_frame)
        first_row.pack(fill=tk.X, pady=(0, 10))
        
        buttons = {}
        
        # Excel 분석 버튼
        buttons['analyze'] = ttk.Button(
            first_row, 
            text=UIConstants.ANALYZE_BUTTON, 
            command=callbacks.get('analyze')
        )
        buttons['analyze'].pack(side=tk.LEFT, padx=(0, 10))
        
        # 시설물 설정 버튼
        buttons['config'] = ttk.Button(
            first_row, 
            text=UIConstants.CONFIG_BUTTON, 
            command=callbacks.get('config'),
            state='disabled'
        )
        buttons['config'].pack(side=tk.LEFT, padx=(0, 10))
        
        # 초기화 버튼
        buttons['reset'] = ttk.Button(
            first_row, 
            text=UIConstants.RESET_BUTTON, 
            command=callbacks.get('reset')
        )
        buttons['reset'].pack(side=tk.RIGHT)
        
        # 두 번째 줄: 메타데이터 생성 (의존성 있음)
        metadata_frame = ttk.LabelFrame(main_button_frame, text="📊 시설물 메타데이터 (Excel 분석 → 시설물 설정 → 메타데이터 생성 → 시설물 정보 내보내기)", 
                                       padding="5")
        metadata_frame.pack(fill=tk.X, pady=(0, 10))
        
        # 메타데이터 생성 버튼
        buttons['generate'] = ttk.Button(
            metadata_frame, 
            text=UIConstants.GENERATE_BUTTON, 
            command=callbacks.get('generate')
        )
        buttons['generate'].pack(side=tk.LEFT, padx=(0, 10))
        
        # 내보내기 버튼
        buttons['export'] = ttk.Button(
            metadata_frame, 
            text=UIConstants.EXPORT_BUTTON, 
            command=callbacks.get('export'),
            state='disabled'
        )
        buttons['export'].pack(side=tk.LEFT, padx=(0, 10))
        
        # 세 번째 줄: 독립적 기능
        independent_frame = ttk.LabelFrame(main_button_frame, text="🏗️ 환기시설 구조 (Excel 분석 → 시설물 설정 → 환기시설 구조 내보내기)", 
                                         padding="5")
        independent_frame.pack(fill=tk.X)
        
        # 환기시설 구조 내보내기 버튼
        buttons['ventilation_export'] = ttk.Button(
            independent_frame, 
            text="🏗️ 환기시설 구조 내보내기", 
            command=callbacks.get('ventilation_export'),
            state='disabled'
        )
        buttons['ventilation_export'].pack(side=tk.LEFT)
        
        return buttons
    
    def create_log_section(self, parent, row: int):
        """로그 출력 섹션 생성"""
        log_frame = ttk.LabelFrame(parent, text="📋 작업 로그", padding="10")
        log_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        log_frame.columnconfigure(0, weight=1)
        log_frame.rowconfigure(0, weight=1)
        
        log_text = ScrolledText(
            log_frame, 
            height=10, 
            width=80,
            wrap=tk.WORD  # 단어 단위로 줄바꿈
        )
        log_text.grid(row=0, column=0, sticky=(tk.W, tk.E, tk.N, tk.S))
        
        return log_text
    
    def create_status_section(self, parent, row: int):
        """상태바 섹션 생성"""
        status_var = tk.StringVar(value=UIConstants.STATUS_READY)
        status_label = ttk.Label(parent, textvariable=status_var, relief=tk.SUNKEN, anchor=tk.W)
        status_label.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E))
        
        return status_var, status_label