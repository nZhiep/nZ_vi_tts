# Thiết kế: đổi giọng / giọng vùng miền cho Đọc Việt

Trạng thái: **thiết kế + prototype DSP đã xong; phần học máy chưa làm** (sẽ làm trên máy RTX 5060 + i5-14600).
Cập nhật: 2026-12-08

## 1. Mục tiêu
Ngoài 2 giọng edge-tts (Hoài My, Nam Minh) cần thêm:
1. Đổi **chất giọng** (nam trầm, già, trẻ, thì thầm…).
2. Giọng **vùng miền** (Nam/Trung) – edge-tts không có.
3. Tích hợp vào app: mỗi tiền tố `(nam)`, `(nữ)`, tiền tố tự tạo chọn được "giọng nền + chất giọng/giọng mẫu".
Miễn phí, chạy local. Không dùng giọng người thật khi chưa có sự đồng ý/giấy phép.

## 2. Đã thử và kết quả
| Thử | Kết quả |
|---|---|
| Đổi pitch/rate của edge-tts (đã có trong app: "sắc thái") | Chỉ đổi cao độ, không đổi vùng miền |
| **Piper** (vais1000, 25hours_single, vivos), CPU | Bị loại: nhiều cảnh báo thiếu phoneme, người dùng nghe "không ổn" |
| **DSP – WORLD vocoder** (`voice_lab/voicechanger.py`) | Chạy tốt, ~2 s/6 s âm thanh trên CPU. Đổi được cao độ, formant, hơi thở, độ nhấn nhá. Cao độ đo được: gốc 225 Hz → `nam` 168, `nam-tram` 151, `nu-tre` 263, `be-gai` 301. **Chưa có đánh giá nghe của người dùng.** Không đổi được vùng miền; đẩy quá xa thì nghe như robot |

Máy hiện tại: RX 580 (AMD, không CUDA), i5-10400, 16 GB RAM, Python 3.14 → chỉ chạy học máy bằng CPU (chậm). PyTorch CPU cài được trên 3.14 (đã dry-run).

## 3. Kiến trúc đề xuất
```
văn bản ──► edge-tts (Hoài My / Nam Minh) ──► [bước 2: đổi giọng] ──► cắt lặng/mp3 ──► phát/xuất
                                                  ├─ A. DSP (voicechanger)        nhanh, không cần mẫu
                                                  ├─ B. Voice conversion (kNN-VC/RVC)  cần mẫu giọng đích
                                                  └─ C. TTS clone (viXTTS)        thay luôn edge-tts, cần mẫu 6–10 s
```
- **A. DSP**: giữ nguyên. Làm sẵn thư viện `change(x, sr, pitch, formant, breath, range_)`.
- **B. Voice conversion** (kNN-VC hoặc RVC): lấy audio edge-tts → đổi sang chất giọng của file mẫu. Giữ nội dung và cách phát âm gốc, **không đổi vùng miền**. Hợp để có giọng nam/già/trẻ "thật".
- **C. viXTTS (hoặc F5-TTS tiếng Việt)**: đọc thẳng bằng giọng mẫu, **bắt chước cả phát âm vùng miền** nếu mẫu là giọng Nam/Trung. Chậm hơn, cần GPU.
- Mỗi tiền tố trong app có thêm trường `engine` ∈ {edge, edge+dsp, vc, clone} và tham số tương ứng; lưu cùng `speakers` trong localStorage.

## 4. Quyết định đã chốt / còn mở
Chốt:
- Làm local, miễn phí; mỗi engine là một mô-đun độc lập, bật khi đã cài, thiếu thì app tự rơi về edge-tts (giống cách `deps.py` hoạt động).
- Giữ cache theo khóa gồm cả engine + tham số.
Còn mở (cần người dùng):
- Nguồn **file mẫu giọng đích hợp lệ** (giọng chính chủ, người quen đồng ý, hoặc kho mở có giấy phép như VIVOS / FPT Open Speech). Chưa có.
- Ưu tiên: giọng nam thật (→ B) hay giọng vùng miền (→ C).
- Có tích hợp vào app hay chỉ làm CLI trước (khuyến nghị: CLI trước, tích hợp sau khi nghe ổn).

## 5. Kế hoạch trên máy RTX 5060 + i5-14600
1. Cài **Python 3.11 hoặc 3.12** (tránh 3.14 cho học máy). Tạo venv riêng `voice_lab/venv`.
2. Cài **PyTorch bản CUDA 12.8+** (dòng RTX 50/Blackwell cần bản này; bản cũ báo không hỗ trợ card). Kiểm tra: `torch.cuda.is_available()` và tên card.
3. Cài + chạy thử **kNN-VC** (nhanh, ít phụ thuộc) với một file mẫu; đo thời gian.
4. Cài + chạy thử **viXTTS**; đo thời gian/câu và VRAM (dự kiến 4–6 GB trong 8 GB của 5060). Cảnh báo: bản Coqui TTS gốc có thể lỗi trên card đời mới → thử bản fork còn bảo trì.
5. So sánh nghe: edge gốc vs DSP vs VC vs clone → chọn engine mặc định.
6. Viết `voice_lab/engines/{dsp,vc,clone}.py` cùng giao diện `convert(audio_in, cfg) -> audio_out`; nối vào `server.py` (`get_audio` thêm tham số `engine`) và UI tiền tố.
7. Cập nhật `deps.py` (tách nhóm phụ thuộc "voice" tùy chọn, không bắt cài mặc định), README, PROGRESS.

Dung lượng tải dự kiến 3–5 GB (PyTorch CUDA + mô hình). Hỏi người dùng trước khi tải.

## 6. Rủi ro
- Chất lượng VC/clone phụ thuộc mạnh vào độ sạch của file mẫu.
- Giọng vùng miền từ clone có thể không ổn định/nhầm dấu; cần nghe kiểm.
- Độ trễ cao hơn edge-tts → ảnh hưởng cơ chế đệm (ETA, số luồng): cần điều chỉnh `canStart()` theo engine.
- Pháp lý/đạo đức: không nhân bản giọng người thật nếu chưa có đồng ý; ghi nguồn và giấy phép của mẫu trong `voice_lab/refs/README`.

## 7. Cách chạy prototype DSP hiện có
```
cd voice_lab
py -m venv venv && venv\Scripts\python -m pip install -r requirements.txt
venv\Scripts\python voicechanger.py --list
venv\Scripts\python voicechanger.py ../samples/hoaimy_goc.mp3 nam.mp3 --preset nam
```
