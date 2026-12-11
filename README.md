# nZ VN Speker – app đọc văn bản tiếng Việt (local, miễn phí)

![logo](assets/logo.png)

## Cài đặt nhanh (Windows 10/11)

Tải **`nZ-VN-Speker-Setup-1.0.0.exe`** ở mục [Releases](https://github.com/nZhiep/nZ_vi_tts/releases), bấm đúp để cài (không cần quyền admin, không cần cài Python). Dữ liệu người dùng (cài đặt, từ điển, cache, mp3 đã xuất) nằm ở `%APPDATA%\nZ VN Speker` và **được giữ lại khi gỡ app**. Cần Microsoft Edge WebView2 Runtime (Windows 11 có sẵn; Windows 10 thường có cùng Edge).

Tự đóng gói: `build_installer.bat` (cần Python và Inno Setup 6: `winget install JRSoftware.InnoSetup`).

---

*Phần dưới là cách chạy từ mã nguồn.*

Dùng giọng edge-tts (Microsoft Neural: Hoài My – nữ, Nam Minh – nam). **Cần internet** khi tạo giọng mới (đoạn đã có trong `cache/` thì đọc lại không cần mạng).

## Chạy trên máy mới

1. Cài Python 3.10+ từ https://www.python.org/downloads/ (tick **Add python.exe to PATH**).
2. Giải nén thư mục `vi-tts` ở bất kỳ đâu.
3. (Tuỳ chọn, dùng với Claude) bấm đúp `install.bat`: tự cài thư viện thiếu, cài skill `doc-viet` và đăng ký MCP server cho Claude Desktop. Sau đó **thoát hẳn Claude Desktop rồi mở lại**.
4. Bấm đúp **`Doc Viet.lnk`** (tạo bằng `powershell -ExecutionPolicy Bypass -File make_shortcut.ps1`, thêm `-Desktop` để tạo ra Desktop; có icon, không hiện console) hoặc `start.bat` → mở **cửa sổ app Đọc Việt** (pywebview; lần đầu tự cài). Nếu máy không có WebView2 thì tự mở bằng trình duyệt tại http://127.0.0.1:8765. Mở lại app khi bản cũ đang chạy thì bản mới tự thay bản cũ.
   - Dùng trình duyệt thay cửa sổ: `py app.py --browser`. Chạy thẳng server: `py server.py`.

Thư viện thiếu (edge-tts, miniaudio, lameenc, pywebview, mcp) **tự được cài** ở lần chạy đầu (`deps.py`); nếu thất bại sẽ in lệnh pip để chạy tay: `py -m pip install -r requirements.txt`.

Đổi thư mục dự án thì chạy lại `py setup_claude.py`.

## Dùng app

Dán/mở văn bản, chọn giọng + sắc thái, chỉnh tốc độ, bấm Đọc. Nền xanh = đoạn đã tải. Lưu mp3 ở ô "Lưu file" (chọn tốc độ riêng).

Tiền tố giọng: `(nam)`, `(nữ)`, `(chung)` hoặc tiền tố tự tạo; đặt ở đầu dòng hoặc giữa dòng, có hiệu lực đến tiền tố kế tiếp/hết dòng và không bị đọc ra.

Từ điển đọc (khối bên phải): luật thay thế của bạn (vd `500/500` → `500 trên 500`), bộ chuẩn hóa dựng sẵn bật/tắt từng nhóm, và bỏ qua các câu chỉ có ký hiệu như `+-\\\`. Cấu trúc file: `docs/DINH-DANG-TU-DIEN.md`. File tiền tố: `docs/DINH-DANG-TIEN-TO.md`.

## CLI

```
py cli.py read file.txt -o out.mp3 --speed 1.3 --voice nu --tone goc
py cli.py say "Xin chào" --play
py cli.py app
py cli.py voices
```

CLI/MCP chưa hỗ trợ tiền tố giọng (chỉ app), nhưng dùng chung **từ điển đọc** (`data/rules.json`).

## Thư mục

- `app.py` cửa sổ app; `server.py` server + TTS + export; `textnorm.py` từ điển/chuẩn hóa; `static/index.html` giao diện; `cli.py`; `mcp_server.py`; `deps.py`; `setup_claude.py`
- `data/` cài đặt (`settings.json`, `rules.json`) — đi theo thư mục, chép sang máy khác được
- `cache/` âm thanh đã tạo (giữ để khỏi tạo lại), `output/` file mp3 đã xuất, `samples/` mẫu sắc thái giọng
- `skill/doc-viet/SKILL.md` mẫu skill (`{{VITTS}}` được thay bằng đường dẫn thật)

## Lưu ý

- Cài đặt trong app (tiền tố tự tạo, giọng, tốc độ) giờ lưu ở `data/settings.json`, đi theo thư mục. Bản trước lưu trong trình duyệt: muốn mang sang thì bấm ⬇ Xuất ở khối tiền tố trên bản cũ rồi ⬆ Nhập trong app mới.
- Văn bản được gửi tới dịch vụ TTS của Microsoft.
- Quá nhiều luồng song song có thể bị giới hạn (lỗi 1006): hạ `--workers` / ô luồng trong app.
