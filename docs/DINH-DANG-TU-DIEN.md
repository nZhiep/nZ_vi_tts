# Từ điển đọc (Đọc Việt)

Bước chuẩn hóa văn bản trước khi gửi đi đọc. Lưu ở `data/rules.json` (tự tạo khi bấm lưu lần đầu; xóa file = về mặc định).
Chỉnh trong app ở khối **Từ điển đọc**: sửa là tự lưu sau ~0,5 giây. Mã: `textnorm.py`.

## Thứ tự xử lý

1. **Luật của bạn** (`rules`), từ trên xuống dưới.
2. **Bộ dựng sẵn** (`builtins`), từng nhóm bật/tắt.
3. **Câu bỏ qua** (`skipSymbols`): bản đọc cuối cùng không còn chữ hay số nào thì không đọc.

Luật của bạn chạy trước nên thắng bộ dựng sẵn. Ví dụ luật `+` → `cộng` làm câu `+` không còn là câu ký hiệu.

## Cấu trúc file

```json
{
  "app": "doc-viet",
  "type": "tu-dien",
  "version": 1,
  "skipSymbols": true,
  "builtins": { "ratio": true, "url": false },
  "rules": [
    { "find": "500/500", "replace": "500 trên 500" },
    { "find": "(\\d+)x(\\d+)", "replace": "\\1 nhân \\2", "regex": true },
    { "find": "AI", "replace": "ây ai", "whole": true, "case": true }
  ]
}
```

| Trường | Ý nghĩa |
|---|---|
| `skipSymbols` | `true` (mặc định): câu chỉ có ký hiệu như `+-\\\`, `***`, `...` hiện mờ, không gửi đi đọc, tự nhảy qua. |
| `builtins` | Khóa nhóm → `true`/`false`. Khóa không ghi dùng mặc định. Danh sách khóa ở bảng dưới. |
| `rules[].find` | **Bắt buộc**, ≤ 200 ký tự. Chữ cần tìm, hoặc biểu thức chính quy nếu `regex`. |
| `rules[].replace` | Chữ thay vào, ≤ 200 ký tự. Để trống = bỏ chữ tìm được. Có `regex` thì dùng `\1`, `\2` cho nhóm bắt. |
| `rules[].regex` | `true`: `find` là biểu thức chính quy Python. Mặc định `false`. |
| `rules[].case` | `true`: phân biệt hoa/thường. Mặc định `false` (không phân biệt). |
| `rules[].whole` | `true`: chỉ khớp nguyên từ (không dính chữ/số hai bên). Mặc định `false`. |
| `rules[].on` | `false`: tạm tắt luật. Mặc định `true`. |
| `rules[].note` | Ghi chú tùy ý. |

Luật sai (thiếu `find`, regex lỗi, quá dài) làm lần lưu bị từ chối và báo số thứ tự luật; không lưu gì cả.

## Bộ dựng sẵn

| Khóa | Mặc định | Ví dụ |
|---|---|---|
| `emoji` | bật | `😀` → (bỏ) |
| `junk` | bật | `----`, `====`, `+-\\\` → (bỏ) |
| `abbr` | bật | `UBND` → Ủy ban nhân dân |
| `date` | bật | `3/2/2024` → ngày 3 tháng 2 năm 2024; `ngày 3/2` → ngày 3 tháng 2 |
| `ratio` | bật | `500/500` → 500 trên 500 |
| `thousands` | bật | `1.500.000` → 1500000 (chỉ nhóm đúng ba chữ số; `1.2000` và `3.14159` giữ nguyên) |
| `decimal` | bật | `3,5` → 3 phẩy 5 |
| `time` | bật | `7h30` → 7 giờ 30; `10:30` → 10 giờ 30 |
| `units` | bật | `5kg` → 5 ki lô gam |
| `percent` | bật | `10%` → 10 phần trăm; `5đ` → 5 đồng |
| `money` | bật | `$50` → 50 đô la |
| `symbols` | bật | `A & B` → A và B; `1+2` → 1 cộng 2; `=` → bằng |
| `url` | tắt | đường dẫn → "đường dẫn"; email → "địa chỉ thư điện tử" |

## Nhập / xuất

- **⬇ Xuất** ghi `doc-viet-tu-dien.json` đúng cấu trúc trên.
- **⬆ Nhập** đọc file cùng cấu trúc, chỉ cần có mảng `rules`. **Thêm vào** danh sách hiện có; trùng `find` (cùng kiểu regex) thì cập nhật. `builtins` và `skipSymbols` trong file, nếu có, được áp dụng. Mục sai bị bỏ qua và báo lý do. Mẫu: `samples/tu-dien-mau.json`.

## Ghi chú kỹ thuật

- Khóa cache audio tính trên **văn bản đã chuẩn hóa**, nên đổi luật thì đoạn đó được tạo lại, còn văn bản chuẩn hóa không đổi thì dùng lại cache cũ.
- Khung đọc luôn hiện nguyên văn; chỉ bản gửi đi đọc mới bị chuẩn hóa. Gõ thử một câu vào ô "Gõ thử" để xem bản sẽ đọc.
- CLI và MCP dùng chung bộ luật này (cùng đi qua `get_audio`).
