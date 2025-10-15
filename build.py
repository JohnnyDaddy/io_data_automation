"""
빌드 스크립트 - PyInstaller로 실행파일 생성
"""

import subprocess
import sys
from pathlib import Path
import shutil

def build_executable():
    """PyInstaller로 실행파일 빌드"""
    
    print("🔨 실행파일 빌드 시작...")
    
    # 빌드 명령어 구성
    cmd = [
        "pyinstaller",
        "--onefile",                    # 단일 실행파일로 패키징
        "--windowed",                   # 콘솔창 숨김 (GUI 앱용)
        "--name=io-automation",         # 실행파일 이름
        "--icon=icon.ico",             # 아이콘 파일 (있다면)
        "--add-data=templates;templates",  # 템플릿 파일들 포함
        "--hidden-import=pandas",       # 숨겨진 import 명시
        "--hidden-import=openpyxl",
        "--hidden-import=loguru",
        "--hidden-import=ttkbootstrap",
        "main.py"                       # 메인 스크립트
    ]
    
    # Windows의 경우 --add-data 구분자를 ;로 변경
    if sys.platform == "win32":
        print("🪟 Windows 빌드 설정 적용")
    elif sys.platform == "darwin":
        print("🍎 macOS 빌드 설정 적용")
        # macOS의 경우 --add-data 구분자를 :로 변경
        cmd[cmd.index("--add-data=templates;templates")] = "--add-data=templates:templates"
    
    try:
        # PyInstaller 실행
        result = subprocess.run(cmd, check=True, capture_output=True, text=True)
        print("✅ 빌드 성공!")
        print("📁 실행파일 위치: dist/io-automation.exe" if sys.platform == "win32" else "dist/io-automation")
        
        # 빌드 정리
        cleanup_build()
        
        return True
        
    except subprocess.CalledProcessError as e:
        print(f"❌ 빌드 실패: {e}")
        print(f"오류 출력: {e.stderr}")
        return False
    except FileNotFoundError:
        print("❌ PyInstaller가 설치되지 않았습니다.")
        print("다음 명령어로 설치해주세요: pip install pyinstaller")
        return False

def cleanup_build():
    """빌드 후 정리 작업"""
    print("🧹 빌드 파일 정리 중...")
    
    # build 디렉토리 제거
    build_dir = Path("build")
    if build_dir.exists():
        shutil.rmtree(build_dir)
        print("  - build 디렉토리 제거")
    
    # .spec 파일 제거
    spec_file = Path("io-automation.spec")
    if spec_file.exists():
        spec_file.unlink()
        print("  - .spec 파일 제거")

def create_release_package():
    """배포용 패키지 생성"""
    print("📦 배포 패키지 생성 중...")
    
    dist_dir = Path("dist")
    if not dist_dir.exists():
        print("❌ dist 디렉토리를 찾을 수 없습니다. 먼저 빌드를 실행해주세요.")
        return False
    
    # 배포 디렉토리 생성
    release_dir = Path("release")
    release_dir.mkdir(exist_ok=True)
    
    # 플랫폼별 패키지명 설정
    if sys.platform == "win32":
        package_name = "io-automation-windows"
        exe_name = "io-automation.exe"
    elif sys.platform == "darwin":
        package_name = "io-automation-macos"
        exe_name = "io-automation"
    else:
        package_name = "io-automation-linux"
        exe_name = "io-automation"
    
    package_dir = release_dir / package_name
    package_dir.mkdir(exist_ok=True)
    
    # 실행파일 복사
    exe_src = dist_dir / exe_name
    exe_dst = package_dir / exe_name
    
    if exe_src.exists():
        shutil.copy2(exe_src, exe_dst)
        print(f"  - 실행파일 복사: {exe_name}")
    else:
        print(f"❌ 실행파일을 찾을 수 없습니다: {exe_src}")
        return False
    
    # README 파일 복사
    readme_src = Path("README.md")
    if readme_src.exists():
        shutil.copy2(readme_src, package_dir / "README.md")
        print("  - README.md 복사")
    
    # 사용 설명서 생성
    create_user_manual(package_dir)
    
    print(f"✅ 배포 패키지 생성 완료: {package_dir}")
    return True

def create_user_manual(package_dir: Path):
    """사용 설명서 생성"""
    manual_content = """# 지하철 PLC IO 메타데이터 자동화 도구 사용법

## 시작하기

1. **프로그램 실행**
   - Windows: `io-automation.exe` 더블클릭
   - macOS: 터미널에서 `./io-automation` 실행

2. **Excel 파일 준비**
   - 기존 메타데이터가 포함된 Excel 파일 준비
   - 파일 구조: 참고, 시설물유형, 역사정보, [시설물별 시트들]

## 사용 단계

### 1단계: Excel 파일 분석
1. "📁 Excel 파일 선택" 섹션에서 파일 선택
2. "📊 Excel 분석" 버튼 클릭
3. 역사 목록과 시설물 유형 목록 확인

### 2단계: 생성 설정
1. PLC 주소 범위 설정 (기본: 6000-7000)
2. 생성 옵션 설정:
   - 주소 자동 증가: PLC 주소 자동 할당
   - 제어용 IO 포함: 제어 명령용 IO도 생성

### 3단계: 대상 선택
1. 왼쪽 목록에서 대상 역사 선택 (Ctrl+클릭으로 다중 선택)
2. 오른쪽 목록에서 대상 시설물 유형 선택

### 4단계: 메타데이터 생성
1. "🔄 메타데이터 생성" 버튼 클릭
2. 진행 상황을 로그에서 확인
3. 완료되면 "📤 내보내기"로 결과 저장

## 문제 해결

- **파일을 열 수 없음**: Excel 파일이 다른 프로그램에서 열려있지 않은지 확인
- **생성 실패**: 로그 메시지를 확인하여 오류 원인 파악
- **주소 중복**: PLC 주소 범위를 조정하여 재생성

## 지원

문제가 발생하면 로그 내용을 개발팀에 전달해주세요.
"""
    
    manual_file = package_dir / "사용설명서.md"
    manual_file.write_text(manual_content, encoding="utf-8")
    print("  - 사용설명서.md 생성")

def main():
    """메인 함수"""
    print("🚀 지하철 PLC IO 자동화 도구 빌드 스크립트")
    print("=" * 50)
    
    # 빌드 실행
    if build_executable():
        # 배포 패키지 생성
        create_release_package()
        print("\n🎉 빌드 및 패키징이 완료되었습니다!")
        print("📁 release/ 디렉토리에서 배포 파일을 확인하세요.")
    else:
        print("\n❌ 빌드에 실패했습니다.")

if __name__ == "__main__":
    main()