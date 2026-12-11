"""Doc Viet - app cua so: bao server local trong mot cua so rieng (pywebview).

Chay:   py app.py            (--browser: mo bang trinh duyet nhu cu, --selftest: kiem tra roi thoat)
Neu co ban cu dang giu cong 8765 thi tu thay bang ban nay. Khong co pywebview/WebView2 -> tu dung trinh duyet.
"""
import os, subprocess, sys, threading, time, urllib.request, webbrowser
from pathlib import Path

ROOT = (Path(os.environ.get("APPDATA", Path.home())) / "nZ VN Speker") if getattr(sys, "frozen", False) else Path(__file__).parent   # bản cài đặt: %APPDATA%\nZ VN Speker (dữ liệu, log)
SRC = Path(sys.executable).parent if getattr(sys, "frozen", False) else Path(__file__).parent
sys.path.insert(0, str(SRC))
if sys.stdout is None or sys.stderr is None:          # chạy bằng pythonw: không có console → ghi log ra file
    (ROOT / "data").mkdir(parents=True, exist_ok=True)
    _log = open(ROOT / "data" / "app.log", "a", encoding="utf-8", buffering=1)
    sys.stdout = sys.stdout or _log; sys.stderr = sys.stderr or _log

import deps; deps.ensure()
from appinfo import APP_NAME
import server

URL = f"http://127.0.0.1:{server.PORT}/"


def _ping(path="api/voices", timeout=1.5):
    try:
        with urllib.request.urlopen(URL + path, timeout=timeout) as r: return r.status == 200
    except Exception:
        return False


def _pid_on_port():
    try:
        out = subprocess.run(["netstat", "-ano", "-p", "tcp"], capture_output=True, text=True, creationflags=0x08000000).stdout
    except Exception:
        return None
    for ln in out.splitlines():
        p = ln.split()
        if len(p) >= 5 and p[1].endswith(f":{server.PORT}") and p[3] == "LISTENING": return int(p[4])
    return None


def free_port():
    """Giải phóng cổng nếu bản cũ còn giữ: xin tắt nhẹ nhàng trước, không được thì tắt tiến trình python giữ cổng."""
    for _ in range(2):
        try:
            server.make_server().server_close(); return True       # bind được = cổng trống
        except OSError:
            pass
        if _ping():
            try:
                urllib.request.urlopen(urllib.request.Request(URL + "api/shutdown", data=b"", method="POST", headers={"X-Docviet": "1"}), timeout=2).read()
            except Exception:
                pass
            time.sleep(1.2)
    pid = _pid_on_port()
    if pid:
        name = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/FO", "CSV", "/NH"], capture_output=True, text=True, creationflags=0x08000000).stdout.lower()
        if "python" in name or "nz-vn-speker" in name:
            subprocess.run(["taskkill", "/PID", str(pid), "/F"], capture_output=True, creationflags=0x08000000); time.sleep(1)
    try:
        server.make_server().server_close(); return True
    except OSError:
        return False


def main():
    selftest, use_browser = "--selftest" in sys.argv, "--browser" in sys.argv
    if not free_port():
        print(f"Cổng {server.PORT} đang bị chương trình khác giữ, không thay được.", file=sys.stderr)
        if _ping(): webbrowser.open(URL)                   # có vẻ là bản Đọc Việt cũ không tắt được → mở luôn
        return 1
    srv = server.make_server()
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    print(f"Doc Viet chay tai {URL}", file=sys.stderr)

    webview = None
    if not use_browser:
        try:
            deps.ensure({"webview": "pywebview"}, quiet=True)
            import webview
        except (SystemExit, Exception) as e:
            print(f"Không dùng được cửa sổ app ({e}) → mở bằng trình duyệt.", file=sys.stderr); webview = None
    if webview is None:
        webbrowser.open(URL)
        try:
            while True: time.sleep(3600)
        except KeyboardInterrupt:
            return 0

    webview.settings["ALLOW_DOWNLOADS"] = True              # nút "Tải xuống" mp3
    win = webview.create_window(APP_NAME, URL, width=1400, height=900, min_size=(900, 600))
    result = {}
    def selftest_job():
        try:
            time.sleep(2.5)
            result["title"] = win.evaluate_js("document.title")
            result["rules"] = win.evaluate_js("typeof DC==='object' && Array.isArray(DC.rules)")
            result["settings_proxy"] = win.evaluate_js("typeof LS")
        except Exception as e:
            result["err"] = repr(e)
        finally:
            win.destroy()
    store = ROOT / "data" / "webview"; store.mkdir(parents=True, exist_ok=True)
    webview.start(selftest_job if selftest else None, private_mode=False, storage_path=str(store))
    srv.shutdown()
    if selftest:
        print("SELFTEST", result); return 0 if result.get("title") == APP_NAME else 2
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except SystemExit:
        raise
    except BaseException:
        import traceback
        traceback.print_exc()                              # chạy ẩn (pythonw): lỗi vào data/app.log
        try:
            import ctypes; ctypes.windll.user32.MessageBoxW(0, "nZ VN Speker không mở được.\nXem chi tiết ở data\\app.log", "nZ VN Speker", 0x10)
        except Exception: pass
        sys.exit(1)
