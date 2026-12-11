"""Doc Viet - app doc text tieng Viet (local). Chay: py server.py"""
import asyncio, collections, hashlib, json, os, random, re, sys, threading, time, webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs
sys.path.insert(0, str(Path(__file__).parent))
import deps; deps.ensure()          # tự cài thư viện còn thiếu
import edge_tts

FROZEN = getattr(sys, "frozen", False)                 # chạy từ DocViet.exe (PyInstaller)
ROOT = (Path(os.environ.get("APPDATA", Path.home())) / "nZ VN Speker") if FROZEN else Path(__file__).parent   # nơi ghi dữ liệu: cache/, data/, output/ (bản cài đặt: %APPDATA%\nZ VN Speker — gỡ app không mất)
if FROZEN: ROOT.mkdir(parents=True, exist_ok=True)
RES = Path(getattr(sys, "_MEIPASS", ROOT))             # tài nguyên đóng gói: static/
CACHE = ROOT / "cache"; CACHE.mkdir(exist_ok=True)
SETTINGS_FILE = ROOT / "data" / "settings.json"
PORT = 8765
VOICES = {"vi-VN-HoaiMyNeural": "Hoài My (nữ)", "vi-VN-NamMinhNeural": "Nam Minh (nam)"}

# Chuẩn hóa văn bản (luật của người dùng + bộ dựng sẵn + câu chỉ có ký hiệu): xem textnorm.py, docs/DINH-DANG-TU-DIEN.md
import textnorm
from textnorm import normalize, is_skippable

# Sắc thái giọng: (nhãn, cao độ, hệ số tốc độ). Chỉ đổi cao thấp/nhanh chậm, không đổi vùng miền.
TONES = {"goc": ("Gốc", "+0Hz", 1.0), "tram": ("Trầm", "-15Hz", 1.0), "ratram": ("Rất trầm", "-30Hz", 1.0),
         "cao": ("Cao", "+15Hz", 1.0), "ratcao": ("Rất cao", "+30Hz", 1.0), "am": ("Ấm áp (trầm, chậm hơn)", "-10Hz", 0.9)}

def tone_params(tone, speed=1.0):
    """-> (rate, pitch) cho edge-tts; speed là tốc độ người dùng, nhân với hệ số của sắc thái."""
    _, pitch, mul = TONES.get(tone, TONES["goc"])
    return rate_str(min(2.0, max(0.5, speed * mul))), pitch

# ---- Gọi edge-tts ----
# Đo thực tế (12/2026): giọng tiếng Việt của edge-tts chỉ thành công ~10-20% mỗi lần thử, lỗi báo về nhanh (~3 s) nên
# mỗi đoạn gửi vài lần thử SONG SONG và lấy cái về trước (hedging); tổng số kết nối được giới hạn (EDGE_CONN).
# Khi dịch vụ ổn (>=70% lần thử gần đây thành công) thì chỉ gửi 1 lần thử/đoạn để khỏi lãng phí.
# Gửi thưa/rải đều không cải thiện tỉ lệ lỗi (đã đo) nên không làm. edge-tts tự thử lại nội bộ bị tắt (max_retries=0).
EDGE_CONN = 8                 # tối đa kết nối đồng thời tới dịch vụ (cả server)
HEDGE = 3                     # số lần thử song song mỗi đoạn khi dịch vụ hay lỗi
ROUNDS = 4                    # số vòng thử cho mỗi đoạn trước khi báo lỗi
_LOCKS, _LOCKS_G = {}, threading.Lock()
_RECENT = collections.deque(maxlen=20)       # kết quả các lần thử gần nhất
_LOOP = asyncio.new_event_loop()
threading.Thread(target=_LOOP.run_forever, daemon=True, name="edge-loop").start()
_SEM = None

def _sem():
    global _SEM
    if _SEM is None: _SEM = asyncio.Semaphore(EDGE_CONN)
    return _SEM

async def _attempt(text, voice, path, rate, pitch):
    async with _sem():
        try:
            await edge_tts.Communicate(text, voice, rate=rate, pitch=pitch,
                                       connect_timeout=8, receive_timeout=25, max_retries=0).save(str(path))
        except asyncio.CancelledError: raise
        except Exception:
            _RECENT.append(False); raise
        _RECENT.append(True)

