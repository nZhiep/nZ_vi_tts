# Tiến trình phát triển – Đọc Việt

Cập nhật: 2026-12-09 (giao diện PC 2 cột, sửa tạo mp3, nút Xóa không hỏi lại)

## Đã xong
- App web local (stdlib http.server + 1 file HTML): đọc, tốc độ 0.5–2.5x, thanh tiến độ (đã tải/đã đọc, bấm để tua), nền xanh đoạn đã tải.
- Đệm thích ứng: tách câu → chunk (chunk đầu 1 câu, sau ≤240 ký tự), tải song song nhiều luồng, tính ETA trước khi phát; văn bản ngắn phát ngay.
- Phát liền mạch (2 phần tử Audio, chuẩn bị đoạn kế).
- Cắt khoảng lặng đầu/đuôi mỗi chunk (miniaudio + lameenc) → đổi đoạn/đổi giọng mượt.
- Chuẩn hoá văn bản (ngày, số, tiền, đơn vị, viết tắt).
- Sắc thái giọng (pitch/rate) – 6 mức; chỉ 2 giọng Việt có sẵn, không đổi được giọng vùng miền.
- Tiền tố giọng: `(nam)`, `(nữ)`, `(chung)` + tiền tố tự tạo (tên, giọng, sắc thái), lưu localStorage; tiền tố đặt đầu/giữa dòng, tự cắt khỏi nội dung đọc.
- Xuất mp3 (job nền, tiến độ, chọn tốc độ, nhiều giọng theo tiền tố, bản sao ở `output/`).
- CLI (`read|say|app|voices`), MCP server cho Claude Desktop (`doc_van_ban`, `mo_app_doc`), skill `doc-viet`.
- Đóng gói di chuyển máy: `deps.py` (tự cài thư viện thiếu), `setup_claude.py`, `install.bat`, `start.bat`, `requirements.txt`, README.

## Đã sửa: bộ tải (2026-12-08)
- Triệu chứng: các đoạn tải "ngẫu nhiên", đoạn đầu kẹt → khựng. Nguyên nhân: edge-tts bị giới hạn tốc độ (≈3/4 yêu cầu lỗi `ConnectionClosedBeforeAudio`), cộng thử lại lồng nhau (edge-tts tự thử 2 lần + vòng thử của server) làm một đoạn lỗi kẹt >40 s.
- Server: tắt thử lại nội bộ của edge-tts (`max_retries=0`, timeout 8/25 s), tự thử 4 lần nhanh; khoá theo đoạn để yêu cầu trùng không gọi dịch vụ lần hai; tối đa 8 yêu cầu đồng thời tới dịch vụ.
- Trình duyệt: ưu tiên đoạn thiếu đầu tiên (thử lại sau 0,3 s), tự giảm số luồng khi lỗi và tăng lại khi ổn, không tải xa hơn 150 s phía trước khi đang phát; giao diện hiện đoạn đang tải (gạch xanh), lỗi (hồng) và "chờ đoạn N (thử lại k/5)".
- Đo thực tế (12/2026): giọng **tiếng Việt** của edge-tts chỉ thành công ~5–20% mỗi lần thử (lỗi `ConnectionClosedBeforeAudio` báo về sau ~3 s), trong khi giọng en-US thành công 6/6 → lỗi nằm ở phía dịch vụ cho giọng Việt, không phải do mạng/đồng hồ/tần suất gửi. edge-tts 7.4.2 đã là bản mới nhất.
- Đã thử và **bỏ**: gửi rải đều (cách 1/4/10 s vẫn 0–25% thành công) và ngắt mạch — vô ích vì lỗi không phụ thuộc tần suất.
- Đã làm: **gửi nhiều lần thử song song cho mỗi đoạn, lấy cái về trước** (hedging; 2–3 lần/đoạn, tối đa 8 kết nối toàn server, tự về 1 lần khi dịch vụ ổn ≥70%). Đo: 16 đoạn trong ~82 s, 12/16 xong ngay lần gọi đầu (mã cũ 8/16); đoạn đầu sẵn sàng sau ~20 s. Tốc độ tải ~45 ký tự/s ≈ 2–3 lần tốc độ đọc.
- Chưa thử: dùng lại một kết nối websocket cho nhiều đoạn; Azure Speech chính thức (gói F0) làm dự phòng — đã bàn, người dùng chưa chọn.
- Lưu ý khi đo: khởi động lại server phải kiểm tra PID đang giữ cổng 8765 thật sự đã đổi (có lần dừng không được tiến trình cũ nên đo nhầm mã cũ).

