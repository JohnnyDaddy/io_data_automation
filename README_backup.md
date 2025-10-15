# 지하철 역사 종합제어반 PLC IO 메타데이터 자동화 프로젝트

## 프로젝트 개요
지하철 역사 종합제어반 PLC의 개별 어드레스와 연결된 수천 개의 IO 메타데이터를 자동으로 생성하여 개발자들의 업무 부담을 줄이는 것을 목적으로 합니다.

## 주요 기능
- Excel 파일 기반 메타데이터 관리
- 시설물 유형별 IO 자동 생성
- 역사별 메타데이터 관리
- PLC 어드레스 매핑 자동화

## 프로젝트 구조
```
io-data-automation/
├── src/                    # 소스 코드
│   ├── excel_processor.py  # Excel 파일 처리 모듈
│   ├── metadata_generator.py # 메타데이터 생성 모듈
│   ├── facility_manager.py # 시설물 관리 모듈
│   └── io_generator.py     # IO 생성 로직
├── data/                   # 데이터 파일
├── output/                 # 생성된 파일 출력
├── templates/              # 템플릿 파일
├── requirements.txt        # Python 패키지 의존성
└── main.py                # 메인 실행 파일
```

## 설치 및 실행
```bash
pip install -r requirements.txt
python main.py
```

## 데이터 구조
현재 Excel 파일 구성:
1. 첫 번째 시트: 작업자 유의사항
2. 두 번째 시트: 시설물 유형 정리
3. 세 번째 시트: 역사별 메타데이터
4. 이후 시트들: 시설물 유형별 IO 내용