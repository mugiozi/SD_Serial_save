import os
import tkinter as tk
from tkinter import messagebox
from datetime import datetime
import serial
import time
import threading

# グローバル変数
SERIAL_PORT = 'COM8'
BAUD_RATE = 115200
SAVE_DIR = 'C:/'

# SDカード内ファイル一覧をESP32から取得
def get_sd_files():
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
        ser.write(b'LIST\n')
        time.sleep(1)
        lines = ser.readlines()
        ser.close()
        return [line.decode('utf-8').strip() for line in lines if line.decode('utf-8').strip().upper().endswith('.CSV')]
    except Exception as e:
        messagebox.showerror("エラー", f"SDカード一覧の取得に失敗しました\n{e}")
        return []

# ファイルをESP32からPCにコピー
def receive_file(file_name, save_path):
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
        ser.write(f'READ {file_name}\n'.encode())
        with open(os.path.join(save_path, file_name), 'w', encoding='utf-8') as f:
            while True:
                line = ser.readline()
                if line.strip() == b'EOF':
                    break
                f.write(line.decode('utf-8'))
        ser.write(f'DELETE {file_name}\n'.encode())
        ser.flush()
        time.sleep(0.2)
        ser.close()
    except Exception as e:
        messagebox.showerror("エラー", f"{file_name} の取得に失敗\n{e}")

# すべて保存のロジック
def save_all_files():
    disable_main()
    files = get_sd_files()
    if not files:
        messagebox.showinfo("情報", "ファイルは存在しません。")
        enable_main()
        return
    folder_name = datetime.now().strftime('%Y%m%d%H%M%S') + '抜き取りデータ'
    save_path = os.path.join(SAVE_DIR, folder_name)
    os.makedirs(save_path, exist_ok=True)
    for file in files:
        receive_file(file, save_path)
    messagebox.showinfo("完了", f"Cドライブ直下に保存しました")
    enable_main()

# すべて削除のロジック
def delete_all_files():
    files = get_sd_files()
    if not files:
        messagebox.showinfo("情報", "ファイルは存在しません。")
        return
    if not messagebox.askyesno("確認", "本当にすべて削除しますか？"):
        return
    try:
        ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
        ser.write(b'DELETEALL\n')
        ser.flush()
        time.sleep(0.5)
        ser.close()
        messagebox.showinfo("完了", "SDカード内のデータをすべて削除しました")
    except Exception as e:
        messagebox.showerror("エラー", f"SDカード内削除失敗\n{e}")

# メイン画面の制御
def disable_main():
    for btn in [btn_save_all, btn_select, btn_delete_all]:
        btn.config(state=tk.DISABLED)
    root.protocol("WM_DELETE_WINDOW", lambda: None)

def enable_main():
    for btn in [btn_save_all, btn_select, btn_delete_all]:
        btn.config(state=tk.NORMAL)
    root.protocol("WM_DELETE_WINDOW", root.destroy)

# 選択画面のグローバル変数
selected_files = set()
current_page = 0
FILES_PER_PAGE = 10
file_checkbuttons = []
file_vars = []
select_window = None

