"""Doc Viet CLI - doc text tieng Viet thanh mp3, hoac mo app.
  py cli.py read bai.txt -o bai.mp3 --speed 1.3 --voice nam [--play]
  py cli.py read - < bai.txt            (doc stdin)
  py cli.py say "Xin chao" --play
  py cli.py app                          (mo app web local)
  py cli.py voices
"""
import argparse, re, sys, os, time, tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
sys.path.insert(0, str(Path(__file__).parent))
from server import get_audio, VOICES, TONES, split_chunks, tone_params
for _s in (sys.stdout, sys.stderr): _s.reconfigure(encoding='utf-8')

ALIAS = {"nu": "vi-VN-HoaiMyNeural", "hoaimy": "vi-VN-HoaiMyNeural", "nam": "vi-VN-NamMinhNeural", "namminh": "vi-VN-NamMinhNeural"}

def synth_text(text, voice, speed, workers, tone='goc'):
    rate, pitch = tone_params(tone, speed)
    chunks = split_chunks(text)
    if not chunks: sys.exit("Khong co van ban de doc.")
    t0 = time.time(); done = [0]
    def one(c):
        b = get_audio(c, voice, rate, pitch); done[0] += 1
        print(f"\r  {done[0]}/{len(chunks)} doan", end="", file=sys.stderr, flush=True); return b
    with ThreadPoolExecutor(workers) as ex: parts = list(ex.map(one, chunks))
    print(f"\r  xong {len(chunks)} doan trong {time.time()-t0:.0f}s", file=sys.stderr)
    return b"".join(parts)          # noi cac file mp3 lien tiep van phat duoc

def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for name in ("read", "say"):
        p = sub.add_parser(name); p.add_argument("src", help="duong dan file .txt/.md (hoac - cho stdin) / cau van ban")
        p.add_argument("-o", "--out"); p.add_argument("--voice", default="nu"); p.add_argument("--tone", default="goc", help="sac thai: "+", ".join(TONES)); p.add_argument("--speed", type=float, default=1.0, help="0.5-2.0 (mac dinh 1.0)")
        p.add_argument("--workers", type=int, default=6); p.add_argument("--play", action="store_true", help="mo file mp3 bang trinh phat mac dinh")
    sub.add_parser("app"); sub.add_parser("voices")
    a = ap.parse_args()
    if a.cmd == "voices":
        for k, v in VOICES.items(): print(k, "-", v)
        return
    if a.cmd == "app":
        import server; sys.argv = ["server.py"]; srv = server.ThreadingHTTPServer(("127.0.0.1", server.PORT), server.H)
        import webbrowser; print(f"App: http://127.0.0.1:{server.PORT} (Ctrl+C de thoat)"); webbrowser.open(f"http://127.0.0.1:{server.PORT}")
        try: srv.serve_forever()
        except KeyboardInterrupt: pass
        return
    voice = ALIAS.get(a.voice.lower(), a.voice)
    if voice not in VOICES: sys.exit(f"Giong khong hop le: {a.voice}. Dung: nu, nam")
    if not 0.5 <= a.speed <= 2.0: sys.exit("--speed phai trong khoang 0.5-2.0")
    if a.cmd == "say": text = a.src
    elif a.src == "-": text = sys.stdin.buffer.read().decode("utf-8")
    else: text = Path(a.src).read_text(encoding="utf-8")
    if a.tone not in TONES: sys.exit(f"--tone khong hop le. Dung: {', '.join(TONES)}")
    data = synth_text(text, voice, a.speed, a.workers, a.tone)
    out = Path(a.out) if a.out else Path(tempfile.gettempdir()) / f"docviet_{int(time.time())}.mp3"
    out.write_bytes(data); print(out.resolve())
    if a.play: os.startfile(out)

if __name__ == "__main__": main()
