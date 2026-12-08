---
name: doc-viet
description: Đọc văn bản tiếng Việt thành giọng nói (TTS) có chỉnh tốc độ, sắc thái giọng, phân biệt giọng nam/nữ. Dùng khi người dùng muốn "đọc", "nghe", "đọc to", "chuyển text thành giọng nói/mp3/audio" cho nội dung tiếng Việt (file .txt/.md, đoạn văn dán vào, kết quả Claude vừa viết), hoặc muốn mở app đọc text. Công cụ nằm ở {{VITTS}} (edge-tts, miễn phí, cần internet).
---

# Đọc Việt – đọc text tiếng Việt, chỉnh tốc độ

Công cụ ở `{{VITTS}}`. Giọng đọc dùng edge-tts (Microsoft Neural), miễn phí, **cần internet**. Thư viện còn thiếu sẽ tự được cài ở lần chạy đầu. Có 2 cách dùng:

## 1. Xuất file mp3 (cách Claude nên dùng khi người dùng muốn nghe/lấy audio)

```powershell
py {{VITTS}}\cli.py read <file.txt|-> -o <out.mp3> --speed 1.3 --voice nu --tone goc --play
py {{VITTS}}\cli.py say "Xin chào các bạn" --speed 1.2 --play
```

- `read <file>`: đọc file `.txt`/`.md` (UTF-8). `-` = đọc từ stdin.
- `say "<văn bản>"`: đọc một đoạn ngắn truyền thẳng.
- `--speed 0.5–2.0` (mặc định 1.0). "Đọc nhanh/chậm" → 1.3 / 0.8.
- `--voice nu` (Hoài My, nữ – mặc định) hoặc `nam` (Nam Minh).
- `--tone goc|tram|ratram|cao|ratcao|am`: sắc thái giọng (chỉ đổi cao độ/tốc độ nền, **không đổi vùng miền**; edge-tts chỉ có 2 giọng Việt).
- `-o` đường dẫn mp3; bỏ trống thì lưu vào thư mục temp và in đường dẫn ra.
- `--play` mở file bằng trình phát mặc định của Windows.
- `--workers 6` số luồng gọi API song song (mặc định 6; hạ xuống 3–4 nếu gặp lỗi bị giới hạn tốc độ).

Quy trình khi người dùng nhờ đọc một nội dung có sẵn trong hội thoại:
1. Ghi nội dung ra file `.txt` UTF-8 (trong thư mục làm việc/scratchpad, không phải trong thư mục dự án).
2. Chạy `cli.py read` với `--play` (hoặc `-o` nếu họ muốn giữ file).
3. Báo đường dẫn mp3 và thời gian tạo; văn bản vài trăm chữ mất khoảng 20–40 giây.

Chỉ đọc nội dung tiếng Việt. Văn bản nhiều tiếng Anh sẽ bị đọc theo kiểu Việt.

## 2. Mở app web local (nghe liên tục, nhiều giọng, tiền tố nam/nữ)

```powershell
py {{VITTS}}\cli.py app
```

Mở `http://127.0.0.1:8765` (hoặc người dùng bấm đúp `start.bat` trong thư mục dự án). Trong app:
- Dán/mở file text, chọn giọng + sắc thái, kéo tốc độ 0.5–2.5x, thanh tiến độ (đã tải/đã đọc), bấm vào thanh để tua, nền xanh = đoạn đã tải.
- **Phân biệt giọng theo tiền tố**: bật tick "Phân biệt giọng nam / nữ", gõ tiền tố ở **đầu dòng hoặc giữa dòng**: `(nam)`, `(nữ)`, `(chung)` hoặc tiền tố tự tạo (tên + giọng + sắc thái, lưu trong trình duyệt). Tiền tố có hiệu lực tới tiền tố kế tiếp hoặc hết dòng; không tiền tố/`(chung)` = giọng mặc định. Tiền tố đã đăng ký luôn bị cắt khỏi nội dung đọc.
- **Lưu mp3**: chọn tốc độ lưu → "Tạo mp3" → nút "Tải xuống" quay tròn tới khi xong. Bản sao nằm trong `{{VITTS}}\output`.

Tiền tố nam/nữ hiện chỉ có trong **app**, CLI/MCP chưa hỗ trợ (CLI/MCP dùng một giọng cho cả văn bản).

Server app chạy mãi: dùng `run_in_background`, nhắc người dùng đóng khi xong.

## Lưu ý kỹ thuật

- Cài/kiểm tra phụ thuộc: `py {{VITTS}}\deps.py mcp` (cũng tự chạy khi mở app).
- Audio được cắt khoảng lặng đầu/cuối rồi mã hoá lại (miniaudio + lameenc) để đổi đoạn/giọng không bị ngắt nhịp; cache nằm ở `{{VITTS}}\cache`.
- Văn bản được chuẩn hoá trước khi đọc (ngày `15/03/2026`, số `1.500.000đ`, đơn vị `2kg`, vài viết tắt như `TP.HCM`, `UBND`); thêm viết tắt vào bảng `ABBR` trong `server.py`.
- Lỗi thường gặp: không có internet → lỗi kết nối; bị giới hạn khi quá nhiều luồng ("service closed the connection", mã 1006) → giảm `--workers` hoặc đợi vài phút.
- Văn bản được gửi tới dịch vụ TTS của Microsoft: không đọc nội dung nhạy cảm/riêng tư nếu người dùng chưa đồng ý.