def open_file_select():
    global select_window, current_page, selected_files
    files = get_sd_files()
    if not files:
        messagebox.showinfo("情報", "ファイルは存在しません。")
        return

    select_window = tk.Toplevel(root)
    select_window.title("ファイルを選択")
    select_window.geometry("500x400")
    select_window.protocol("WM_DELETE_WINDOW", select_window.destroy)

    frame_title = tk.Frame(select_window, bg='#A3C2F2', height=40)
    frame_title.pack(fill=tk.X)
    label_title = tk.Label(frame_title, text="ファイルを選択", bg='#A3C2F2', font=("Arial", 12))
    label_title.pack(side=tk.LEFT, padx=10)
    btn_close = tk.Button(frame_title, text="✖", bg='red', fg='white', command=select_window.destroy)
    btn_close.pack(side=tk.RIGHT, padx=5, pady=5)

    frame_files = tk.Frame(select_window)
    frame_files.pack(pady=10)

    def show_page(page):
        global file_checkbuttons, file_vars
        for widget in frame_files.winfo_children():
            widget.destroy()
        file_checkbuttons = []
        file_vars = []

        start = page * FILES_PER_PAGE
        end = start + FILES_PER_PAGE
        for i, file_name in enumerate(files[start:end]):
            var = tk.BooleanVar(value=file_name in selected_files)
            chk = tk.Checkbutton(frame_files, text=file_name, variable=var)
            file_vars.append(var)
            file_checkbuttons.append((chk, file_name))
            col = i // 5
            row = i % 5
            chk.grid(row=row, column=col, sticky='w', padx=30, pady=2)

    def save_selected_files():
        selected = [name for var, (_, name) in zip(file_vars, file_checkbuttons) if var.get()]
        if not selected:
            messagebox.showinfo("情報", "ファイルが選択されていません。")
            return
        folder_name = datetime.now().strftime('%Y%m%d%H%M%S') + '抜き取りデータ'
        save_path = os.path.join(SAVE_DIR, folder_name)
        os.makedirs(save_path, exist_ok=True)
        for name in selected:
            receive_file(name, save_path)
        messagebox.showinfo("完了", "Cドライブ直下に保存しました")
        select_window.destroy()

    def delete_selected_files():
        selected = [name for var, (_, name) in zip(file_vars, file_checkbuttons) if var.get()]
        if not selected:
            messagebox.showinfo("情報", "ファイルが選択されていません。")
            return
        if not messagebox.askyesno("確認", "選択したファイルを本当に削除しますか？"):
            return
        try:
            ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
            for name in selected:
                ser.write(f'DELETE {name}\n'.encode())
                ser.flush()
                time.sleep(0.2)
            ser.close()
            messagebox.showinfo("完了", "選択したファイルをすべて削除しました。")
            select_window.destroy()
        except Exception as e:
            messagebox.showerror("エラー", f"ファイル削除に失敗しました\n{e}")

    def prev_page():
        global current_page
        if current_page > 0:
            update_selected()
            current_page -= 1
            show_page(current_page)

    def next_page():
        global current_page
        if (current_page + 1) * FILES_PER_PAGE < len(files):
            update_selected()
            current_page += 1
            show_page(current_page)

    def update_selected():
        for var, (_, name) in zip(file_vars, file_checkbuttons):
            if var.get():
                selected_files.add(name)
            else:
                selected_files.discard(name)

    # 初期表示
    show_page(current_page)

    frame_nav = tk.Frame(select_window)
    frame_nav.pack(pady=10)
    tk.Button(frame_nav, text="< 前へ", command=prev_page).grid(row=0, column=0, padx=20)
    tk.Button(frame_nav, text="次へ >", command=next_page).grid(row=0, column=1, padx=20)

    frame_action = tk.Frame(select_window)
    frame_action.pack(pady=10)
    tk.Button(frame_action, text="戻る", width=10, command=select_window.destroy).grid(row=0, column=0, padx=10)
    tk.Button(frame_action, text="保存", width=10, command=save_selected_files).grid(row=0, column=1, padx=10)
    tk.Button(frame_action, text="削除", width=10, command=delete_selected_files).grid(row=0, column=2, padx=10)

# ----------------------------
# メイン画面
# ----------------------------
root = tk.Tk()
root.title("SDカード抜き取り")
root.geometry("400x300")

frame_title = tk.Frame(root, bg='#A3C2F2', height=40)
frame_title.pack(fill=tk.X)
label_title = tk.Label(frame_title, text="メニュー", bg='#A3C2F2', font=("Arial", 12))
label_title.pack(side=tk.LEFT, padx=10)
btn_close = tk.Button(frame_title, text="✖", bg='red', fg='white', command=root.destroy)
btn_close.pack(side=tk.RIGHT, padx=5, pady=5)

frame_main = tk.Frame(root)
frame_main.pack(expand=True)

btn_save_all = tk.Button(frame_main, text="すべて保存", width=20, height=2,
                         command=lambda: threading.Thread(target=save_all_files).start())
btn_save_all.pack(pady=10)

btn_select = tk.Button(frame_main, text="ファイルを選択", width=20, height=2,
                       command=open_file_select)
btn_select.pack(pady=10)

btn_delete_all = tk.Button(frame_main, text="すべて削除", width=20, height=2,
                           command=delete_all_files)
btn_delete_all.pack(pady=10)

# GUI開始
root.mainloop()






# import os
# import tkinter as tk
# from tkinter import messagebox
# from tkinter import ttk
# from datetime import datetime
# import serial
# import time
# import threading

# # グローバル変数
# SERIAL_PORT = 'COM8'  # 接続ポート（例：COM8）
# BAUD_RATE = 115200
# SAVE_DIR = 'C:/'

# # SDカード内ファイル一覧をESP32から取得
# def get_sd_files():
#     try:
#         ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
#         ser.write(b'LIST\n')
#         time.sleep(1)
#         lines = ser.readlines()
#         ser.close()
#         return [line.decode('utf-8').strip() for line in lines if line.decode('utf-8').strip().upper().endswith('.CSV')]
#     except Exception as e:
#         messagebox.showerror("エラー", f"SDカード一覧の取得に失敗しました\n{e}")
#         return []

