"""
최소한의 테스트 버전
"""
import tkinter as tk
from tkinter import ttk

def quick_test():
    """빠른 테스트"""
    print("GUI 테스트 시작...")
    
    root = tk.Tk()
    root.title("빠른 테스트")
    root.geometry("300x200")
    
    # 간단한 위젯들
    ttk.Label(root, text="테스트 대화상자").pack(pady=20)
    
    # 탭 테스트
    notebook = ttk.Notebook(root)
    notebook.pack(fill=tk.BOTH, expand=True, padx=20, pady=20)
    
    # 탭 1
    frame1 = ttk.Frame(notebook)
    notebook.add(frame1, text="탭1")
    ttk.Label(frame1, text="첫 번째 탭").pack(pady=20)
    
    # 탭 2  
    frame2 = ttk.Frame(notebook)
    notebook.add(frame2, text="탭2")
    ttk.Label(frame2, text="두 번째 탭").pack(pady=20)
    
    # 버튼
    def close_app():
        print("테스트 완료!")
        root.destroy()
    
    ttk.Button(root, text="닫기", command=close_app).pack(pady=10)
    
    print("GUI 생성 완료 - 창이 나타납니다")
    root.mainloop()
    print("프로그램 종료")

if __name__ == "__main__":
    quick_test()