## Đã làm: nút Tải trước, quy tắc bắt đầu phát, tự tải (2026-12-08)
- Nút **⬇ Tải trước** tách khỏi nút Đọc: đang tải thì có vòng quay + "Đang tải k/N"; bấm lần nữa để dừng tải (không dừng được khi đang phát); đoạn lỗi hẳn thì nút thành "⟳ Thử lại n đoạn lỗi". Chỉ tải khi bấm Tải trước hoặc Đọc (không còn tự tải khi bấm Đọc dựng bản đọc).
- Bắt đầu phát khi đã tải **liên tục ~5 đoạn ở tốc độ 1x, nhân theo tốc độ phát** (1.5x → 8 đoạn, 2x → 10, 0.8x → 4), nhân thêm mức "Đệm" (vừa đủ/an toàn/rất an toàn); hoặc khi đã tải hết phần còn lại. Đệm lại giữa chừng chỉ cần một nửa. Thanh trạng thái hiện "đang đệm k/N đoạn".
- **Tự tải**: có văn bản mà 2 s không sửa/xóa thì tự dựng bản đọc và tải (ô "tự tải sau 2 giây" tắt/bật được, nhớ trong trình duyệt). Dán, gõ và mở file đều kích hoạt; gõ tiếp thì đếm lại 2 s.

- **Xuất/Nhập tiền tố** (nút ⬇ Xuất / ⬆ Nhập ở khối tiền tố): lưu danh sách tiền tố + giọng mặc định ra `doc-viet-tien-to.json` và nạp lại, nên cài đặt đi theo file thay vì kẹt trong trình duyệt. Nhập bỏ qua mục sai (tên `chung`, giọng/sắc thái không có, trùng tên).

## Đã sửa: giao diện PC + tạo mp3 (2026-12-09)
- **Tạo mp3 tự ngắt, không tới 100%:** nguyên nhân là một đoạn hết vòng thử thì hủy cả công việc; dịch vụ giọng Việt hay lỗi nên văn bản vài chục đoạn gần như chắc chắn dính. Giờ mỗi đoạn thử tối đa 12 lượt (nghỉ tăng dần), giao diện hiện "đã thử lại n lần (vẫn đang chạy)", có nút ✕ Hủy, chịu mất kết nối ngắn khi hỏi tiến độ; đoạn đã xong nằm sẵn trong cache nên tạo lại sẽ chạy tiếp. Thử thật: 3.415 ký tự / 8 đoạn / 66 s, file 176 s hợp lệ.
- **Bố cục PC hai cột** (rộng tới 1800 px): trái là khung đọc (tự cuộn) + thanh phát luôn ở dưới; phải là bảng điều khiển (Giọng & tải, Tiền tố, Lưu mp3) cuộn riêng, luôn thấy — hết cảnh phải kéo cuối trang mới bấm được và nút Lưu bị thanh phát che. Dưới 1000 px tự xếp một cột.
- **Nút 🗑 Xóa hết** xóa ngay, không hộp thoại xác nhận (theo yêu cầu); không hoàn tác được.
- **Hết giằng màn hình khi đang đọc:** chỉ tự cuộn khi câu đọc sắp ra khỏi khung; người dùng tự cuộn làm câu đọc ra khỏi tầm nhìn thì ngừng bám theo và hiện nút "⤓ Về chỗ đang đọc" (bấm nút, bấm một câu, hoặc tua thì bám lại).

## Đã làm: định dạng file tiền tố v2 (2026-12-09)
- Cấu trúc `heads[{name,voice,tone}]` + `defaults` + `enabled`, voice viết ngắn `nam`/`nu`; mô tả ở `docs/DINH-DANG-TIEN-TO.md`, mẫu `samples/tien-to-mau.json`. Nút Xuất ghi v2; nút Nhập vẫn đọc v1 cũ.
- Nhập = **thêm vào** danh sách hiện có (trùng tên thì cập nhật theo file); không có tuỳ chọn thay toàn bộ (muốn làm lại thì xóa ✕ trước). Mục sai bị bỏ qua và báo lý do từng mục.
- Đã thử trong trình duyệt: file mẫu, trùng tên, mục sai, file v1, file rỗng/không phải JSON.