# # ファイルをESP32からPCにコピー
# def receive_file(file_name, save_path):
#     try:
#         ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
#         ser.write(f'READ {file_name}\n'.encode())
#         with open(os.path.join(save_path, file_name), 'w', encoding='utf-8') as f:
#             while True:
#                 line = ser.readline()
#                 if line.strip() == b'EOF':
#                     break
#                 f.write(line.decode('utf-8'))
#         ser.write(f'DELETE {file_name}\n'.encode())  # SDカードから削除
#         ser.flush()  # バッファをフラッシュして確実に送信
#         time.sleep(0.2)  # ESP側の処理待ち
#         ser.close()
#     except Exception as e:
#         messagebox.showerror("エラー", f"{file_name} の取得に失敗\n{e}")

# # すべて保存のロジック
# def save_all_files():
#     disable_main()
#     files = get_sd_files()
#     if not files:
#         messagebox.showinfo("情報", "ファイルは存在しません。")
#         enable_main()
#         return
#     folder_name = datetime.now().strftime('%Y%m%d%H%M%S') + '抜き取りデータ'
#     save_path = os.path.join(SAVE_DIR, folder_name)
#     os.makedirs(save_path, exist_ok=True)
#     for file in files:
#         receive_file(file, save_path)
#     messagebox.showinfo("完了", f"Cドライブ直下に保存しました")
#     enable_main()

# # すべて削除のロジック
# def delete_all_files():
#     files = get_sd_files()
#     if not files:
#         messagebox.showinfo("情報", "ファイルは存在しません。")
#         return
#     if not messagebox.askyesno("確認", "本当にすべて削除しますか？"):
#         return
#     try:
#         ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
#         ser.write(b'DELETEALL\n')
#         ser.flush()
#         time.sleep(0.5)
#         ser.close()
#         messagebox.showinfo("完了", "SDカード内のデータをすべて削除しました")
#     except Exception as e:
#         messagebox.showerror("エラー", f"SDカード内削除失敗\n{e}")

# # メイン画面の制御
# def disable_main():
#     for btn in [btn_save_all, btn_select, btn_delete_all]:
#         btn.config(state=tk.DISABLED)
#     root.protocol("WM_DELETE_WINDOW", lambda: None)

# def enable_main():
#     for btn in [btn_save_all, btn_select, btn_delete_all]:
#         btn.config(state=tk.NORMAL)
#     root.protocol("WM_DELETE_WINDOW", root.destroy)

# # ファイル選択画面（未実装）
# def open_file_select():
#     disable_main()
#     messagebox.showinfo("情報", "ファイル選択画面はまだ実装されていません。")
#     enable_main()

# # 既存関数の下に追加
# selected_files = set()
# current_page = 0
# FILES_PER_PAGE = 10
# file_checkbuttons = []
# file_vars = []
# select_window = None

# def open_file_select():
#     global select_window, current_page, selected_files
#     files = get_sd_files()
#     if not files:
#         messagebox.showinfo("情報", "ファイルは存在しません。")
#         return

#     # 別ウィンドウ作成
#     select_window = tk.Toplevel(root)
#     select_window.title("ファイルを選択")
#     select_window.geometry("500x400")
#     select_window.protocol("WM_DELETE_WINDOW", select_window.destroy)  # ✕ボタン有効

#     # タイトルバー
#     frame_title = tk.Frame(select_window, bg='#A3C2F2', height=40)
#     frame_title.pack(fill=tk.X)
#     label_title = tk.Label(frame_title, text="ファイルを選択", bg='#A3C2F2', font=("Arial", 12))
#     label_title.pack(side=tk.LEFT, padx=10)
#     btn_close = tk.Button(frame_title, text="✖", bg='red', fg='white', command=select_window.destroy)
#     btn_close.pack(side=tk.RIGHT, padx=5, pady=5)

#     frame_files = tk.Frame(select_window)
#     frame_files.pack(pady=10)

#     def show_page(page):
#         nonlocal file_checkbuttons, file_vars
#         for widget in frame_files.winfo_children():
#             widget.destroy()
#         file_checkbuttons = []
#         file_vars = []

#         start = page * FILES_PER_PAGE
#         end = start + FILES_PER_PAGE
#         for i, file_name in enumerate(files[start:end]):
#             var = tk.BooleanVar(value=file_name in selected_files)
#             chk = tk.Checkbutton(frame_files, text=file_name, variable=var)
#             file_vars.append(var)
#             file_checkbuttons.append((chk, file_name))
#             col = i // 5
#             row = i % 5
#             chk.grid(row=row, column=col, sticky='w', padx=30, pady=2)

