"""Chuan hoa van ban truoc khi doc (Doc Viet).

Hai tang, chay theo thu tu:
  1. Luat cua nguoi dung (data/rules.json -> "rules"): tim -> thay bang (chu thuong hoac regex).
  2. Bo dung san (tung nhom bat/tat trong data/rules.json -> "builtins").
Sau cung, cau/doan chi con ky hieu (khong co chu, so) coi la "bo qua" (skip) neu "skipSymbols" bat.
Dinh dang file: docs/DINH-DANG-TU-DIEN.md
"""
import json, os, re, sys, threading
from pathlib import Path

ROOT = (Path(os.environ.get("APPDATA", Path.home())) / "nZ VN Speker") if getattr(sys, "frozen", False) else Path(__file__).parent   # bản cài đặt: %APPDATA%\nZ VN Speker
DATA = ROOT / "data"
RULES_FILE = DATA / "rules.json"

ABBR = {"TP.HCM": "Thành phố Hồ Chí Minh", "TP.": "Thành phố ", "UBND": "Ủy ban nhân dân",
        "THPT": "trung học phổ thông", "THCS": "trung học cơ sở", "VND": "đồng", "VNĐ": "đồng"}
UNITS = {"kg": "ki lô gam", "km": "ki lô mét", "cm": "xăng ti mét", "mm": "mi li mét",
         "m": "mét", "g": "gam", "ml": "mi li lít", "l": "lít", "%": " phần trăm", "đ": " đồng"}

EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿⬀-⯿︀-️​-‍⁠﻿]")
CTRL = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")


def _abbr(t):
    for k, v in ABBR.items(): t = t.replace(k, v)
    return t

def _date(t):
    t = re.sub(r"(?i:\bngày\s+)?(?<![\d/])(\d{1,2})/(\d{1,2})/(\d{4})(?![\d/])", r"ngày \1 tháng \2 năm \3", t)
    # "ngày 3/2", "từ 1/6 đến 5/6": có từ chỉ ngày đứng trước thì d/m là ngày tháng, không phải tỷ số
    return re.sub(r"(?i)\b(ngày|vào|từ|đến|hôm|hạn)\s+(\d{1,2})/(\d{1,2})(?![\d/])", r"\1 \2 tháng \3", t)

def _ratio(t):          # 500/500 -> 500 trên 500 (ngày tháng đã xử lý ở bước trước)
    return re.sub(r"(?<![\d/.])(\d+)\s?/\s?(\d+)(?![\d/])", r"\1 trên \2", t)

def _thousands(t):      # 1.500.000 -> 1500000 (chỉ khi nhóm ba chữ số đúng chuẩn, không dính chữ số kế bên)
    return re.sub(r"(?<![\d.])(\d{1,3}(?:\.\d{3})+)(?![\d])", lambda m: m.group(1).replace(".", ""), t)

def _decimal(t):        # 3,5 -> 3 phẩy 5 (chỉ 1-2 chữ số sau dấu phẩy, tránh nhầm với 1,500)
    return re.sub(r"(?<![\d,.])(\d+),(\d{1,2})(?![\d,])", r"\1 phẩy \2", t)

def _units(t):
    return re.sub(r"(\d)\s?(kg|km|cm|mm|ml|g|m|l)\b", lambda m: m.group(1) + " " + UNITS[m.group(2)], t)

def _percent(t):
    return re.sub(r"(\d)\s?(%|đ(?!\w))", lambda m: m.group(1) + UNITS[m.group(2)], t)

def _time(t):           # 7h30 -> 7 giờ 30 ; 10:30 -> 10 giờ 30
    t = re.sub(r"\b(\d{1,2})h(\d{2})\b", r"\1 giờ \2", t)
    t = re.sub(r"\b(\d{1,2})h\b", r"\1 giờ", t)
    return re.sub(r"(?<![\d:])([01]?\d|2[0-3]):([0-5]\d)(?![\d:])", r"\1 giờ \2", t)

