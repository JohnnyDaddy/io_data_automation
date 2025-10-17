"""
타입 힌트 정의
"""

from typing import Dict, List, Set, Optional, Union, Callable, Any, TypeVar, Protocol
from pathlib import Path
import tkinter as tk
from tkinter import ttk

# 기본 타입 별칭
StationCode = str
FacilityCode = str
FacilityName = str
StationName = str

# 딕셔너리 타입
FacilityDict = Dict[FacilityCode, FacilityName]
StationDict = Dict[StationCode, Any]  # StationInfo 객체
ConfigDict = Dict[str, Any]
CountsDict = Dict[FacilityCode, Dict[StationCode, int]]

# 컬렉션 타입
StationCodes = Set[StationCode]
FacilityCodes = Set[FacilityCode]
FacilityInstances = List[Any]  # FacilityInstance 객체들

# UI 관련 타입
TkWidget = Union[tk.Widget, ttk.Widget]
EventHandler = Callable[[tk.Event], None]
ButtonCallback = Callable[[], None]

# 파일 경로 타입
FilePath = Union[str, Path]
DirectoryPath = Union[str, Path]

# 제네릭 타입
T = TypeVar('T')
ConfigValue = Union[str, int, float, bool, Dict[str, Any], List[Any]]

# 프로토콜 정의
class Loggable(Protocol):
    """로깅 가능한 객체 프로토콜"""
    def log_message(self, message: str) -> None:
        ...

class Configurable(Protocol):
    """설정 가능한 객체 프로토콜"""
    def load_config(self) -> Optional[ConfigDict]:
        ...
    
    def save_config(self, config: ConfigDict) -> None:
        ...

class UIComponent(Protocol):
    """UI 컴포넌트 프로토콜"""
    def setup_ui(self) -> None:
        ...
    
    def update_ui(self) -> None:
        ...

# 콜백 함수 타입
SelectionCallback = Callable[[List[str]], None]
ValidationCallback = Callable[[Any], bool]
ProcessingCallback = Callable[[Any], Any]

# 결과 타입
ProcessingResult = Union[bool, str, Exception]
ValidationResult = Union[bool, ValidationError]