#     def save_selected_files():
#         selected = [name for var, (_, name) in zip(file_vars, file_checkbuttons) if var.get()]
#         if not selected:
#             messagebox.showinfo("情報", "ファイルが選択されていません。")
#             return
#         folder_name = datetime.now().strftime('%Y%m%d%H%M%S') + '抜き取りデータ'
#         save_path = os.path.join(SAVE_DIR, folder_name)
#         os.makedirs(save_path, exist_ok=True)
#         for name in selected:
#             receive_file(name, save_path)
#         messagebox.showinfo("完了", "Cドライブ直下に保存しました")
#         select_window.destroy()

#     def delete_selected_files():
#         selected = [name for var, (_, name) in zip(file_vars, file_checkbuttons) if var.get()]
#         if not selected:
#             messagebox.showinfo("情報", "ファイルが選択されていません。")
#             return
#         if not messagebox.askyesno("確認", "選択したファイルを本当に削除しますか？"):
#             return
#         try:
#             ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
#             for name in selected:
#                 ser.write(f'DELETE {name}\n'.encode())
#                 ser.flush()
#                 time.sleep(0.2)
#             ser.close()
#             messagebox.showinfo("完了", "選択したファイルをすべて削除しました。")
#             select_window.destroy()
#         except Exception as e:
#             messagebox.showerror("エラー", f"ファイル削除に失敗しました\n{e}")

#     def prev_page():
#         nonlocal current_page
#         if current_page > 0:
#             update_selected()
#             current_page -= 1
#             show_page(current_page)

#     def next_page():
#         nonlocal current_page
#         if (current_page + 1) * FILES_PER_PAGE < len(files):
#             update_selected()
#             current_page += 1
#             show_page(current_page)

#     def update_selected():
#         for var, (_, name) in zip(file_vars, file_checkbuttons):
#             if var.get():
#                 selected_files.add(name)
#             else:
#                 selected_files.discard(name)

#     # 初期表示
#     show_page(current_page)

#     frame_nav = tk.Frame(select_window)
#     frame_nav.pack(pady=10)
#     tk.Button(frame_nav, text="< 前へ", command=prev_page).grid(row=0, column=0, padx=20)
#     tk.Button(frame_nav, text="次へ >", command=next_page).grid(row=0, column=1, padx=20)

#     frame_action = tk.Frame(select_window)
#     frame_action.pack(pady=10)
#     tk.Button(frame_action, text="戻る", width=10, command=select_window.destroy).grid(row=0, column=0, padx=10)
#     tk.Button(frame_action, text="保存", width=10, command=save_selected_files).grid(row=0, column=1, padx=10)
#     tk.Button(frame_action, text="削除", width=10, command=delete_selected_files).grid(row=0, column=2, padx=10)


# # ----------------------------
# # メイン画面
# # ----------------------------
# root = tk.Tk()
# root.title("SDカード抜き取り")
# root.geometry("400x300")

# frame_title = tk.Frame(root, bg='#A3C2F2', height=40)
# frame_title.pack(fill=tk.X)
# label_title = tk.Label(frame_title, text="メニュー", bg='#A3C2F2', font=("Arial", 12))
# label_title.pack(side=tk.LEFT, padx=10)
# btn_close = tk.Button(frame_title, text="✖", bg='red', fg='white', command=root.destroy)
# btn_close.pack(side=tk.RIGHT, padx=5, pady=5)

# frame_main = tk.Frame(root)
# frame_main.pack(expand=True)

# btn_save_all = tk.Button(frame_main, text="すべて保存", width=20, height=2,
#                          command=lambda: threading.Thread(target=save_all_files).start())
# btn_save_all.pack(pady=10)

# btn_select = tk.Button(frame_main, text="ファイルを選択", width=20, height=2,
#                        command=open_file_select)
# btn_select.pack(pady=10)

# btn_delete_all = tk.Button(frame_main, text="すべて削除", width=20, height=2,
#                            command=delete_all_files)
# btn_delete_all.pack(pady=10)

# # GUI開始
# root.mainloop()






# import os
# import tkinter as tk
# from tkinter import messagebox
# from tkinter import ttk
# from datetime import datetime
# import serial
# import time
# import threading

# # グローバル変数
# SERIAL_PORT = 'COM8'  # 接続ポート（例：COM8）
# BAUD_RATE = 115200
# SAVE_DIR = 'C:/'