def _width():
    r = list(_RECENT)
    if len(r) < 4: return 2
    return 1 if sum(r) / len(r) >= 0.7 else HEDGE

async def synth_hedged(text, voice, out, rate="+0%", pitch="+0Hz"):
    last = None
    for r in range(ROUNDS):
        paths = [out.with_suffix(f".{r}{j}.tmp") for j in range(_width())]
        tasks = [asyncio.create_task(_attempt(text, voice, pth, rate, pitch)) for pth in paths]
        winner = None
        try:
            pending = set(tasks)
            while pending and winner is None:
                done, pending = await asyncio.wait(pending, return_when=asyncio.FIRST_COMPLETED)
                for d in done:
                    if d.exception() is None: winner = paths[tasks.index(d)]; break
                    last = d.exception()
        finally:
            for t in tasks:
                if not t.done(): t.cancel()
            await asyncio.gather(*tasks, return_exceptions=True)
        if winner is not None:
            winner.replace(out)
            for pth in paths: pth.unlink(missing_ok=True)
            return
        for pth in paths: pth.unlink(missing_ok=True)
        await asyncio.sleep(0.3)
    raise last or RuntimeError("edge-tts không trả về âm thanh")

def _key(text, voice, rate, pitch):
    """Khóa cache của MỘT đoạn (text đã chuẩn hóa). Giọng gốc tốc độ 1x giữ khóa cũ để không mất cache đã có."""
    return hashlib.sha1((f"{voice}|{text}" if rate == "+0%" and pitch == "+0Hz" else f"{voice}|{rate}|{pitch}|{text}").encode()).hexdigest()

def cache_has(text, voice, rate="+0%", pitch="+0Hz"):
    """Đoạn này đã có sẵn trong cache (hoặc là đoạn rỗng/ký hiệu không cần tải)?"""
    text = normalize(text)
    if not text or is_skippable(text): return True
    return (CACHE / f"{_key(text, voice, rate, pitch)}.mp3").exists()

def get_audio(text, voice, rate="+0%", pitch="+0Hz", raw=False):
    # Chuẩn hóa TRƯỚC khi băm khóa cache: đổi luật thay thế thì ra khóa mới (không phát lại audio cũ);
    # văn bản chuẩn hóa không đổi thì khóa giữ nguyên như trước. Đoạn chỉ có ký hiệu → rỗng (không gọi dịch vụ).
    text = normalize(text)
    if not text or is_skippable(text): return b""
    key = _key(text, voice, rate, pitch)
    p = CACHE / f"{key}.mp3"
    if not p.exists():
        with _LOCKS_G: lk = _LOCKS.setdefault(key, threading.Lock())
        with lk:                                       # cùng một đoạn chỉ gọi dịch vụ một lần; yêu cầu trùng chờ rồi dùng kết quả
            if not p.exists():
                asyncio.run_coroutine_threadsafe(synth_hedged(text, voice, p, rate, pitch), _LOOP).result()
        with _LOCKS_G: _LOCKS.pop(key, None)
    data = p.read_bytes()
    if raw: return data
    pp = p.with_suffix(".t.mp3")                      # bản đã cắt lặng, lưu cạnh bản gốc
    if not pp.exists():
        t = trim_silence(data); tmp = pp.with_suffix(f".{threading.get_ident()}.tmp"); tmp.write_bytes(t); tmp.replace(pp)
    return pp.read_bytes()

# ---- Cắt khoảng lặng thật: giải mã → đo biên độ → bỏ lặng đầu/cuối, rút ngắn quãng nghỉ giữa câu → mã hoá lại ----
# Mỗi đoạn edge-tts thường có ~0.2-0.4s lặng đầu và ~0.8-1.4s lặng cuối (nhiễu rất nhỏ), nên đổi đoạn/giọng bị ngắt nhịp.
TRIM_THRESHOLD = 400                     # biên độ (int16) coi là có tiếng; ~ -38 dB
LEAD_KEEP, TAIL_KEEP, MID_KEEP = 0.06, 0.15, 0.28   # giây giữ lại: trước tiếng đầu / sau tiếng cuối / quãng nghỉ giữa câu tối đa

