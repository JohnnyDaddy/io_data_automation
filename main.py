"""
지하철 역사 종합제어반 PLC IO 메타데이터 자동화 프로그램
메인 실행 파일 (리팩토링 버전)
"""

import sys
import os
from pathlib import Path

# 프로젝트 루트를 Python path에 추가
project_root = Path(__file__).parent
sys.path.insert(0, str(project_root))

from src.gui.main_window import MainApplication
from src.utils.logger import setup_logger

def main():
    """메인 함수"""
    # 로거 설정
    logger = setup_logger()
    logger.info("PLC IO 메타데이터 자동화 프로그램 시작")
    
    try:
        # GUI 애플리케이션 실행
        app = MainApplication()
        app.run()
        
    except Exception as e:
        logger.error(f"프로그램 실행 중 오류 발생: {e}")
        print(f"오류가 발생했습니다: {e}")
        input("아무 키나 누르면 종료됩니다...")
    
    finally:
        logger.info("프로그램 종료")

if __name__ == "__main__":
    main()