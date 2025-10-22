"""
리팩토링된 메인 GUI 윈도우
"""

import tkinter as tk
from tkinter import ttk, messagebox
import threading
from pathlib import Path
from typing import Optional, List
from datetime import datetime

from ..core.excel_processor import ExcelProcessor
from ..core.metadata_generator import MetadataGenerator
from ..core.facility_metadata_generator import FacilityMetadataGenerator
from ..core.ventilation_exporter import VentilationStructureExporter
from ..utils.logger import setup_logger
from ..utils.file_handler import FileHandler
from ..config.config_manager import ConfigManager
from ..config.constants import UIConstants, LogMessages, FilePaths
from .facility_config_dialog import FacilityConfigDialog
from .ui_builder import UIBuilder


class MainApplication:
    """리팩토링된 메인 애플리케이션 GUI"""
    
    def __init__(self):
        self.logger = setup_logger()
        self.root = tk.Tk()
        
        # 핵심 컴포넌트 초기화
        self.excel_processor: Optional[ExcelProcessor] = None
        self.metadata_generator = MetadataGenerator()
        self.facility_generator = FacilityMetadataGenerator()
        self.ventilation_exporter = VentilationStructureExporter()
        self.config_manager = ConfigManager()
        self.ui_builder = UIBuilder(self.root)
        
        # 상태 관리
        self.last_generated_metadata: List = []
        self.facility_config = None
        self.selected_stations = set()
        self.selected_facilities = set()
        
        # UI 구성 및 초기화
        self._setup_ui()
        self._initialize_application()
        
    def _setup_ui(self):
        """UI 구성"""
        # 메인 프레임 설정
        main_frame = self.ui_builder.setup_window()
        
        # 각 섹션 생성
        row = 0
        
        # 제목
        self.ui_builder.create_title_section(main_frame, row)
        row += 1
        
        # 파일 선택 섹션
        self.excel_file_path = tk.StringVar()
        self.output_directory = tk.StringVar(value=str(Path.cwd() / FilePaths.DEFAULT_OUTPUT_DIR))
        
        self.ui_builder.create_file_section(
            main_frame, row, self.excel_file_path, self.output_directory,
            self._browse_excel_file, self._browse_output_dir
        )
        row += 1
        
        # 선택 섹션
        self._create_selection_section(main_frame, row)
        row += 1
        
        # 버튼 섹션
        button_callbacks = {
            'analyze': self._analyze_excel,
            'config': self._open_facility_config,
            'generate': self._generate_metadata,
            'export': self._export_results,
            'ventilation_export': self._export_ventilation_structures,
            'reset': self._reset_ui
        }
        self.buttons = self.ui_builder.create_button_section(main_frame, row, button_callbacks)
        row += 1
        
        # 로그 섹션
        log_row = row
        self.log_text = self.ui_builder.create_log_section(main_frame, row)
        row += 1
        
        # 상태바
        self.status_var, self.status_label = self.ui_builder.create_status_section(main_frame, row)
        
        # 로그 섹션이 확장 가능하도록 가중치 설정
        main_frame.rowconfigure(log_row, weight=1)
    
    def _create_selection_section(self, parent, row: int):
        """역사 및 시설물 선택 섹션 생성"""
        selection_frame = ttk.LabelFrame(parent, text="🎯 생성 대상 선택", padding="10")
        selection_frame.grid(row=row, column=0, columnspan=3, sticky=(tk.W, tk.E, tk.N, tk.S), pady=(0, 10))
        selection_frame.columnconfigure(0, weight=1)
        selection_frame.columnconfigure(1, weight=1)
        selection_frame.rowconfigure(1, weight=1)
        
        # 역사 선택
        self.station_header, self.stations_listbox, self.station_scrollbar, self.station_count_label = \
            self.ui_builder.create_listbox_with_controls(
                selection_frame, "대상 역사:",
                self._select_all_stations, self._deselect_all_stations, self._on_station_select
            )
        
        self.station_header.grid(row=0, column=0, sticky=(tk.W, tk.E), pady=(0, 5))
        self.stations_listbox.grid(row=1, column=0, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(0, 5))
        self.station_scrollbar.grid(row=1, column=0, sticky=(tk.E, tk.N, tk.S))
        
        # 시설물 선택
        self.facility_header, self.facilities_listbox, self.facility_scrollbar, self.facility_count_label = \
            self.ui_builder.create_listbox_with_controls(
                selection_frame, "대상 시설물 유형:",
                self._select_all_facilities, self._deselect_all_facilities, self._on_facility_select
            )
        
        self.facility_header.grid(row=0, column=1, sticky=(tk.W, tk.E), pady=(0, 5))
        self.facilities_listbox.grid(row=1, column=1, sticky=(tk.W, tk.E, tk.N, tk.S), padx=(5, 0))
        self.facility_scrollbar.grid(row=1, column=1, sticky=(tk.E, tk.N, tk.S))
    
    def _initialize_application(self):
        """애플리케이션 초기화"""
        self._auto_load_excel()
        self._auto_load_facility_config()
    
    def _auto_load_excel(self):
        """프로그램 시작 시 자동으로 Excel 파일 로드"""
        try:
            target_file = FileHandler.find_excel_file_in_workspace()
            
            if target_file:
                self._log_message(f"🔍 자동 Excel 파일 발견: {target_file.name}")
                self.excel_file_path.set(str(target_file))
                
                # 파일 분석 실행 (비동기)
                self.root.after(100, self._analyze_excel)
            else:
                self._log_message("📋 Excel 파일을 찾을 수 없습니다. 수동으로 로드해주세요.")
                
        except Exception as e:
            self._log_message(f"⚠️ 자동 로드 중 오류: {e}")
    
    def _auto_load_facility_config(self):
        """저장된 시설물 설정 자동 로드"""
        self.facility_config = self.config_manager.load_facility_config()
        
        if self.facility_config:
            # 시설물 생성기에 약칭 설정 적용
            if 'abbreviations' in self.facility_config:
                self.facility_generator.facility_abbreviations.update(self.facility_config['abbreviations'])
                self._log_message(f"📝 시설물 약칭 {len(self.facility_config['abbreviations'])}개 로드 완료")
            
            # 역사 목록 새로고침 (설정 상태 업데이트)
            if hasattr(self, 'stations_listbox') and self.metadata_generator.stations:
                self._update_stations_listbox()
    
    # 이벤트 핸들러들
    def _browse_excel_file(self):
        """Excel 파일 선택"""
        filename = FileHandler.browse_excel_file()
        if filename:
            self.excel_file_path.set(filename)
            
    def _browse_output_dir(self):
        """출력 디렉토리 선택"""
        dirname = FileHandler.browse_output_directory()
        if dirname:
            self.output_directory.set(dirname)
    
    def _on_station_select(self, event):
        """역사 선택 이벤트 핸들러"""
        try:
            selected_indices = self.stations_listbox.curselection()
            self.selected_stations.clear()
            
            for i in selected_indices:
                station_text = self.stations_listbox.get(i)
                station_code = station_text.split("[")[1].split("]")[0]
                self.selected_stations.add(station_code)
            
            count = len(self.selected_stations)
            self.station_count_label.config(text=f"({count}개 선택)")
            self._update_status_bar()
                
        except Exception:
            pass
    
    def _on_facility_select(self, event):
        """시설물 유형 선택 이벤트 핸들러"""
        try:
            selected_indices = self.facilities_listbox.curselection()
            self.selected_facilities.clear()
            
            for i in selected_indices:
                if hasattr(self, 'facility_index_to_code') and i in self.facility_index_to_code:
                    facility_code = self.facility_index_to_code[i]
                    self.selected_facilities.add(facility_code)
                else:
                    facility_text = self.facilities_listbox.get(i)
                    import re
                    match = re.search(r'\\((\\d+)\\)$', facility_text)
                    if match:
                        facility_code = match.group(1)
                        self.selected_facilities.add(facility_code)
            
            count = len(self.selected_facilities)
            self.facility_count_label.config(text=f"({count}개 선택)")
            self._update_status_bar()
                
        except Exception:
            pass
    
    def _select_all_stations(self):
        """모든 역사 선택"""
        self._select_all_items(self.stations_listbox, self.selected_stations, 
                             self.station_count_label, self._extract_station_code)
    
    def _deselect_all_stations(self):
        """모든 역사 선택 해제"""
        self._deselect_all_items(self.stations_listbox, self.selected_stations, self.station_count_label)
    
    def _select_all_facilities(self):
        """모든 시설물 유형 선택"""
        self._select_all_items(self.facilities_listbox, self.selected_facilities, 
                             self.facility_count_label, self._extract_facility_code)
    
    def _deselect_all_facilities(self):
        """모든 시설물 유형 선택 해제"""
        self._deselect_all_items(self.facilities_listbox, self.selected_facilities, self.facility_count_label)
    
    def _select_all_items(self, listbox, selected_set, count_label, extract_func):
        """리스트박스 전체 선택 공통 로직"""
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
            self._update_status_bar()
            
        except Exception as e:
            self.logger.error(f"전체 선택 중 오류: {e}")
    
    def _deselect_all_items(self, listbox, selected_set, count_label):
        """리스트박스 전체 해제 공통 로직"""
        try:
            listbox.select_clear(0, tk.END)
            selected_set.clear()
            count_label.config(text="(0개 선택)")
            self._update_status_bar()
            
        except Exception as e:
            self.logger.error(f"전체 해제 중 오류: {e}")
    
    def _extract_station_code(self, index: int, text: str) -> Optional[str]:
        """역사 텍스트에서 코드 추출"""
        try:
            return text.split("[")[1].split("]")[0]
        except:
            return None
    
    def _extract_facility_code(self, index: int, text: str) -> Optional[str]:
        """시설물 텍스트에서 코드 추출"""
        if hasattr(self, 'facility_index_to_code') and index in self.facility_index_to_code:
            return self.facility_index_to_code[index]
        
        try:
            import re
            match = re.search(r'\\((\\d+)\\)$', text)
            return match.group(1) if match else None
        except:
            return None
    
    def _update_status_bar(self):
        """상태바 업데이트"""
        status_parts = []
        if self.selected_stations:
            status_parts.append(f"역사: {len(self.selected_stations)}개")
        if self.selected_facilities:
            status_parts.append(f"시설물: {len(self.selected_facilities)}개")
        
        if status_parts:
            self._set_status("선택됨 - " + ", ".join(status_parts))
        else:
            self._set_status(UIConstants.STATUS_READY)
    
    # 유틸리티 메서드들
    def _log_message(self, message: str):
        """로그 메시지 출력"""
        # 기존 \n 문자열을 실제 줄바꿈으로 변환
        formatted_message = message.replace('\\n', '\n')
        self.log_text.insert(tk.END, f"{formatted_message}\n")
        self.log_text.see(tk.END)
        self.root.update_idletasks()
        
    def _set_status(self, status: str):
        """상태바 업데이트"""
        self.status_var.set(status)
        self.root.update_idletasks()
    
    def run(self):
        """애플리케이션 실행"""
        self.root.mainloop()
    
    # 비즈니스 로직 메서드들
    def _analyze_excel(self):
        """Excel 파일 분석"""
        if not self.excel_file_path.get():
            messagebox.showerror("오류", LogMessages.ERROR_NO_EXCEL)
            return
            
        def analyze():
            try:
                self._set_status(UIConstants.STATUS_ANALYZING)
                self._log_message(LogMessages.EXCEL_ANALYSIS_START)
                
                # Excel 파일 로드 (필요한 시트만)
                self.excel_processor = ExcelProcessor(self.excel_file_path.get())
                required_sheets = ['시설물유형', '역사정보']
                if not self.excel_processor.load_excel(required_sheets):
                    raise Exception("Excel 파일 로드 실패")
                
                # 시설물 유형 로드
                facility_df = self.excel_processor.get_facility_types_sheet()
                if facility_df is not None:
                    self.metadata_generator.load_facility_types(facility_df)
                    self._update_facilities_listbox()
                    
                # 역사 정보 로드
                station_df = self.excel_processor.get_station_metadata_sheet()
                if station_df is not None:
                    self.metadata_generator.load_stations(station_df)
                    self._update_stations_listbox()
                
                self._log_message(LogMessages.EXCEL_ANALYSIS_COMPLETE.format(
                    len(self.metadata_generator.facility_types),
                    len(self.metadata_generator.stations)
                ))
                self._set_status("분석 완료")
                
                # 시설물 설정 버튼 활성화
                self.buttons['config'].config(state='normal')
                # 환기시설 구조 내보내기 버튼 활성화
                self.buttons['ventilation_export'].config(state='normal')
                
            except Exception as e:
                self._log_message(f"❌ 분석 실패: {e}")
                self._set_status("분석 실패")
                messagebox.showerror("오류", f"Excel 파일 분석 중 오류가 발생했습니다:\n{e}")
        
        threading.Thread(target=analyze, daemon=True).start()
    
    def _generate_metadata(self):
        """메타데이터 생성"""
        if not self.excel_processor:
            messagebox.showerror("오류", LogMessages.ERROR_NO_EXCEL)
            return
        
        # 선택 검증
        if not self._validate_selections():
            return
            
        def generate():
            try:
                self._set_status(UIConstants.STATUS_GENERATING)
                self._log_message(LogMessages.METADATA_GENERATION_START.format(
                    len(self.selected_stations), len(self.selected_facilities)
                ))
                
                if not self.facility_config:
                    self._auto_load_facility_config()
                    if not self.facility_config:
                        messagebox.showerror("오류", LogMessages.ERROR_NO_CONFIG)
                        return
                
                # 시설물 인스턴스 생성
                all_facility_instances = self._generate_facility_instances()
                
                # 생성된 데이터 저장
                self.last_generated_metadata = all_facility_instances
                
                # 내보내기 버튼 활성화
                self.buttons['export'].config(state='normal')
                
                self._log_message(f"✅ 시설물 데이터 준비 완료: {len(all_facility_instances)}개 인스턴스")
                self._set_status(f"준비 완료: {len(all_facility_instances)}개")
                messagebox.showinfo("완료", f"시설물 {len(all_facility_instances)}개가 준비되었습니다.\n'📤 내보내기' 버튼을 클릭하여 Excel 파일로 저장하세요.")
                    
            except Exception as e:
                self._log_message(f"❌ 생성 실패: {e}")
                self._set_status("생성 실패")
                messagebox.showerror("오류", f"메타데이터 생성 중 오류가 발생했습니다:\n{e}")
        
        threading.Thread(target=generate, daemon=True).start()
    
    def _export_results(self):
        """결과 내보내기"""
        if not hasattr(self, 'last_generated_metadata') or not self.last_generated_metadata:
            messagebox.showerror("오류", "내보낼 메타데이터가 없습니다. 먼저 메타데이터를 생성해주세요.")
            return
        
        def export():
            try:
                self._set_status(UIConstants.STATUS_EXPORTING)
                self._log_message(LogMessages.EXPORT_START)
                
                # 시설물 일괄등록 Excel 파일 생성
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                output_dir = FileHandler.ensure_output_directory(self.output_directory.get())
                batch_facility_file = output_dir / f"시설물_일괄등록_{timestamp}.xlsx"
                
                if self.facility_generator.export_to_excel(self.last_generated_metadata, str(batch_facility_file)):
                    self._log_message(f"✅ 시설물 일괄등록 파일 생성: {batch_facility_file.name}")
                    self._log_message(f"  - 총 {len(self.last_generated_metadata)}개 시설물 인스턴스 포함")
                else:
                    self._log_message("⚠️ 시설물 일괄등록 파일 생성 실패")
                
                self._set_status("내보내기 완료")
                
                # 완료 메시지와 파일 열기 옵션
                result_msg = f"""시설물 일괄등록 파일 생성이 완료되었습니다!

생성된 파일:
• 시설물 일괄등록: {batch_facility_file.name}

출력 폴더를 여시겠습니까?"""
                
                if messagebox.askyesno("완료", result_msg):
                    FileHandler.open_directory_in_explorer(batch_facility_file.parent)
                
            except Exception as e:
                self._log_message(f"❌ 내보내기 실패: {e}")
                self._set_status("내보내기 실패")
                messagebox.showerror("오류", f"결과 내보내기 중 오류가 발생했습니다:\n{e}")
        
        threading.Thread(target=export, daemon=True).start()
    
    def _open_facility_config(self):
        """시설물 설정 대화상자 열기"""
        if not self.metadata_generator.facility_types:
            messagebox.showerror("오류", "먼저 Excel 파일을 분석해주세요.")
            return
        
        # 대상 역사 결정
        target_station_codes = list(self.selected_stations)
        if not target_station_codes:
            messagebox.showerror("오류", "역사를 선택해주세요.")
            return
        
        # 선택된 역사의 정보 수집
        target_stations = {}
        for station_code in target_station_codes:
            if station_code in self.metadata_generator.stations:
                station_info = self.metadata_generator.stations[station_code]
                target_stations[station_code] = station_info
        
        # 시설물 설정 대화상자 열기
        facility_dict = {code: fac.name for code, fac in self.metadata_generator.facility_types.items()}
        
        dialog = FacilityConfigDialog(
            self.root,
            facility_dict,
            target_stations,
            self.facility_config
        )
        
        result = dialog.show()
        
        if result:
            self.facility_config = result
            self._log_message("✅ 시설물 설정이 완료되었습니다.")
            self._log_message(f"  - 약칭 설정: {len(result['abbreviations'])}개")
            self._log_message(f"  - 개수 설정: {len(result['counts'])}개 시설물")
            
            # 역사 목록 새로고침
            self._update_stations_listbox()
            
            # 시설물 생성기에 설정 적용
            self.facility_generator.facility_abbreviations.update(result['abbreviations'])
        else:
            self._log_message("시설물 설정이 취소되었습니다.")
    
    def _reset_ui(self):
        """UI 초기화"""
        self.excel_file_path.set("")
        self.stations_listbox.delete(0, tk.END)
        self.facilities_listbox.delete(0, tk.END)
        self.log_text.delete(1.0, tk.END)
        self._set_status(UIConstants.STATUS_READY)
        
        # 상태 초기화
        self.excel_processor = None
        self.metadata_generator = MetadataGenerator()
        self.last_generated_metadata = []
        self.selected_stations.clear()
        self.selected_facilities.clear()
        self.facility_config = None
        
        # UI 상태 초기화
        self.station_count_label.config(text="(0개 선택)")
        self.facility_count_label.config(text="(0개 선택)")
        self.buttons['export'].config(state='disabled')
        self.buttons['config'].config(state='disabled')
        
        self._log_message("🔄 인터페이스가 초기화되었습니다.")
    
    # 헬퍼 메서드들
    def _validate_selections(self) -> bool:
        """선택 항목 검증"""
        if not self.selected_stations:
            messagebox.showerror("오류", LogMessages.ERROR_NO_STATIONS)
            return False
        
        if not self.selected_facilities:
            messagebox.showerror("오류", LogMessages.ERROR_NO_FACILITIES)
            return False
        
        return True
    
    def _generate_facility_instances(self) -> List:
        """시설물 인스턴스 생성"""
        all_facility_instances = []
        
        for station_code in self.selected_stations:
            if station_code in self.metadata_generator.stations:
                station = self.metadata_generator.stations[station_code]
                
                # 해당 역사에서 생성할 시설물 유형들과 개수 정보 수집
                station_facility_counts = {}
                for fac_type in self.selected_facilities:
                    # 고정수량 시설물, 환기시설, 50번 모뎀은 선택되면 무조건 포함 (카운트 무관)
                    if (fac_type in self.facility_generator.fixed_quantity_facilities or 
                        fac_type in ["38", "39", "40"] or 
                        fac_type == "50"):
                        station_facility_counts[fac_type] = 1  # 더미 값 (실제로는 고정 개수로 생성됨)
                    else:
                        # 일반 시설물은 설정된 개수가 있을 때만 포함
                        count = self.facility_config['counts'].get(fac_type, {}).get(station_code, 0)
                        if count > 0:
                            station_facility_counts[fac_type] = count
                
                if station_facility_counts:
                    # 시설물 유형 정보를 FacilityMetadataGenerator에 전달
                    self.facility_generator.facility_types = self.metadata_generator.facility_types
                    
                    # 각종 설정 정보 수집
                    air_cleaner_counts = self._get_air_cleaner_counts(station_code)
                    individual_sub_counts = self._get_individual_sub_counts(station_code)
                    ventilation_structures = self.facility_config.get('ventilation_structures', {})
                    
                    # 시설물 인스턴스 생성
                    instances = self.facility_generator.generate_facility_instances(
                        station,
                        list(station_facility_counts.keys()),
                        {},  # facility_data 빈 딕셔너리
                        self.facility_config['sub_counts'],
                        station_facility_counts,
                        air_cleaner_counts,
                        individual_sub_counts,
                        ventilation_structures
                    )
                    all_facility_instances.extend(instances)
                    self._log_message(f"  ✅ {station.station_name}: {len(instances)}개 시설물 인스턴스 생성")
        
        return all_facility_instances
    
    def _get_air_cleaner_counts(self, station_code: str) -> dict:
        """24번 시설물 상선/하선 정보 가져오기"""
        air_cleaner_counts = {}
        if 'air_cleaner_counts' in self.facility_config and '24' in self.facility_config['air_cleaner_counts']:
            if station_code in self.facility_config['air_cleaner_counts']['24']:
                air_cleaner_counts = {'24': self.facility_config['air_cleaner_counts']['24'][station_code]}
        return air_cleaner_counts
    
    def _get_individual_sub_counts(self, station_code: str) -> dict:
        """개별 부속시설물 정보 가져오기"""
        individual_sub_counts = {}
        if 'individual_sub_counts' in self.facility_config:
            for facility_code, station_data in self.facility_config['individual_sub_counts'].items():
                if station_code in station_data:
                    individual_sub_counts[facility_code] = station_data[station_code]
        return individual_sub_counts
    
    def _check_ventilation_config(self, station_code: str) -> bool:
        """특정 역사의 환기시설 설정 여부 확인"""
        if not self.facility_config or 'ventilation_structures' not in self.facility_config:
            return False
        
        ventilation_structures = self.facility_config['ventilation_structures']
        station_code_str = str(station_code)
        
        if station_code_str not in ventilation_structures:
            return False
        
        # 환기시설 설정이 비어있지 않은지 확인
        station_ventilation = ventilation_structures[station_code_str]
        return bool(station_ventilation and any(station_ventilation.values()))
    
    def _update_stations_listbox(self):
        """역사 목록 업데이트 (시설물 설정 + 환기시설 설정 상태 포함)"""
        self.stations_listbox.delete(0, tk.END)
        
        for station_code, station in self.metadata_generator.stations.items():
            base_text = f"{station.station_name}({station.line_number}호선) [{station_code}]"
            
            # 시설물 설정 상태 확인 (개수 + 환기시설 설정 포함)
            has_config, facility_count = self.config_manager.get_station_facility_config_status(station_code)
            
            # 환기시설 설정 별도 확인
            has_ventilation = self._check_ventilation_config(station_code)
            
            if has_config:
                status_parts = []
                if facility_count > 0:
                    status_parts.append(f"{facility_count}개 시설물")
                if has_ventilation:
                    status_parts.append("환기시설")
                
                status_text = f" ✅ ({', '.join(status_parts)})"
            else:
                status_text = f" ❌ (설정 필요)"
                
            display_text = base_text + status_text
            self.stations_listbox.insert(tk.END, display_text)
    
    def _update_facilities_listbox(self):
        """시설물 유형 목록 업데이트"""
        self.facilities_listbox.delete(0, tk.END)
        self.facility_index_to_code = {}
        
        index = 0
        for code, facility_type in self.metadata_generator.facility_types.items():
            display_text = f"{facility_type.name} ({code})"
            self.facilities_listbox.insert(tk.END, display_text)
            self.facility_index_to_code[index] = code
            index += 1
        
        self._log_message(f"🔍 시설물 매핑 완료: {len(self.facility_index_to_code)}개")
    
    def _export_ventilation_structures(self):
        """환기시설 구조 데이터 내보내기"""
        try:
            # 선택된 역사 확인
            selected_stations = self.stations_listbox.curselection()
            if not selected_stations:
                messagebox.showwarning("경고", "환기시설 구조를 내보낼 역사를 선택해주세요.")
                return
            
            # 선택된 역사 코드 추출
            selected_station_codes = []
            for index in selected_stations:
                station_text = self.stations_listbox.get(index)
                # 텍스트에서 역사코드 파싱: "역사명(호선) [코드]" 형식에서 [코드] 추출
                station_code = station_text.split("[")[1].split("]")[0]
                selected_station_codes.append(station_code)
            
            # 환기시설 설정 확인
            ventilation_structures = self.facility_config.get('ventilation_structures', {})
            if not ventilation_structures:
                messagebox.showwarning("경고", "환기시설 설정 정보가 없습니다.")
                return
            
            # 환기시설 설정이 있는 역사 확인
            valid_stations = []
            for station_code in selected_station_codes:
                if str(station_code) in ventilation_structures:
                    valid_stations.append(station_code)
            
            if not valid_stations:
                messagebox.showwarning("경고", "선택된 역사 중 환기시설 설정이 있는 역사를 찾을 수 없습니다.")
                return
            
            # 출력 파일 경로 생성
            output_dir = FileHandler.ensure_output_directory(self.output_directory.get())
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_filename = f"환기시설_구조_{timestamp}.csv"
            output_path = output_dir / output_filename
            
            self._log_message("🏗️ 환기시설 구조 데이터 생성 중...")
            
            # 환기시설 구조 내보내기
            success = self.ventilation_exporter.export_ventilation_structures(
                self.metadata_generator.stations,
                valid_stations,
                ventilation_structures,
                str(output_path)
            )
            
            if success:
                self._log_message(f"✅ 환기시설 구조 파일 생성: {output_filename}")
                self._log_message(f"  - 대상 역사: {len(valid_stations)}곳")
                
                # 파일 탐색기에서 열기 제안
                result = messagebox.askyesno(
                    "완료", 
                    f"환기시설 구조 데이터가 생성되었습니다.\n\n"
                    f"파일: {output_filename}\n"
                    f"대상: {len(valid_stations)}개 역사\n\n"
                    f"파일 위치를 열어보시겠습니까?"
                )
                
                if result:
                    FileHandler.open_directory_in_explorer(output_path.parent)
            else:
                self._log_message("❌ 환기시설 구조 데이터 생성 실패")
                
        except Exception as e:
            self._log_message(f"❌ 환기시설 구조 내보내기 실패: {e}")
            messagebox.showerror("오류", f"환기시설 구조 내보내기 중 오류가 발생했습니다:\n{e}")