def trim_silence(data: bytes) -> bytes:
    try:
        import miniaudio, lameenc
        from array import array
        dec = miniaudio.decode(data, output_format=miniaudio.SampleFormat.SIGNED16, nchannels=1, sample_rate=24000)
        pcm = dec.samples; B = 240                      # khối 10 ms
        nb = (len(pcm) + B - 1) // B
        act = []
        for k in range(nb):
            blk = pcm[k * B:(k + 1) * B]
            act.append(max(blk) > TRIM_THRESHOLD or -min(blk) > TRIM_THRESHOLD)
        if not any(act): return data
        first = act.index(True); last = nb - 1 - act[::-1].index(True)
        lead, tail, mid = round(LEAD_KEEP * 100), round(TAIL_KEEP * 100), round(MID_KEEP * 100)
        k0, k1 = max(0, first - lead), min(nb - 1, last + tail)
        out = array("h"); k = k0
        while k <= k1:
            if act[k]:
                out.extend(pcm[k * B:(k + 1) * B]); k += 1; continue
            j = k
            while j <= k1 and not act[j]: j += 1
            run = j - k
            if first < k and j <= last and run > mid:     # quãng nghỉ giữa câu quá dài → giữ đầu và cuối, có làm mờ để không bị lách tách
                h1 = mid // 2; h2 = mid - h1; F = 120
                a_ = array("h", pcm[k * B:(k + h1) * B]); b_ = array("h", pcm[(j - h2) * B:j * B])
                for x in range(F): a_[-1 - x] = a_[-1 - x] * x // F; b_[x] = b_[x] * x // F
                out.extend(a_); out.extend(b_)
            else:
                out.extend(pcm[k * B:j * B])
            k = j
        enc = lameenc.Encoder()
        enc.set_bit_rate(64); enc.set_in_sample_rate(24000); enc.set_out_sample_rate(24000)
        enc.set_channels(1); enc.set_quality(2)
        res = enc.encode(out.tobytes()) + enc.flush()
        return bytes(res) if res else data
    except Exception:
        return data                                   # lỗi giải mã/mã hoá → dùng bản gốc

def rate_str(speed: float) -> str:
    return f"{round((speed - 1) * 100):+d}%"

def split_chunks(text, maxc=240):
    sents = []
    for para in re.split(r"\n+", text):
        buf = ""
        for s in re.findall(r"[^.!?…]+(?:[.!?…]+[\"”')\]]*|$)", para):
            buf += s
            if len(buf.strip()) >= 12: sents.append(buf.strip()); buf = ""
        if buf.strip():
            if sents and len(buf.strip()) < 12: sents[-1] += " " + buf.strip()
            else: sents.append(buf.strip())
    chunks, cur = [], ""
    for s in sents:
        if cur and len(cur) + len(s) > maxc: chunks.append(cur); cur = s
        else: cur = (cur + " " + s).strip()
    if cur: chunks.append(cur)
    return chunks

