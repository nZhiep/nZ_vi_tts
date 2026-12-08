"""MCP server cho Claude Desktop: đọc văn bản tiếng Việt (chạy local, dùng cli.py)."""
import subprocess, sys, tempfile, time, os
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
import deps; deps.ensure(deps.MCP, quiet=True)      # tự cài gói mcp nếu thiếu (log ra stderr)
from mcp.server.mcpserver import MCPServer

HERE = Path(__file__).parent
OUT = HERE / "output"; OUT.mkdir(exist_ok=True)
LOG = HERE / "mcp_server.log"
FLAGS = getattr(subprocess, "CREATE_NO_WINDOW", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)

mcp = MCPServer("doc-viet")

def spawn(args):
    # chạy nền, tách khỏi server MCP, không ghi gì ra stdout (stdout là kênh giao thức)
    log = open(LOG, "ab")
    cmd = [sys.executable, str(HERE / "cli.py"), *args]
    kw = dict(stdout=log, stderr=log, stdin=subprocess.DEVNULL, cwd=str(HERE))
    grp = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    try:   # tách khỏi job của tiến trình cha để không chết theo khi server MCP đóng
        return subprocess.Popen(cmd, creationflags=FLAGS | grp | 0x01000000, **kw)   # CREATE_BREAKAWAY_FROM_JOB
    except OSError:
        return subprocess.Popen(cmd, creationflags=FLAGS | grp, **kw)

@mcp.tool()
def doc_van_ban(text: str, speed: float = 1.0, voice: str = "nu", tone: str = "goc", play: bool = True) -> str:
    """Đọc to văn bản TIẾNG VIỆT bằng giọng nói trên máy người dùng và lưu thành file mp3.

    Dùng khi người dùng nhờ đọc, nghe, đọc to hoặc chuyển nội dung tiếng Việt thành audio.
    Chạy nền: gọi xong trả về ngay, file mp3 được tạo sau khoảng 10-40 giây (văn bản dài lâu hơn)
    rồi tự phát nếu play=True. Văn bản được gửi tới dịch vụ TTS của Microsoft.

    Args:
        text: nội dung tiếng Việt cần đọc (không giới hạn độ dài, tự chia đoạn).
        speed: tốc độ 0.5-2.0 (1.0 bình thường; "đọc nhanh" ~1.3, "đọc chậm" ~0.8).
        voice: "nu" (Hoài My, nữ) hoặc "nam" (Nam Minh).
        tone: sắc thái giọng: "goc", "tram", "ratram", "cao", "ratcao", "am" (ấm áp). Chỉ đổi cao độ/tốc độ nền, không đổi vùng miền.
        play: tự mở file bằng trình phát mặc định khi tạo xong.
    """
    if not text.strip():
        return "Không có văn bản để đọc."
    if not 0.5 <= speed <= 2.0:
        return "speed phải trong khoảng 0.5-2.0."
    if voice.lower() not in ("nu", "nam", "hoaimy", "namminh"):
        return 'voice phải là "nu" hoặc "nam".'
    if tone not in ("goc", "tram", "ratram", "cao", "ratcao", "am"):
        return 'tone phải là một trong: goc, tram, ratram, cao, ratcao, am.'
    stamp = time.strftime("%Y%m%d_%H%M%S")
    src = OUT / f"{stamp}.txt"; src.write_text(text, encoding="utf-8")
    mp3 = OUT / f"{stamp}.mp3"
    args = ["read", str(src), "-o", str(mp3), "--speed", str(speed), "--voice", voice, "--tone", tone]
    if play: args.append("--play")
    spawn(args)
    return (f"Đã bắt đầu tạo giọng đọc ({len(text)} ký tự, tốc độ {speed}x, giọng {voice}). "
            f"File sẽ có tại {mp3} sau vài chục giây{' và tự phát' if play else ''}. "
            f"Nếu không thấy file, xem log: {LOG}")

@mcp.tool()
def mo_app_doc() -> str:
    """Mở app Đọc Việt (trang web local http://127.0.0.1:8765) để dán văn bản, nghe liên tục,
    chỉnh tốc độ khi đang phát, có thanh tiến độ và tua. Dùng khi người dùng muốn nghe tương tác
    thay vì xuất file mp3."""
    import socket
    s = socket.socket(); s.settimeout(0.5)
    up = s.connect_ex(("127.0.0.1", 8765)) == 0; s.close()
    if up:
        os.startfile("http://127.0.0.1:8765")
        return "App đã chạy sẵn, đã mở lại trang http://127.0.0.1:8765."
    spawn(["app"])
    return "Đã khởi động app và mở trình duyệt tại http://127.0.0.1:8765 (đóng cửa sổ terminal/tiến trình python khi xong)."

if __name__ == "__main__":
    mcp.run()