## Đã làm: từ điển đọc + câu ký hiệu + app cửa sổ (2026-12-10)
- **Từ điển đọc** (`textnorm.py`, `data/rules.json`, khối "Từ điển đọc" bên phải): luật thay thế của người dùng (chữ thường hoặc regex, phân biệt hoa/thường, nguyên từ, bật/tắt, đổi thứ tự), bộ dựng sẵn bật/tắt từng nhóm (thêm: tỷ số `500/500` → `500 trên 500`, thập phân `3,5`, giờ `7h30`, `$ €`, `& = +`, emoji, chuỗi `---`/`+-\\\`, URL tắt mặc định), ô gõ thử, Xuất/Nhập (thêm vào). Chi tiết: `docs/DINH-DANG-TU-DIEN.md`, mẫu `samples/tu-dien-mau.json`.
- **Câu chỉ có ký hiệu** (`+-\\\`, `***`, `...`): server báo qua `/api/prepare` sau khi áp luật; hiện mờ gạch ngang, không gửi TTS, không tính thời lượng/đoạn, tự nhảy qua; thanh trạng thái ghi "bỏ qua n câu". Toàn văn bản chỉ có ký hiệu → báo không có nội dung đọc được.
- **Sửa lỗi cũ:** khóa cache giờ tính trên văn bản đã chuẩn hóa (đổi luật thì ra khóa mới; văn bản không đổi vẫn trúng cache cũ); `1.2000`/`3.14159` không còn bị cắt nhầm thành `12000`/`314159`; `đ` không còn ăn nhầm "đồng" (`0 đồng` → `0 đồngồng`); `ngày 3/2/2024` không còn thành "ngày ngày"; `ngày 3/2` → "ngày 3 tháng 2" thay vì "3 trên 2".
- **App cửa sổ** (`app.py`, pywebview/WebView2): mở UI trong cửa sổ riêng, tự thay bản cũ đang giữ cổng 8765 (xin `/api/shutdown`, không được thì tắt tiến trình python giữ cổng); server tắt `SO_REUSEADDR` nên hai bản không thể cùng bind một cổng (gốc của lỗi "server cũ còn sót" trên Windows). Không có WebView2 → tự mở trình duyệt. `py app.py --browser` để dùng trình duyệt; `--selftest` kiểm tra rồi thoát.
- **Cài đặt vào file:** giọng/tốc độ/tiền tố lưu `data/settings.json` qua `/api/settings` (không còn localStorage; lần đầu tự chép từ localStorage nếu file trống). `start.bat` chạy `app.py` bằng pyw (log ở `data/app.log`).
- **Đóng gói:** `build_exe.bat` → `dist\DocViet\DocViet.exe` (PyInstaller onedir, ~74 MB, không cần cài Python; `cache/`, `data/`, `output/` nằm cạnh exe). Đã chạy `DocViet.exe --selftest`: cửa sổ mở, tiêu đề đúng, từ điển và file cài đặt nạp được, thoát sạch cổng. **Chưa kiểm tra:** nghe âm thanh trong cửa sổ app/exe, nút Tải xuống mp3 trong WebView2, chạy exe trên máy khác chưa có WebView2.

## Đã làm: Lưu mp3 ở 1x dùng lại phần đã tải (2026-12-10)
- Ô tick **"ở 1x: dùng lại phần đã tải để đọc"** (khối Lưu mp3, mặc định bật, nhớ trong `data/settings.json`). Tốc độ lưu = 1.00 thì gửi đúng các đoạn mà trình đọc dùng (cùng `chunkPlan()`: văn bản, giọng, sắc thái, câu bỏ qua) với `exact:true` → server không cắt lại, đoạn nào đã tải để đọc thì trúng cache, chỉ tải phần còn thiếu; trạng thái ghi "dùng lại k đoạn đã tải, tải thêm n". Tốc độ khác 1x (hoặc bỏ tick) → tạo lại toàn bộ như cũ (đoạn ~500 ký tự, rate theo tốc độ).
- `exact` chỉ hợp lệ khi speed == 1.0 (server kiểm tra). Server thêm `_key()`, `cache_has()`, trường `cached` trong `/api/export/status`.
- Sửa lỗi: `do_POST` có `import threading` cục bộ làm `/api/shutdown` văng UnboundLocalError (bản app cũ không tắt nhẹ được; `app.py` vẫn có đường lui tắt tiến trình python giữ cổng).
- Đã thử trên server thử cổng 8799 + thư mục tạm: đủ cache → xong ngay (cached 3/3); thiếu 1 đoạn → "dùng lại 2, tải thêm 1"; 1.3x → `exact:false`.

## Đã làm: bản 1.0.0 — logo + trình cài đặt (2026-12-11)
- Logo do người dùng cung cấp (`assets/logo-src.webp`) → `make_icon.py` cắt ô vuông bo góc, tạo `assets/logo.png`, `assets/icon.ico`, `static/logo.png` (hiện ở đầu trang). Tên hiển thị: **nZ VN Speker**; phiên bản ở `appinfo.py` (hiện cạnh tên, dùng cho installer).
- `build_installer.bat` → PyInstaller (`nZ-VN-Speker.exe`) + Inno Setup (`installer.iss`) → `dist\nZ-VN-Speker-Setup-1.0.0.exe` (~26 MB, cài theo người dùng không cần admin, có Start Menu + tuỳ chọn Desktop). Bản cài đặt ghi dữ liệu ở `%APPDATA%\nZ VN Speker` (giữ lại khi gỡ). Đã thử: cài im lặng vào thư mục tạm → `--selftest` đạt → gỡ sạch, dữ liệu người dùng còn.
- Chưa kiểm tra: máy chưa có WebView2; SmartScreen sẽ cảnh báo vì installer chưa ký số.

## Đang làm: đổi giọng / giọng vùng miền (xem docs/THIET-KE-VOICE.md)
- Đã thử Piper (3 giọng Việt): loại, chất lượng không ổn.
- Đã làm prototype DSP `voice_lab/voicechanger.py` (WORLD vocoder): đổi cao độ, formant, hơi thở, nhấn nhá; có 6 preset (nam, nam-tram, nu-tre, be-gai, nguoi-gia, tham). Chưa tích hợp vào app; chưa có đánh giá nghe của người dùng.
- Chưa làm: voice conversion (kNN-VC/RVC) và TTS clone (viXTTS) – cần máy RTX 5060 + Python 3.11/3.12 + PyTorch CUDA 12.8+ và file mẫu giọng hợp lệ.
- **Việc tiếp theo trên máy RTX 5060:** làm theo mục 5 của docs/THIET-KE-VOICE.md.

## Hạn chế đã biết
- edge-tts chậm và có giới hạn tốc độ (mã 1006) khi song song quá nhiều → mặc định 6 luồng, thử lại 3 lần.
- Không có giọng vùng miền; pitch không đổi được giọng Bắc/Nam.
- CLI/MCP chưa hiểu tiền tố giọng.
- Báo cáo "file mp3 lưu không nghe được": chưa tái hiện; server đã kiểm tra file ghi ra hợp lệ, có nghe thử trước khi tải.
- Cài đặt trình duyệt (tiền tố, giọng, tốc độ) không đi theo thư mục khi chuyển máy.

## Hướng tiếp / việc còn mở
- Chưa kiểm tra giao diện < 1000 px (xếp 1 cột) và chưa nghe thử một lượt đọc dài thật sau khi đổi bố cục.
- Ý đã bàn, **chưa được duyệt**: "tải theo tốc độ nghe" — dùng chung các đoạn đã tải làm file mp3 (tải với `rate` edge = tốc độ chọn, phát với playbackRate tương đối; thống nhất cỡ đoạn 240 vs 500; tốc độ file chốt lúc tải).
- Có thể thêm nút "↶ Hoàn tác" vài giây sau khi Xóa hết.
- Cho CLI/MCP hỗ trợ tiền tố giọng.
- Thử engine khác (giọng vùng miền) nếu cần; đổi giọng trên máy RTX 5060 (xem docs/THIET-KE-VOICE.md mục 5).
