"""Doc Viet - app doc text tieng Viet (local). Chay: py server.py"""
import asyncio, hashlib, json, random, re, sys, threading, time, webbrowser
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlparse, parse_qs
sys.path.insert(0, str(Path(__file__).parent))
import deps; deps.ensure()          # tự cài thư viện còn thiếu
import edge_tts

ROOT = Path(__file__).parent
CACHE = ROOT / "cache"; CACHE.mkdir(exist_ok=True)
PORT = 8765
VOICES = {"vi-VN-HoaiMyNeural": "Hoài My (nữ)", "vi-VN-NamMinhNeural": "Nam Minh (nam)"}

ABBR = {"TP.HCM": "Thành phố Hồ Chí Minh", "TP.": "Thành phố ", "UBND": "Ủy ban nhân dân",
        "THPT": "trung học phổ thông", "THCS": "trung học cơ sở", "VND": "đồng", "VNĐ": "đồng"}
UNITS = {"kg": "ki lô gam", "km": "ki lô mét", "cm": "xăng ti mét", "mm": "mi li mét",
         "m": "mét", "g": "gam", "ml": "mi li lít", "l": "lít", "%": " phần trăm", "đ": " đồng"}

def normalize(t: str) -> str:
    for k, v in ABBR.items(): t = t.replace(k, v)
    t = re.sub(r"(\d{1,2})/(\d{1,2})/(\d{4})", r"ngày \1 tháng \2 năm \3", t)
    t = re.sub(r"(\d{1,3}(?:\.\d{3})+)", lambda m: m.group(1).replace(".", ""), t)  # 1.500.000 -> 1500000
    t = re.sub(r"(\d)\s?(kg|km|cm|mm|ml|g|m|l)\b", lambda m: m.group(1) + " " + UNITS[m.group(2)], t)
    t = re.sub(r"(\d)\s?(%|đ)", lambda m: m.group(1) + UNITS[m.group(2)], t)
    return re.sub(r"\s+", " ", t).strip()

# Sắc thái giọng: (nhãn, cao độ, hệ số tốc độ). Chỉ đổi cao thấp/nhanh chậm, không đổi vùng miền.
TONES = {"goc": ("Gốc", "+0Hz", 1.0), "tram": ("Trầm", "-15Hz", 1.0), "ratram": ("Rất trầm", "-30Hz", 1.0),
         "cao": ("Cao", "+15Hz", 1.0), "ratcao": ("Rất cao", "+30Hz", 1.0), "am": ("Ấm áp (trầm, chậm hơn)", "-10Hz", 0.9)}

def tone_params(tone, speed=1.0):
    """-> (rate, pitch) cho edge-tts; speed là tốc độ người dùng, nhân với hệ số của sắc thái."""
    _, pitch, mul = TONES.get(tone, TONES["goc"])
    return rate_str(min(2.0, max(0.5, speed * mul))), pitch

# edge-tts tự thử lại bên trong (mặc định 2 lần, mỗi lần treo ~10 s) → một đoạn lỗi có thể kẹt >40 s.
# Tắt thử lại nội bộ, đặt timeout ngắn và tự thử lại nhanh ở get_audio; tối đa EDGE_SLOTS yêu cầu cùng lúc tới dịch vụ.
EDGE_SLOTS = threading.BoundedSemaphore(8)
_LOCKS, _LOCKS_G = {}, threading.Lock()
TRIES = 4

async def synth(text, voice, path, rate="+0%", pitch="+0Hz"):
    await edge_tts.Communicate(normalize(text), voice, rate=rate, pitch=pitch,
                               connect_timeout=8, receive_timeout=25, max_retries=0).save(str(path))

