"""
에러 처리 및 예외 관리 유틸리티
"""

import functools
from typing import Callable, Any, Optional, Type
from loguru import logger
from tkinter import messagebox


class ErrorHandler:
    """에러 처리 유틸리티"""
    
    @staticmethod
    def handle_gui_error(error_title: str = "오류", 
                        show_messagebox: bool = True,
                        log_error: bool = True,
                        return_value: Any = None):
        """GUI 에러 처리 데코레이터"""
        def decorator(func: Callable) -> Callable:
            @functools.wraps(func)
            def wrapper(*args, **kwargs):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if log_error:
                        logger.error(f"{func.__name__} 실행 중 오류: {e}")
                    
                    if show_messagebox:
                        messagebox.showerror(error_title, f"{func.__name__} 중 오류가 발생했습니다:\\n{e}")
                    
                    return return_value
            return wrapper
        return decorator
    
    @staticmethod
    def handle_background_error(log_message: str = "", 
                              continue_on_error: bool = False):
        """백그라운드 작업 에러 처리 데코레이터"""
        def decorator(func: Callable) -> Callable:
            @functools.wraps(func)
            def wrapper(*args, **kwargs):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    message = log_message or f"{func.__name__} 백그라운드 작업"
                    logger.error(f"{message} 중 오류: {e}")
                    
                    if not continue_on_error:
                        raise
                    
                    return None
            return wrapper
        return decorator
    
    @staticmethod
    def safe_execute(func: Callable, 
                    default_value: Any = None, 
                    error_message: str = "",
                    log_errors: bool = True) -> Any:
        """안전한 함수 실행"""
        try:
            return func()
        except Exception as e:
            if log_errors:
                message = error_message or f"{func.__name__ if hasattr(func, '__name__') else 'function'} 실행"
                logger.error(f"{message} 중 오류: {e}")
            return default_value
    
    @staticmethod
    def validate_input(value: Any, 
                      validator: Callable[[Any], bool],
                      error_message: str = "잘못된 입력값입니다.") -> bool:
        """입력값 검증"""
        try:
            if validator(value):
                return True
            else:
                logger.warning(f"입력값 검증 실패: {error_message}")
                return False
        except Exception as e:
            logger.error(f"입력값 검증 중 오류: {e}")
            return False


class ValidationError(Exception):
    """검증 오류"""
    pass


class ConfigurationError(Exception):
    """설정 오류"""
    pass


class DataProcessingError(Exception):
    """데이터 처리 오류"""
    pass


def create_error_context(operation_name: str):
    """에러 컨텍스트 생성"""
    class ErrorContext:
        def __init__(self):
            self.operation = operation_name
        
        def __enter__(self):
            logger.debug(f"{self.operation} 시작")
            return self
        
        def __exit__(self, exc_type, exc_val, exc_tb):
            if exc_type is not None:
                logger.error(f"{self.operation} 실행 중 오류: {exc_val}")
                return False  # 예외를 재발생시킴
            else:
                logger.debug(f"{self.operation} 완료")
            return True
    
    return ErrorContext()