def _money(t):
    t = re.sub(r"\$\s?(\d[\d.,]*)", r"\1 đô la", t)
    t = re.sub(r"€\s?(\d[\d.,]*)", r"\1 ơ rô", t)
    return t.replace("$", " đô la ").replace("€", " ơ rô ")

def _symbols(t):
    t = t.replace("&", " và ").replace("=", " bằng ")
    return re.sub(r"(?<=\d)\s*\+\s*(?=\d)", " cộng ", t)

def _emoji(t):
    return CTRL.sub(" ", EMOJI.sub(" ", t))

def _url(t):
    t = re.sub(r"https?://\S+|www\.\S+", " đường dẫn ", t)
    return re.sub(r"\b[\w.+-]+@[\w-]+(?:\.[\w-]+)+\b", " địa chỉ thư điện tử ", t)

def _junk(t):           # chuỗi ký hiệu lặp: +-\\\, ----, ====, ****, ~~~~ ... -> khoảng trắng
    return re.sub(r"[\-–—=_*#~+\\|<>^]{2,}", " ", t)

# (khoá, nhãn, mặc định bật, hàm, ví dụ). Thứ tự = thứ tự chạy.
BUILTINS = [
    ("emoji",     "Bỏ emoji và ký tự điều khiển",      True,  _emoji,     "😀 → (bỏ)"),
    ("junk",      "Bỏ chuỗi ký hiệu lặp (--- === +-\\\\)", True, _junk,    "---- → (bỏ)"),
    ("abbr",      "Viết tắt (TP.HCM, UBND, THPT…)",     True,  _abbr,      "UBND → Ủy ban nhân dân"),
    ("date",      "Ngày tháng dd/mm/yyyy",              True,  _date,      "3/2/2024 → ngày 3 tháng 2 năm 2024"),
    ("ratio",     "Tỷ số a/b → a trên b",               True,  _ratio,     "500/500 → 500 trên 500"),
    ("thousands", "Số có dấu chấm ngăn nghìn",          True,  _thousands, "1.500.000 → 1500000"),
    ("decimal",   "Số thập phân dấu phẩy",              True,  _decimal,   "3,5 → 3 phẩy 5"),
    ("time",      "Giờ (7h30, 10:30)",                  True,  _time,      "7h30 → 7 giờ 30"),
    ("units",     "Đơn vị (kg, km, cm…)",               True,  _units,     "5kg → 5 ki lô gam"),
    ("percent",   "Phần trăm, đồng (% đ)",              True,  _percent,   "10% → 10 phần trăm"),
    ("money",     "Tiền $ €",                           True,  _money,     "$50 → 50 đô la"),
    ("symbols",   "Ký hiệu & = và 1+2",                 True,  _symbols,   "A & B → A và B"),
    ("url",       "Đường dẫn, email → đọc gọn",         False, _url,       "https://… → đường dẫn"),
]
BUILTIN_KEYS = [b[0] for b in BUILTINS]


def default_config():
    return {"version": 1, "type": "tu-dien", "skipSymbols": True,
            "builtins": {b[0]: b[2] for b in BUILTINS}, "rules": []}


def validate_rule(r):
    """-> (rule sạch, lỗi). lỗi = '' nếu ổn."""
    if not isinstance(r, dict): return None, "mục không phải đối tượng"
    find, rep = r.get("find"), r.get("replace", "")
    if not isinstance(find, str) or not find: return None, "thiếu 'find'"
    if not isinstance(rep, str): return None, "'replace' phải là chuỗi"
    if len(find) > 200 or len(rep) > 200: return None, "dài quá 200 ký tự"
    clean = {"find": find, "replace": rep, "regex": bool(r.get("regex")), "case": bool(r.get("case")),
             "whole": bool(r.get("whole")), "on": r.get("on", True) is not False, "note": str(r.get("note", ""))[:200]}
    try: _compile(clean)
    except re.error as e: return None, f"regex sai: {e}"
    return clean, ""