def get_audio(text, voice, rate="+0%", pitch="+0Hz", raw=False):
    key = hashlib.sha1((f"{voice}|{text}" if rate == "+0%" and pitch == "+0Hz" else f"{voice}|{rate}|{pitch}|{text}").encode()).hexdigest()
    p = CACHE / f"{key}.mp3"
    if not p.exists():
        with _LOCKS_G: lk = _LOCKS.setdefault(key, threading.Lock())
        with lk:                                       # cùng một đoạn chỉ gọi dịch vụ một lần; yêu cầu trùng chờ rồi dùng kết quả
            if not p.exists():
                tmp = p.with_suffix(f".{threading.get_ident()}.tmp")
                for attempt in range(TRIES):
                    try:
                        with EDGE_SLOTS: asyncio.run(synth(text, voice, tmp, rate, pitch))
                        break
                    except Exception:
                        if attempt == TRIES - 1: raise
                        time.sleep(0.5 * (attempt + 1) + random.random() * 0.5)   # thử lại nhanh, có xáo trộn nhẹ
                tmp.replace(p)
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
def run_export(jid, segs, speed, maxc=None, workers=None):
    """segs: [(text, voice, tone), ...] theo đúng thứ tự đọc; mỗi đoạn có giọng/sắc thái riêng."""
    from concurrent.futures import ThreadPoolExecutor
    job = JOBS[jid]; tasks = []
    for text, voice, tone in segs:
        rate, pitch = tone_params(tone, speed)
        for c in split_chunks(text, maxc or EXPORT_MAXC): tasks.append((c, voice, rate, pitch))
    job["total"] = len(tasks)
    def one(t):
        b = get_audio(*t); job["done"] += 1; return b
    try:
        with ThreadPoolExecutor(workers or EXPORT_WORKERS) as ex: data = b"".join(ex.map(one, tasks))
        out = ROOT / "output"; out.mkdir(exist_ok=True)       # bản sao trên đĩa, luôn lấy được kể cả khi trình duyệt lưu lỗi
        path = out / f"docviet_{jid}_{speed}x.mp3"; path.write_bytes(data)
        job["path"] = str(path); job["data"] = data
    except Exception as e:
        job["err"] = str(e)

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        if urlparse(self.path).path != "/api/export/start":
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
        import threading, uuid
        jid = uuid.uuid4().hex[:12]; JOBS[jid] = {"done": 0, "total": 0, "data": None, "err": None}
        threading.Thread(target=run_export, args=(jid, segs, speed), daemon=True).start()
        self.send(200, json.dumps({"id": jid}).encode(), "application/json")
    def send(self, code, body, ctype):
        self.send_response(code); self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_GET(self):
        u = urlparse(self.path)
        if u.path == "/":
            return self.send(200, (ROOT / "static/index.html").read_bytes(), "text/html; charset=utf-8")
        if u.path == "/api/voices":
            return self.send(200, json.dumps(VOICES).encode(), "application/json")
        if u.path == "/api/tones":
            return self.send(200, json.dumps({k: v[0] for k, v in TONES.items()}).encode(), "application/json")
        if u.path == "/api/tts":
            q = parse_qs(u.query); text = q.get("text", [""])[0].strip()
            voice = q.get("voice", ["vi-VN-HoaiMyNeural"])[0]
            tone = q.get("tone", ["goc"])[0]; raw = q.get("raw", ["0"])[0] == "1"
            if not text or voice not in VOICES or tone not in TONES: return self.send(400, b"bad request", "text/plain")
            try: return self.send(200, get_audio(text, voice, *tone_params(tone), raw=raw), "audio/mpeg")
            except Exception as e: return self.send(502, str(e).encode(), "text/plain")
        if u.path in ("/api/export/status", "/api/export/file"):
            job = JOBS.get(parse_qs(u.query).get("id", [""])[0])
            if not job: return self.send(404, b"no job", "text/plain")
            if u.path.endswith("status"):
                return self.send(200, json.dumps({"done": job["done"], "total": job["total"],
                                                  "ready": job["data"] is not None, "err": job["err"], "path": job.get("path")}).encode(), "application/json")
            if job["data"] is None: return self.send(409, b"not ready", "text/plain")
            return self.send(200, job["data"], "audio/mpeg")
        self.send(404, b"not found", "text/plain")

if __name__ == "__main__":
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), H)
    print(f"Doc Viet chay tai http://127.0.0.1:{PORT}  (Ctrl+C de thoat)")
    if "--no-open" not in sys.argv: webbrowser.open(f"http://127.0.0.1:{PORT}")
    try: srv.serve_forever()
    except KeyboardInterrupt: pass