# # SDカード内ファイル一覧をESP32から取得
# def get_sd_files():
#     try:
#         ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
#         ser.write(b'LIST\n')
#         time.sleep(1)
#         lines = ser.readlines()
#         ser.close()
#         return [line.decode('utf-8').strip() for line in lines if line.decode('utf-8').strip().upper().endswith('.CSV')]
#     except Exception as e:
#         messagebox.showerror("エラー", f"SDカード一覧の取得に失敗しました\n{e}")
#         return []

# # ファイルをESP32からPCにコピー
# def receive_file(file_name, save_path):
#     try:
#         ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
#         ser.write(f'READ {file_name}\n'.encode())
#         with open(os.path.join(save_path, file_name), 'w', encoding='utf-8') as f:
#             while True:
#                 line = ser.readline()
#                 if line.strip() == b'EOF':
#                     break
#                 f.write(line.decode('utf-8'))
#         ser.write(f'DELETE {file_name}\n'.encode())  # SDカードから削除
#         ser.close()
#     except Exception as e:
#         messagebox.showerror("エラー", f"{file_name} の取得に失敗\n{e}")

# # すべて保存のロジック
# def save_all_files():
#     disable_main()
#     files = get_sd_files()
#     if not files:
#         messagebox.showinfo("情報", "ファイルは存在しません。")
#         enable_main()
#         return
#     folder_name = datetime.now().strftime('%Y%m%d%H%M%S') + '抜き取りデータ'
#     save_path = os.path.join(SAVE_DIR, folder_name)
#     os.makedirs(save_path, exist_ok=True)
#     for file in files:
#         receive_file(file, save_path)
#     messagebox.showinfo("完了", f"Cドライブ直下に保存しました")
#     enable_main()

# # すべて削除のロジック（修正あり）
# def delete_all_files():
#     files = get_sd_files()
#     if not files:
#         messagebox.showinfo("情報", "ファイルは存在しません。")
#         return
#     if not messagebox.askyesno("確認", "本当にすべて削除しますか？"):
#         return
#     try:
#         ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
#         ser.write(b'DELETEALL\n')
#         ser.close()
#         messagebox.showinfo("完了", "SDカード内のデータをすべて削除しました")
#     except Exception as e:
#         messagebox.showerror("エラー", f"SDカード内削除失敗\n{e}")

# # メイン画面の制御
# def disable_main():
#     for btn in [btn_save_all, btn_select, btn_delete_all]:
#         btn.config(state=tk.DISABLED)
#     root.protocol("WM_DELETE_WINDOW", lambda: None)

# def enable_main():
#     for btn in [btn_save_all, btn_select, btn_delete_all]:
#         btn.config(state=tk.NORMAL)
#     root.protocol("WM_DELETE_WINDOW", root.destroy)

# # ファイル選択画面（未実装のプレースホルダ）
# def open_file_select():
#     disable_main()
#     messagebox.showinfo("情報", "ファイル選択画面はまだ実装されていません。")
#     enable_main()

# # ----------------------------
# # メイン画面
# # ----------------------------
# root = tk.Tk()
# root.title("SDカード抜き取り")
# root.geometry("400x300")

# frame_title = tk.Frame(root, bg='#A3C2F2', height=40)
# frame_title.pack(fill=tk.X)
# label_title = tk.Label(frame_title, text="メニュー", bg='#A3C2F2', font=("Arial", 12))
# label_title.pack(side=tk.LEFT, padx=10)
# btn_close = tk.Button(frame_title, text="✖", bg='red', fg='white', command=root.destroy)
# btn_close.pack(side=tk.RIGHT, padx=5, pady=5)

# frame_main = tk.Frame(root)
# frame_main.pack(expand=True)

# btn_save_all = tk.Button(frame_main, text="すべて保存", width=20, height=2,
#                          command=lambda: threading.Thread(target=save_all_files).start())
# btn_save_all.pack(pady=10)

# btn_select = tk.Button(frame_main, text="ファイルを選択", width=20, height=2,
#                        command=open_file_select)
# btn_select.pack(pady=10)

# btn_delete_all = tk.Button(frame_main, text="すべて削除", width=20, height=2,
#                            command=delete_all_files)
# btn_delete_all.pack(pady=10)

# # GUI開始
# root.mainloop()





# import os
# import tkinter as tk
# from tkinter import messagebox
# from tkinter import ttk
# from datetime import datetime
# import serial
# import time
# import threading

# # グローバル変数
# SERIAL_PORT = 'COM8'  # 接続ポート（例：COM8）
# BAUD_RATE = 115200
# SAVE_DIR = 'C:/'

