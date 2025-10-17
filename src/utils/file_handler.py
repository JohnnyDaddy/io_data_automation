"""
파일 처리 유틸리티
"""

from pathlib import Path
from typing import Optional
from tkinter import filedialog

from ..config.constants import FilePaths


class FileHandler:
    """파일 처리 유틸리티"""
    
    @staticmethod
    def browse_excel_file() -> Optional[str]:
        """Excel 파일 선택 대화상자"""
        filename = filedialog.askopenfilename(
            title="Excel 파일 선택",
            filetypes=[("Excel files", "*.xlsx *.xls"), ("All files", "*.*")]
        )
        return filename if filename else None
    
    @staticmethod
    def browse_output_directory() -> Optional[str]:
        """출력 디렉토리 선택 대화상자"""
        dirname = filedialog.askdirectory(title="출력 디렉토리 선택")
        return dirname if dirname else None
    
    @staticmethod
    def find_excel_file_in_workspace() -> Optional[Path]:
        """워크스페이스에서 Excel 파일 자동 찾기"""
        workspace_path = Path.cwd()
        excel_files = list(workspace_path.glob("*.xlsx"))
        
        # 우선순위 파일 먼저 찾기
        for preferred in FilePaths.PREFERRED_EXCEL_FILES:
            preferred_path = workspace_path / preferred
            if preferred_path.exists():
                return preferred_path
        
        # 우선순위 파일이 없으면 첫 번째 xlsx 파일 사용
        if excel_files:
            return excel_files[0]
        
        return None
    
    @staticmethod
    def ensure_output_directory(output_dir: str) -> Path:
        """출력 디렉토리 생성 및 반환"""
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        return output_path
    
    @staticmethod
    def open_directory_in_explorer(directory_path: Path):
        """디렉토리를 탐색기에서 열기"""
        import subprocess
        import sys
        
        if sys.platform == "win32":
            subprocess.run(["explorer", str(directory_path)])
        elif sys.platform == "darwin":
            subprocess.run(["open", str(directory_path)])
        else:
            subprocess.run(["xdg-open", str(directory_path)])