"""
공통 유틸리티 함수들
"""

import re
from typing import Optional, List, Dict, Any
from pathlib import Path


class TextProcessor:
    """텍스트 처리 유틸리티"""
    
    @staticmethod
    def extract_code_from_brackets(text: str) -> Optional[str]:
        """대괄호 안의 코드 추출 예: "역사명[134]" → "134" """
        try:
            return text.split("[")[1].split("]")[0]
        except (IndexError, AttributeError):
            return None
    
    @staticmethod
    def extract_code_from_parentheses(text: str) -> Optional[str]:
        """괄호 안의 숫자 코드 추출 예: "시설물명 (25)" → "25" """
        try:
            match = re.search(r'\\((\\d+)\\)$', text)
            return match.group(1) if match else None
        except (AttributeError, TypeError):
            return None
    
    @staticmethod
    def format_display_text(base_text: str, status_icon: str, 
                          additional_info: str = "") -> str:
        """표시 텍스트 포맷팅"""
        return f"{base_text} {status_icon}" + (f" {additional_info}" if additional_info else "")


class ListBoxManager:
    """리스트박스 관리 유틸리티"""
    
    @staticmethod
    def select_all_items(listbox, selected_set: set, count_label, 
                        extract_func, update_callback=None):
        """리스트박스 전체 선택"""
        try:
            for i in range(listbox.size()):
                listbox.select_set(i)
            
            selected_set.clear()
            for i in range(listbox.size()):
                item_text = listbox.get(i)
                code = extract_func(i, item_text)
                if code:
                    selected_set.add(code)
            
            count = len(selected_set)
            count_label.config(text=f"({count}개 선택)")
            
            if update_callback:
                update_callback()
                
        except Exception as e:
            raise RuntimeError(f"전체 선택 중 오류: {e}")
    
    @staticmethod
    def deselect_all_items(listbox, selected_set: set, count_label, 
                          update_callback=None):
        """리스트박스 전체 해제"""
        try:
            listbox.select_clear(0, tk.END)
            selected_set.clear()
            count_label.config(text="(0개 선택)")
            
            if update_callback:
                update_callback()
                
        except Exception as e:
            raise RuntimeError(f"전체 해제 중 오류: {e}")
    
    @staticmethod
    def update_selection(listbox, selected_set: set, count_label, 
                        extract_func, update_callback=None):
        """선택 상태 업데이트"""
        try:
            selected_indices = listbox.curselection()
            selected_set.clear()
            
            for i in selected_indices:
                item_text = listbox.get(i)
                code = extract_func(i, item_text)
                if code:
                    selected_set.add(code)
            
            count = len(selected_set)
            count_label.config(text=f"({count}개 선택)")
            
            if update_callback:
                update_callback()
                
        except Exception:
            pass  # 선택 이벤트에서는 조용히 실패


class DataValidator:
    """데이터 검증 유틸리티"""
    
    @staticmethod
    def validate_file_path(file_path: str) -> bool:
        """파일 경로 검증"""
        if not file_path:
            return False
        
        path = Path(file_path)
        return path.exists() and path.is_file()
    
    @staticmethod
    def validate_directory_path(dir_path: str) -> bool:
        """디렉토리 경로 검증"""
        if not dir_path:
            return False
        
        path = Path(dir_path)
        return path.exists() and path.is_dir()
    
    @staticmethod
    def validate_excel_file(file_path: str) -> bool:
        """Excel 파일 검증"""
        if not DataValidator.validate_file_path(file_path):
            return False
        
        path = Path(file_path)
        return path.suffix.lower() in ['.xlsx', '.xls']
    
    @staticmethod
    def validate_selection(selected_items: set, item_name: str = "항목") -> bool:
        """선택 항목 검증"""
        if not selected_items:
            return False
        return True
    
    @staticmethod
    def validate_config_data(config: Dict[str, Any], 
                           required_keys: List[str]) -> bool:
        """설정 데이터 검증"""
        if not isinstance(config, dict):
            return False
        
        for key in required_keys:
            if key not in config:
                return False
        
        return True


class StatusManager:
    """상태 관리 유틸리티"""
    
    def __init__(self, status_var, log_callback=None):
        self.status_var = status_var
        self.log_callback = log_callback
    
    def set_status(self, status: str, log_message: str = None):
        """상태 설정"""
        self.status_var.set(status)
        
        if log_message and self.log_callback:
            self.log_callback(log_message)
    
    def set_progress_status(self, operation: str, current: int, total: int):
        """진행 상태 설정"""
        percentage = (current / total * 100) if total > 0 else 0
        status = f"{operation}: {current}/{total} ({percentage:.1f}%)"
        self.status_var.set(status)


# tkinter import 추가
import tkinter as tk