# # SDカード内ファイル一覧をESP32から取得
# def get_sd_files():
#     try:
#         ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
#         ser.write(b'LIST\n')
#         time.sleep(1)
#         lines = ser.readlines()
#         ser.close()
#         return [line.decode('utf-8').strip() for line in lines if line.decode('utf-8').strip().upper().endswith('.CSV')]
#     except Exception as e:
#         messagebox.showerror("エラー", f"SDカード一覧の取得に失敗しました\n{e}")
#         return []

# # ファイルをESP32からPCにコピー
# def receive_file(file_name, save_path):
#     try:
#         ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
#         ser.write(f'READ {file_name}\n'.encode())
#         with open(os.path.join(save_path, file_name), 'w', encoding='utf-8') as f:
#             while True:
#                 line = ser.readline()
#                 if line.strip() == b'EOF':
#                     break
#                 f.write(line.decode('utf-8'))
#         ser.write(f'DELETE {file_name}\n'.encode())  # SDカードから削除
#         ser.close()
#     except Exception as e:
#         messagebox.showerror("エラー", f"{file_name} の取得に失敗\n{e}")

# # すべて保存のロジック
# def save_all_files():
#     disable_main()
#     files = get_sd_files()
#     if not files:
#         enable_main()
#         return
#     folder_name = datetime.now().strftime('%Y%m%d%H%M%S') + '抜き取りデータ'
#     save_path = os.path.join(SAVE_DIR, folder_name)
#     os.makedirs(save_path, exist_ok=True)
#     for file in files:
#         receive_file(file, save_path)
#     messagebox.showinfo("完了", f"Cドライブ直下に保存しました")
#     enable_main()

# # すべて削除のロジック
# def delete_all_files():
#     if not messagebox.askyesno("確認", "本当にすべて削除しますか？"):
#         return
#     try:
#         ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
#         ser.write(b'DELETEALL\n')
#         ser.close()
#         messagebox.showinfo("完了", "SDカード内のデータをすべて削除しました")
#     except Exception as e:
#         messagebox.showerror("エラー", f"SDカード内削除失敗\n{e}")

# # メイン画面の制御
# def disable_main():
#     for btn in [btn_save_all, btn_select, btn_delete_all]:
#         btn.config(state=tk.DISABLED)
#     root.protocol("WM_DELETE_WINDOW", lambda: None)

# def enable_main():
#     for btn in [btn_save_all, btn_select, btn_delete_all]:
#         btn.config(state=tk.NORMAL)
#     root.protocol("WM_DELETE_WINDOW", root.destroy)

# # ファイル選択画面（未実装のプレースホルダ）
# def open_file_select():
#     disable_main()
#     messagebox.showinfo("情報", "ファイル選択画面はまだ実装されていません。")
#     enable_main()

# # ----------------------------
# # メイン画面
# # ----------------------------
# root = tk.Tk()
# root.title("SDカード抜き取り")
# root.geometry("400x300")

# frame_title = tk.Frame(root, bg='#A3C2F2', height=40)
# frame_title.pack(fill=tk.X)
# label_title = tk.Label(frame_title, text="メニュー", bg='#A3C2F2', font=("Arial", 12))
# label_title.pack(side=tk.LEFT, padx=10)
# btn_close = tk.Button(frame_title, text="✖", bg='red', fg='white', command=root.destroy)
# btn_close.pack(side=tk.RIGHT, padx=5, pady=5)

# frame_main = tk.Frame(root)
# frame_main.pack(expand=True)

# btn_save_all = tk.Button(frame_main, text="すべて保存", width=20, height=2,
#                          command=lambda: threading.Thread(target=save_all_files).start())
# btn_save_all.pack(pady=10)

# btn_select = tk.Button(frame_main, text="ファイルを選択", width=20, height=2,
#                        command=open_file_select)
# btn_select.pack(pady=10)

# btn_delete_all = tk.Button(frame_main, text="すべて削除", width=20, height=2,
#                            command=delete_all_files)
# btn_delete_all.pack(pady=10)

# # GUI開始
# root.mainloop()






# import os
# import tkinter as tk
# from tkinter import messagebox
# from tkinter import ttk
# from datetime import datetime
# import serial
# import time
# import threading

# # グローバル変数
# SERIAL_PORT = 'COM8'  # 繋緯するポート
# BAUD_RATE = 115200
# SAVE_DIR = 'C:/'

# # SDカード内ファイル一覧をESP32から取得

# def get_sd_files():
#     try:
#         ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
#         ser.write(b'LIST\n')
#         time.sleep(1)
#         lines = ser.readlines()
#         ser.close()
#         # return [line.decode('utf-8').strip() for line in lines if line.strip().endswith('.csv')]
#         return [line.decode('utf-8').strip() for line in lines if line.decode('utf-8').strip().endswith('.csv')]

