# Định dạng file tiền tố (Đọc Việt)

File `.json` khai báo các tiền tố (nhân vật) và giọng đọc của từng tiền tố. Nạp bằng nút **⬆ Nhập** ở khối
"Phân biệt giọng nam / nữ"; nút **⬇ Xuất** ghi ra đúng định dạng này (`doc-viet-tien-to.json`).
Mẫu: `samples/tien-to-mau.json`.

## Cấu trúc (version 2)

```json
{
  "app": "doc-viet",
  "type": "tien-to",
  "version": 2,
  "enabled": true,
  "heads": [
    { "name": "Lan",    "voice": "nu",  "tone": "am" },
    { "name": "ông Tư", "voice": "nam", "tone": "tram" }
  ],
  "defaults": { "voice": "nu", "tone": "goc" }
}
```

| Trường | Bắt buộc | Ý nghĩa |
|---|---|---|
| `app`, `type`, `version` | không | Nhãn nhận dạng, app không kiểm tra; nên ghi `2` cho file mới. |
| `enabled` | không | Bật "Phân biệt giọng" sau khi nạp. Bỏ trống = bật. |
| `heads` | **có** | Mảng tiền tố. |
| `heads[].name` | **có** | Tên tiền tố, ≤ 30 ký tự, không chứa `( ) [ ]`, không được là `chung` (có sẵn). Không phân biệt hoa/thường. Trong văn bản viết `(Lan)` hoặc `[Lan]`. |
| `heads[].voice` | **có** | `nam` hoặc `nu` (cũng nhận `nữ`), hoặc ID đầy đủ `vi-VN-NamMinhNeural` / `vi-VN-HoaiMyNeural`. |
| `heads[].tone` | **có** | `goc`, `tram`, `ratram`, `cao`, `ratcao`, `am`. |
| `defaults.voice`, `defaults.tone` | không | Giọng mặc định cho dòng không có tiền tố / `(chung)`. Nhận cùng giá trị như trên. |

## Cách nạp

- **Thêm vào** danh sách hiện có; trùng tên (không phân biệt hoa/thường) thì cập nhật giọng theo file. Muốn bắt đầu lại từ đầu thì xóa tiền tố cũ (✕) trước khi nhập.
- Mục sai bị bỏ qua, các mục đúng vẫn nạp; thông báo nêu lý do (ví dụ `Lan: voice sai`). Nếu không có mục nào hợp lệ thì không đổi gì.

## Tương thích

File version 1 cũ (`speakers.list` / `list`, `speakers.on`, voice là ID đầy đủ) vẫn nạp được.
