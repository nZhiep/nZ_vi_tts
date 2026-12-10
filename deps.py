"""Tự động cài các thư viện Python còn thiếu (cần internet lần đầu).

Dùng: `import deps; deps.ensure()` ở đầu chương trình, trước khi import các thư viện đó.
Mọi thông báo ghi ra stderr vì stdout của MCP server là kênh giao thức.
"""
import importlib, importlib.util, subprocess, sys

for _s in (sys.stdout, sys.stderr):          # console Windows mặc định không in được tiếng Việt
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

# tên module khi import -> tên gói trên PyPI
CORE = {"edge_tts": "edge-tts", "miniaudio": "miniaudio", "lameenc": "lameenc"}
MCP = {"mcp": "mcp"}


def missing(mods):
    return [pkg for mod, pkg in mods.items() if importlib.util.find_spec(mod) is None]


def ensure(mods=None, quiet=False):
    if getattr(sys, "frozen", False): return     # bản .exe đã đóng gói sẵn thư viện, không pip install
    mods = mods or CORE
    need = missing(mods)
    if not need:
        return
    print(f"[Đọc Việt] Thiếu thư viện: {', '.join(need)} — đang tự cài (cần internet)...", file=sys.stderr, flush=True)
    cmd = [sys.executable, "-m", "pip", "install", "--disable-pip-version-check", *(["-q"] if quiet else []), *need]
    try:
        subprocess.run(cmd, stdout=sys.stderr, stderr=sys.stderr, check=False)
    except OSError as e:
        print(f"[Đọc Việt] Không chạy được pip: {e}", file=sys.stderr)
    importlib.invalidate_caches()
    still = missing(mods)
    if still:
        raise SystemExit(
            f"[Đọc Việt] Chưa cài được: {', '.join(still)}.\n"
            f"Thử chạy tay:  \"{sys.executable}\" -m pip install {' '.join(still)}\n"
            "(kiểm tra kết nối internet, hoặc Python phải từ 3.10 trở lên)")
    print("[Đọc Việt] Đã cài xong thư viện còn thiếu.", file=sys.stderr, flush=True)


if __name__ == "__main__":      # py deps.py [mcp]  → kiểm tra/cài thủ công
    ensure({**CORE, **(MCP if "mcp" in sys.argv[1:] else {})})
    print("Đủ thư viện.")