#     except Exception as e:
#         messagebox.showerror("エラー", f"SDカード一覧の取得に失敗しました\n{e}")
#         return []

# # ファイルをESP32からPCにコピー

# def receive_file(file_name, save_path):
#     try:
#         ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
#         ser.write(f'READ {file_name}\n'.encode())
#         with open(os.path.join(save_path, file_name), 'w', encoding='utf-8') as f:
#             while True:
#                 line = ser.readline()
#                 if line.strip() == b'EOF':
#                     break
#                 f.write(line.decode('utf-8'))
#         ser.write(f'DELETE {file_name}\n'.encode())  # ファイルをSDから削除
#         ser.close()
#     except Exception as e:
#         messagebox.showerror("エラー", f"{file_name} の取得に失敗\n{e}")

# # すべて保存のロジック

# def save_all_files():
#     disable_main()
#     files = get_sd_files()
#     if not files:
#         enable_main()
#         return
#     folder_name = datetime.now().strftime('%Y%m%d%H%M%S') + '抜き取りデータ'
#     save_path = os.path.join(SAVE_DIR, folder_name)
#     os.makedirs(save_path, exist_ok=True)
#     for file in files:
#         receive_file(file, save_path)
#     messagebox.showinfo("完了", f"Cドライブ直下に保存しました")
#     enable_main()

# # すべて削除のロジック

# def delete_all_files():
#     if not messagebox.askyesno("確認", "本当にすべて削除しますか？"):
#         return
#     try:
#         ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
#         ser.write(b'DELETEALL\n')
#         ser.close()
#         messagebox.showinfo("完了", "SDカード内のデータをすべて削除しました")
#     except Exception as e:
#         messagebox.showerror("エラー", f"SDカード内削除失敗\n{e}")

# # メイン画面の剉防

# def disable_main():
#     for btn in [btn_save_all, btn_select, btn_delete_all]:
#         btn.config(state=tk.DISABLED)
#     root.protocol("WM_DELETE_WINDOW", lambda: None)

# def enable_main():
#     for btn in [btn_save_all, btn_select, btn_delete_all]:
#         btn.config(state=tk.NORMAL)
#     root.protocol("WM_DELETE_WINDOW", root.destroy)

# # ファイル選択画面

# def open_file_select():
#     disable_main()
#     FileSelector(root)

# # ----------------------------
# # メイン画面
# # ----------------------------
# root = tk.Tk()
# root.title("SDカード抜き取り")
# root.geometry("400x300")

# frame_title = tk.Frame(root, bg='#A3C2F2', height=40)
# frame_title.pack(fill=tk.X)
# label_title = tk.Label(frame_title, text="メニュー", bg='#A3C2F2', font=("Arial", 12))
# label_title.pack(side=tk.LEFT, padx=10)
# btn_close = tk.Button(frame_title, text="✖", bg='red', fg='white', command=root.destroy)
# btn_close.pack(side=tk.RIGHT, padx=5, pady=5)

# frame_main = tk.Frame(root)
# frame_main.pack(expand=True)

# btn_save_all = tk.Button(frame_main, text="すべて保存", width=20, height=2, command=lambda: threading.Thread(target=save_all_files).start())
# btn_save_all.pack(pady=10)

# btn_select = tk.Button(frame_main, text="ファイルを選択", width=20, height=2, command=open_file_select)
# btn_select.pack(pady=10)

# btn_delete_all = tk.Button(frame_main, text="すべて削除", width=20, height=2, command=delete_all_files)
# btn_delete_all.pack(pady=10)

# # FileSelector は次のステップで実装

# root.mainloop()





# import os
# import tkinter as tk
# from tkinter import messagebox
# from tkinter import ttk
# from datetime import datetime
# import serial
# import serial.tools.list_ports
# import time
# import threading

# # ----------------------------------------
# # COMポート自動選択機能
# # ----------------------------------------
# def choose_serial_port():
#     ports = list(serial.tools.list_ports.comports())
#     if not ports:
#         messagebox.showerror("エラー", "利用可能なシリアルポートが見つかりませんでした。")
#         return None
#     elif len(ports) == 1:
#         return ports[0].device
#     else:
#         def set_selected_port(port):
#             nonlocal selected_port
#             selected_port = port
#             sel_root.destroy()

#         selected_port = None
#         sel_root = tk.Toplevel()
#         sel_root.title("COMポートを選択")
#         tk.Label(sel_root, text="使用するCOMポートを選んでください").pack(pady=10)
#         for port in ports:
#             b = tk.Button(sel_root, text=f"{port.device} - {port.description}",
#                           command=lambda p=port.device: set_selected_port(p))
#             b.pack(fill='x', padx=20, pady=2)
#         sel_root.grab_set()
#         sel_root.mainloop()
#         return selected_port

