"""Đổi chất giọng một file âm thanh (mp3/wav) bằng vocoder WORLD. Miễn phí, chạy CPU.

  python voicechanger.py in.mp3 out.mp3 --preset nam
  python voicechanger.py in.mp3 out.mp3 --pitch -4 --formant 0.9 --breath 1.2 --range 1.1
  python voicechanger.py --list

Tham số:
  --pitch   dịch cao độ theo nửa cung (semitone). Âm: trầm hơn, dương: cao hơn.
  --formant tỉ lệ dịch formant ("kích thước cổ họng"). <1 giọng to/ồm hơn (nam, người lớn),
            >1 giọng nhỏ/mỏng hơn (nữ, trẻ em). 1.0 = giữ nguyên.
  --breath  độ hơi thở. 1.0 giữ nguyên, >1 thì thì thào/khàn hơi, <1 trong và "sạch" hơn.
  --range   độ lên xuống của giọng quanh mức trung bình. <1 đều đều, >1 nhấn nhá nhiều hơn.
Dấu thanh tiếng Việt nằm ở đường cong cao độ; tool giữ hình dạng đường cong nên vẫn nghe đúng dấu.
Tool KHÔNG đổi được giọng vùng miền (cách phát âm), chỉ đổi chất giọng.
"""
import argparse, sys, warnings
import numpy as np

warnings.filterwarnings("ignore")
for _s in (sys.stdout, sys.stderr):
    try: _s.reconfigure(encoding="utf-8", errors="replace")
    except Exception: pass

PRESETS = {
    "nam":      dict(pitch=-5.0, formant=0.86, breath=1.0, range=1.0),   # nữ -> giọng nam
    "nam-tram": dict(pitch=-7.0, formant=0.80, breath=1.0, range=0.9),
    "nu-tre":   dict(pitch=+2.5, formant=1.08, breath=1.0, range=1.1),
    "be-gai":   dict(pitch=+5.0, formant=1.20, breath=1.1, range=1.2),
    "nguoi-gia": dict(pitch=-2.0, formant=0.95, breath=1.5, range=0.8),
    "tham":     dict(pitch=-1.0, formant=1.0, breath=2.2, range=0.7),    # thì thầm / ấm
    "robot":    dict(pitch=0.0, formant=1.0, breath=0.3, range=0.0),     # đều đều
}


def load(path, sr=24000):
    import miniaudio
    d = miniaudio.decode_file(path, output_format=miniaudio.SampleFormat.SIGNED16, nchannels=1, sample_rate=sr)
    return np.asarray(d.samples, dtype=np.float64) / 32768.0, sr


def save(path, x, sr):
    pcm = (np.clip(x, -1, 1) * 32767).astype(np.int16)
    if path.lower().endswith(".wav"):
        import wave
        with wave.open(path, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes(pcm.tobytes())
    else:
        import lameenc
        e = lameenc.Encoder()
        e.set_bit_rate(96); e.set_in_sample_rate(sr); e.set_channels(1); e.set_quality(2)
        open(path, "wb").write(bytes(e.encode(pcm.tobytes()) + e.flush()))


def warp_envelope(sp, ratio):
    """Dịch formant: new[:, i] = sp[:, i / ratio] (nội suy tuyến tính theo trục tần số)."""
    if abs(ratio - 1.0) < 1e-3:
        return sp
    n = sp.shape[1]
    src = np.arange(n) / ratio
    src = np.clip(src, 0, n - 1)
    lo = np.floor(src).astype(int)
    hi = np.minimum(lo + 1, n - 1)
    w = src - lo
    return sp[:, lo] * (1 - w) + sp[:, hi] * w


def change(x, sr, pitch=0.0, formant=1.0, breath=1.0, range_=1.0):
    import pyworld as pw
    f0, t = pw.harvest(x, sr, f0_floor=70.0, f0_ceil=500.0, frame_period=5.0)
    f0 = pw.stonemask(x, f0, t, sr)
    sp = pw.cheaptrick(x, f0, t, sr)
    ap = pw.d4c(x, f0, t, sr)

    voiced = f0 > 0
    if voiced.any():
        lf = np.log(f0[voiced])
        mean = lf.mean()
        lf = mean + (lf - mean) * range_            # độ nhấn nhá
        lf = lf + np.log(2.0) * pitch / 12.0        # dịch cao độ
        f0 = f0.copy(); f0[voiced] = np.exp(lf)
    sp = warp_envelope(sp, formant)
    if abs(breath - 1.0) > 1e-3:
        ap = np.clip(ap, 1e-6, 1.0) ** (1.0 / max(breath, 0.05))
        ap = np.clip(ap, 0.0, 0.999)
    y = pw.synthesize(f0, np.ascontiguousarray(sp), np.ascontiguousarray(ap), sr, frame_period=5.0)
    # giữ mức âm lượng gần bản gốc
    rms_x = np.sqrt(np.mean(x ** 2)) + 1e-9
    rms_y = np.sqrt(np.mean(y ** 2)) + 1e-9
    y = y * (rms_x / rms_y)
    peak = np.abs(y).max()
    if peak > 0.98: y = y * (0.98 / peak)
    return y


def main():
    ap_ = argparse.ArgumentParser(description="Đổi chất giọng (WORLD vocoder)")
    ap_.add_argument("inp", nargs="?"); ap_.add_argument("out", nargs="?")
    ap_.add_argument("--preset", choices=sorted(PRESETS))
    ap_.add_argument("--pitch", type=float); ap_.add_argument("--formant", type=float)
    ap_.add_argument("--breath", type=float); ap_.add_argument("--range", type=float, dest="rng")
    ap_.add_argument("--list", action="store_true")
    a = ap_.parse_args()
    if a.list:
        for k, v in PRESETS.items(): print(f"{k:10s}", v)
        return
    if not (a.inp and a.out):
        ap_.error("cần: in out")
    p = dict(pitch=0.0, formant=1.0, breath=1.0, range=1.0)
    if a.preset: p.update(PRESETS[a.preset])
    for k, v in (("pitch", a.pitch), ("formant", a.formant), ("breath", a.breath), ("range", a.rng)):
        if v is not None: p[k] = v
    x, sr = load(a.inp)
    y = change(x, sr, p["pitch"], p["formant"], p["breath"], p["range"])
    save(a.out, y, sr)
    print(f"✓ {a.out}  ({p})")


if __name__ == "__main__":
    main()