def _compile(r):
    pat = r["find"] if r["regex"] else re.escape(r["find"])
    if r["whole"]: pat = r"(?<!\w)(?:" + pat + r")(?!\w)"
    cp = re.compile(pat, 0 if r["case"] else re.IGNORECASE)
    if r["regex"]:
        cp.sub(r["replace"], "")             # bắt lỗi tham chiếu nhóm sai (\9 không có)
        return cp, r["replace"]
    rep = r["replace"]
    return cp, (lambda m, rep=rep: rep)


_LOCK = threading.Lock()
_CACHE = {"mtime": None, "cfg": None, "compiled": []}


def load_config():
    """Đọc data/rules.json (có nhớ tạm theo thời gian sửa file). Thiếu/hỏng file → mặc định."""
    with _LOCK:
        try: mt = RULES_FILE.stat().st_mtime_ns
        except OSError: mt = None
        if _CACHE["cfg"] is not None and _CACHE["mtime"] == mt: return _CACHE["cfg"]
        cfg = default_config()
        if mt is not None:
            try:
                d = json.loads(RULES_FILE.read_text(encoding="utf-8"))
                cfg["skipSymbols"] = d.get("skipSymbols", True) is not False
                for k, v in (d.get("builtins") or {}).items():
                    if k in cfg["builtins"]: cfg["builtins"][k] = bool(v)
                cfg["rules"] = [c for c in (validate_rule(x)[0] for x in d.get("rules", [])) if c]
            except Exception:
                cfg = default_config()
        comp = []
        for r in cfg["rules"]:
            if r["on"]:
                try: comp.append(_compile(r))
                except re.error: pass
        _CACHE.update(mtime=mt, cfg=cfg, compiled=comp)
        return cfg


def save_config(d):
    """d: {skipSymbols, builtins{key:bool}, rules[...]}. Trả (cfg, lỗi). Có mục sai → không lưu gì."""
    errs = []; rules = []
    for i, x in enumerate(d.get("rules") or []):
        c, e = validate_rule(x)
        if e: errs.append(f"Luật #{i + 1}: {e}")
        else: rules.append(c)
    if errs: return None, errs
    cfg = default_config()
    cfg["skipSymbols"] = d.get("skipSymbols", True) is not False
    for k, v in (d.get("builtins") or {}).items():
        if k in cfg["builtins"]: cfg["builtins"][k] = bool(v)
    cfg["rules"] = rules
    DATA.mkdir(exist_ok=True)
    tmp = RULES_FILE.with_suffix(".tmp"); tmp.write_text(json.dumps(cfg, ensure_ascii=False, indent=2), encoding="utf-8")
    tmp.replace(RULES_FILE)
    return load_config(), []


def builtin_info(cfg=None):
    cfg = cfg or load_config()
    return [{"key": k, "label": lb, "on": cfg["builtins"][k], "example": ex} for k, lb, _, _, ex in BUILTINS]


def normalize(t: str) -> str:
    cfg = load_config()
    for cp, rep in _CACHE["compiled"]:
        t = cp.sub(rep, t)
    for k, _, _, fn, _ in BUILTINS:
        if cfg["builtins"].get(k): t = fn(t)
    return re.sub(r"\s+", " ", t).strip()


def is_skippable(spoken: str) -> bool:
    """Bản đọc không có chữ/số nào (vd '+-\\\\\\', '***', '...') thì không đọc được → bỏ qua."""
    return load_config()["skipSymbols"] and not any(c.isalnum() for c in spoken)


def prepare(texts):
    """-> [{spoken, skip}] cho từng đoạn văn bản."""
    out = []
    for t in texts:
        s = normalize(t)
        out.append({"spoken": s, "skip": is_skippable(s)})
    return out