# # ----------------------------------------
# # 初期化処理：COMポート選択
# # ----------------------------------------
# root = tk.Tk()
# SERIAL_PORT = choose_serial_port()
# if not SERIAL_PORT:
#     root.destroy()
#     exit()

# # グローバル変数
# BAUD_RATE = 115200
# SAVE_DIR = 'C:/'

# # SDカード内ファイル一覧をESP32から取得
# def get_sd_files():
#     try:
#         ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
#         ser.write(b'LIST\n')
#         time.sleep(1)
#         lines = ser.readlines()
#         ser.close()
#         return [line.decode('utf-8').strip() for line in lines if line.strip().upper().endswith('.CSV')]
#     except Exception as e:
#         messagebox.showerror("エラー", f"SDカード一覧の取得に失敗しました\n{e}")
#         return []

# # ファイルをESP32からPCにコピー
# def receive_file(file_name, save_path):
#     try:
#         ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
#         ser.write(f'READ {file_name}\n'.encode())
#         with open(os.path.join(save_path, file_name), 'w', encoding='utf-8') as f:
#             while True:
#                 line = ser.readline()
#                 if line.strip() == b'EOF':
#                     break
#                 f.write(line.decode('utf-8'))
#         ser.write(f'DELETE {file_name}\n'.encode())  # ファイルをSDから削除
#         ser.close()
#     except Exception as e:
#         messagebox.showerror("エラー", f"{file_name} の取得に失敗\n{e}")

# # すべて保存のロジック
# def save_all_files():
#     disable_main()
#     files = get_sd_files()
#     if not files:
#         enable_main()
#         return
#     folder_name = datetime.now().strftime('%Y%m%d%H%M%S') + '抜き取りデータ'
#     save_path = os.path.join(SAVE_DIR, folder_name)
#     os.makedirs(save_path, exist_ok=True)
#     for file in files:
#         receive_file(file, save_path)
#     messagebox.showinfo("完了", f"Cドライブ直下に保存しました")
#     enable_main()

# # すべて削除のロジック
# def delete_all_files():
#     if not messagebox.askyesno("確認", "本当にすべて削除しますか？"):
#         return
#     try:
#         ser = serial.Serial(SERIAL_PORT, BAUD_RATE, timeout=2)
#         ser.write(b'DELETEALL\n')
#         ser.close()
#         messagebox.showinfo("完了", "SDカード内のデータをすべて削除しました")
#     except Exception as e:
#         messagebox.showerror("エラー", f"SDカード内削除失敗\n{e}")

# # メイン画面の制御
# def disable_main():
#     for btn in [btn_save_all, btn_select, btn_delete_all]:
#         btn.config(state=tk.DISABLED)
#     root.protocol("WM_DELETE_WINDOW", lambda: None)

# def enable_main():
#     for btn in [btn_save_all, btn_select, btn_delete_all]:
#         btn.config(state=tk.NORMAL)
#     root.protocol("WM_DELETE_WINDOW", root.destroy)

# # ファイル選択画面（未実装プレースホルダ）
# def open_file_select():
#     disable_main()
#     messagebox.showinfo("情報", "ファイル選択画面はまだ実装されていません。")
#     enable_main()

# # ----------------------------
# # メイン画面
# # ----------------------------
# root.title("SDカード抜き取り")
# root.geometry("400x300")

# frame_title = tk.Frame(root, bg='#A3C2F2', height=40)
# frame_title.pack(fill=tk.X)
# label_title = tk.Label(frame_title, text="メニュー", bg='#A3C2F2', font=("Arial", 12))
# label_title.pack(side=tk.LEFT, padx=10)
# btn_close = tk.Button(frame_title, text="✖", bg='red', fg='white', command=root.destroy)
# btn_close.pack(side=tk.RIGHT, padx=5, pady=5)

# frame_main = tk.Frame(root)
# frame_main.pack(expand=True)

# btn_save_all = tk.Button(frame_main, text="すべて保存", width=20, height=2, command=lambda: threading.Thread(target=save_all_files).start())
# btn_save_all.pack(pady=10)

# btn_select = tk.Button(frame_main, text="ファイルを選択", width=20, height=2, command=open_file_select)
# btn_select.pack(pady=10)

# btn_delete_all = tk.Button(frame_main, text="すべて削除", width=20, height=2, command=delete_all_files)
# btn_delete_all.pack(pady=10)

# root.mainloop()
