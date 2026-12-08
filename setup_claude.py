"""Cài Đọc Việt vào Claude trên máy này (chạy một lần sau khi chuyển máy, hoặc sau khi đổi thư mục dự án).

  py setup_claude.py              # cài skill + đăng ký MCP server cho Claude Desktop
  py setup_claude.py --no-mcp     # chỉ cài skill
  py setup_claude.py --no-skill   # chỉ đăng ký MCP server

Skill: ghi vào ~/.claude/skills/doc-viet/SKILL.md (thay đường dẫn dự án cho đúng máy này).
MCP:   thêm mục "doc-viet" vào claude_desktop_config.json (có sao lưu .bak-docviet). Sau đó thoát hẳn Claude Desktop rồi mở lại.
"""
import json, os, shutil, sys
from pathlib import Path

for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

HERE = Path(__file__).resolve().parent


def install_skill():
    tpl = HERE / "skill" / "doc-viet" / "SKILL.md"
    if not tpl.exists():
        print("! Không thấy skill/doc-viet/SKILL.md — bỏ qua skill."); return
    dst_dir = Path.home() / ".claude" / "skills" / "doc-viet"
    dst_dir.mkdir(parents=True, exist_ok=True)
    dst = dst_dir / "SKILL.md"
    if dst.exists() and not (dst_dir / "SKILL.md.bak").exists():
        shutil.copy2(dst, dst_dir / "SKILL.md.bak")
    dst.write_text(tpl.read_text(encoding="utf-8").replace("{{VITTS}}", str(HERE)), encoding="utf-8")
    print(f"✓ Đã cài skill: {dst}")


def register_mcp():
    appdata = os.environ.get("APPDATA")
    if not appdata:
        print("! Không có %APPDATA% (không phải Windows?) — bỏ qua MCP. Tự thêm vào cấu hình Claude Desktop:")
        print(json.dumps({"mcpServers": {"doc-viet": {"command": sys.executable, "args": [str(HERE / 'mcp_server.py')]}}}, indent=2))
        return
    cfg_dir = Path(appdata) / "Claude"
    if not cfg_dir.exists():
        print(f"! Chưa thấy thư mục {cfg_dir} — Claude Desktop đã cài và mở lần nào chưa? Bỏ qua MCP (chạy lại sau khi cài Claude Desktop).")
        return
    cfg = cfg_dir / "claude_desktop_config.json"
    data = {}
    if cfg.exists():
        raw = cfg.read_text(encoding="utf-8-sig")
        try:
            data = json.loads(raw) if raw.strip() else {}
        except json.JSONDecodeError as e:
            print(f"! {cfg} không phải JSON hợp lệ ({e}) — không sửa. Hãy sửa tay rồi chạy lại."); return
        bak = cfg.with_name(cfg.name + ".bak-docviet")
        if not bak.exists():
            shutil.copy2(cfg, bak)
    data.setdefault("mcpServers", {})["doc-viet"] = {"command": sys.executable, "args": [str(HERE / "mcp_server.py")]}
    cfg.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"✓ Đã đăng ký MCP server 'doc-viet' trong {cfg}")
    print("  → Thoát HẲN Claude Desktop (chuột phải biểu tượng khay → Quit) rồi mở lại.")


if __name__ == "__main__":
    args = set(sys.argv[1:])
    if "--no-skill" not in args: install_skill()
    if "--no-mcp" not in args: register_mcp()
    print("Xong.")