# ---- Xuất mp3 theo tốc độ: chạy job nền, client hỏi tiến độ rồi tải file ----
JOBS = {}
EXPORT_MAXC, EXPORT_WORKERS = 500, 6     # xuất file không cần highlight → đoạn dài hơn, nhiều luồng hơn
EXPORT_PASSES = 12          # số lượt thử cho MỖI đoạn trước khi bỏ cuộc (mỗi lượt đã gồm vài lần thử song song ở get_audio)
def run_export(jid, segs, speed, maxc=None, workers=None, exact=False):
    """segs: [(text, voice, tone), ...] theo đúng thứ tự đọc; mỗi đoạn có giọng/sắc thái riêng.
    exact=True (chỉ khi speed == 1.0): mỗi seg đã là MỘT đoạn y hệt đoạn client dùng để đọc → không cắt lại, nên đoạn nào đã tải
    để đọc thì trúng cache (không gọi dịch vụ), chỉ tải phần còn thiếu. Khác 1x → cắt lại ~500 ký tự và tạo theo tốc độ mới.
    Dịch vụ edge-tts hay lỗi → mỗi đoạn được thử lại nhiều lượt (nghỉ tăng dần) thay vì làm hỏng cả công việc;
    đoạn nào xong đã nằm trong cache nên tạo lại sẽ chạy tiếp từ chỗ dở."""
    from concurrent.futures import ThreadPoolExecutor
    job = JOBS[jid]; tasks = []
    for text, voice, tone in segs:
        rate, pitch = tone_params(tone, speed)
        for c in ([text] if exact else split_chunks(text, maxc or EXPORT_MAXC)): tasks.append((c, voice, rate, pitch))
    job["total"] = len(tasks)
    job["cached"] = sum(1 for t in tasks if cache_has(*t)) if exact else 0     # số đoạn dùng lại từ phần đã tải để đọc
    def one(t):
        last = None
        for k in range(EXPORT_PASSES):
            if job.get("cancel"): raise RuntimeError("Đã hủy")
            try:
                b = get_audio(*t); job["done"] += 1; return b
            except Exception as e:
                last = e; job["retries"] += 1; job["last_err"] = str(e)[:100]
                time.sleep(min(1.5 + 1.5 * k, 12))
        raise RuntimeError(f"Một đoạn không tải được sau {EXPORT_PASSES} lượt thử ({last}). Các đoạn đã xong được giữ lại — bấm Tạo mp3 để chạy tiếp.")
    try:
        with ThreadPoolExecutor(workers or EXPORT_WORKERS) as ex:
            futs = [ex.submit(one, t) for t in tasks]
            try: data = b"".join(f.result() for f in futs)
            except Exception:
                job["cancel"] = True                      # dừng các đoạn còn lại
                for f in futs: f.cancel()
                raise
        out = ROOT / "output"; out.mkdir(exist_ok=True)       # bản sao trên đĩa, luôn lấy được kể cả khi trình duyệt lưu lỗi
        path = out / f"docviet_{jid}_{speed}x.mp3"; path.write_bytes(data)
        job["path"] = str(path); job["data"] = data
    except Exception as e:
        job["err"] = str(e)

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def _json_body(self):
        return json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8"))
    def _jsend(self, obj, code=200):
        self.send(code, json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json")
    def do_POST(self):
        path = urlparse(self.path).path
        if path == "/api/prepare":            # {texts:[...]} -> [{spoken, skip}] (đã áp luật thay thế)
            try:
                texts = self._json_body()["texts"]
                if not isinstance(texts, list) or len(texts) > 20000 or not all(isinstance(t, str) for t in texts): raise ValueError
            except Exception: return self.send(400, b"bad request", "text/plain")
            return self._jsend(textnorm.prepare(texts))
        if path == "/api/rules":              # lưu từ điển: {skipSymbols, builtins{}, rules[]}
            try: d = self._json_body()
            except Exception: return self.send(400, b"bad request", "text/plain")
            cfg, errs = textnorm.save_config(d if isinstance(d, dict) else {})
            if errs: return self._jsend({"ok": False, "errors": errs}, 400)
            return self._jsend({"ok": True, "config": cfg, "builtins": textnorm.builtin_info(cfg)})
        if path == "/api/settings":           # cài đặt giao diện (giọng, tốc độ, tiền tố…) lưu ở data/settings.json
            try:
                d = self._json_body()
                if not isinstance(d, dict) or len(json.dumps(d)) > 400_000 or not all(isinstance(k, str) and isinstance(v, str) for k, v in d.items()): raise ValueError
            except Exception: return self.send(400, b"bad request", "text/plain")
            SETTINGS_FILE.parent.mkdir(exist_ok=True)
            tmp = SETTINGS_FILE.with_suffix(".tmp"); tmp.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8"); tmp.replace(SETTINGS_FILE)
            return self.send(200, b"ok", "text/plain")
        if path == "/api/shutdown":           # để bản app mới thay bản cũ; trình duyệt khác nguồn không gửi được header tùy biến này
            if self.headers.get("X-Docviet") != "1": return self.send(403, b"forbidden", "text/plain")
            self.send(200, b"bye", "text/plain")
            threading.Timer(0.3, lambda: os._exit(0)).start()
            return
        if path != "/api/export/start":
            return self.send(404, b"not found", "text/plain")
        try:
            d = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8"))
            speed = float(d["speed"])
            raw = d.get("segments") or [{"text": d["text"], "voice": d["voice"], "tone": d.get("tone", "goc")}]
            segs = [(str(x["text"]).strip(), x["voice"], x.get("tone", "goc")) for x in raw]
        except Exception:
            return self.send(400, b"bad request", "text/plain")
        segs = [x for x in segs if x[0]]
        if not segs or not 0.5 <= speed <= 2.0 or any(v not in VOICES or t not in TONES for _, v, t in segs):
            return self.send(400, b"bad params", "text/plain")
        import uuid                                       # (threading đã import ở đầu file; import lại trong hàm làm nó thành biến cục bộ → lỗi ở /api/shutdown)
        exact = bool(d.get("exact")) and speed == 1.0     # dùng lại đoạn đã tải để đọc: chỉ hợp lệ ở 1x
        jid = uuid.uuid4().hex[:12]; JOBS[jid] = {"done": 0, "total": 0, "cached": 0, "data": None, "err": None, "retries": 0, "last_err": "", "cancel": False}
        threading.Thread(target=run_export, args=(jid, segs, speed), kwargs={"exact": exact}, daemon=True).start()
        self.send(200, json.dumps({"id": jid}).encode(), "application/json")
    def send(self, code, body, ctype):
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/":
            from appinfo import VERSION
            return self.send(200, (RES / "static/index.html").read_text(encoding="utf-8").replace("{{VERSION}}", VERSION).encode("utf-8"), "text/html; charset=utf-8")
        if u.path == "/logo.png":
            return self.send(200, (RES / "static/logo.png").read_bytes(), "image/png")
        if u.path == "/api/voices":
            return self.send(200, json.dumps(VOICES).encode(), "application/json")
        if u.path == "/api/tones":
            return self.send(200, json.dumps({k: v[0] for k, v in TONES.items()}).encode(), "application/json")
        if u.path == "/api/settings":
            try: d = json.loads(SETTINGS_FILE.read_text(encoding="utf-8"))
            except Exception: d = {}
            return self._jsend(d if isinstance(d, dict) else {})
        if u.path == "/api/rules":
            cfg = textnorm.load_config()
            return self._jsend({"config": cfg, "builtins": textnorm.builtin_info(cfg)})
        if u.path == "/api/tts":
            q = parse_qs(u.query); text = q.get("text", [""])[0].strip()
            voice = q.get("voice", ["vi-VN-HoaiMyNeural"])[0]
            tone = q.get("tone", ["goc"])[0]; raw = q.get("raw", ["0"])[0] == "1"
            if not text or voice not in VOICES or tone not in TONES: return self.send(400, b"bad request", "text/plain")
            try: return self.send(200, get_audio(text, voice, *tone_params(tone), raw=raw), "audio/mpeg")
            except Exception as e: return self.send(502, str(e).encode(), "text/plain")
        if u.path == "/api/export/cancel":
            job = JOBS.get(parse_qs(u.query).get("id", [""])[0])
            if job: job["cancel"] = True
            return self.send(200, b"ok", "text/plain")
        if u.path in ("/api/export/status", "/api/export/file"):
            job = JOBS.get(parse_qs(u.query).get("id", [""])[0])
            if not job: return self.send(404, b"no job", "text/plain")
            if u.path.endswith("status"):
                return self.send(200, json.dumps({"done": job["done"], "total": job["total"], "cached": job.get("cached", 0),
                                                  "ready": job["data"] is not None, "err": job["err"], "path": job.get("path"),
                                                  "retries": job.get("retries", 0), "last_err": job.get("last_err", "")}).encode(), "application/json")
            if job["data"] is None: return self.send(409, b"not ready", "text/plain")
            return self.send(200, job["data"], "audio/mpeg")
        self.send(404, b"not found", "text/plain")

class Server(ThreadingHTTPServer):
    # Windows: SO_REUSEADDR cho phép HAI server cùng bind một cổng → bản cũ còn sót vẫn nhận yêu cầu. Tắt để bản thứ hai báo lỗi ngay.
    allow_reuse_address = False
    daemon_threads = True

def make_server(port=PORT):
    return Server(("127.0.0.1", port), H)

if __name__ == "__main__":
    srv = make_server()
    print(f"Doc Viet chay tai http://127.0.0.1:{PORT}  (Ctrl+C de thoat)")
    if "--no-open" not in sys.argv: webbrowser.open(f"http://127.0.0.1:{PORT}")
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
