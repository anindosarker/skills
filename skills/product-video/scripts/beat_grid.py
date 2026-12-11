"""Beat grid of a music track: constant tempo fit, bar phase from the low hits, level per second.
Usage: python beat_grid.py <track> [--bpm 108] [--out tempo.json]
  --bpm  a first guess of the tempo (helps the tracker pick the beat, not its double or half)
  --out  where the grid is written (default: tempo.json next to the track)
Needs numpy, scipy, librosa and ffmpeg on PATH.
tempo.json: beat (s), bpm, first (time of the first beat, s), phase (index 0 to 3 of the beat that carries the bar's low hit), dur (s), src."""
import argparse, json, os, shutil, subprocess
import numpy as np, librosa
from scipy.signal import butter, sosfilt

ap = argparse.ArgumentParser()
ap.add_argument("track"); ap.add_argument("--bpm", type=float, default=108.0); ap.add_argument("--out")
a = ap.parse_args()
SR = 48000; FF = shutil.which("ffmpeg") or "ffmpeg"
src = os.path.abspath(a.track); out = a.out or os.path.join(os.path.dirname(src), "tempo.json")
raw = subprocess.run([FF, "-loglevel", "error", "-i", src, "-ac", "2", "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
mono = np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64).mean(axis=1); dur = len(mono) / SR

# beats from the tracker, then one straight line through them: beat time = first + n * beat
y22 = librosa.resample(mono.astype(np.float32), orig_sr=SR, target_sr=22050)
_, beats = librosa.beat.beat_track(y=y22, sr=22050, start_bpm=a.bpm, units="time", tightness=200)
per0 = float(np.median(np.diff(beats)))
n = np.concatenate([[0], np.cumsum(np.maximum(1, np.round(np.diff(beats) / per0)))]); A = np.vstack([n, np.ones_like(n)]).T
(per, off), *_ = np.linalg.lstsq(A, beats, rcond=None)
for _ in range(3):                 # fit again without the beats that are more than 40 ms off the line
    good = abs(beats - (off + n * per)) < 0.04
    (per, off), *_ = np.linalg.lstsq(A[good], beats[good], rcond=None)
off = off % per
r = beats - (off + np.round((beats - off) / per) * per)
print("tempo %.3f bpm, beat %.5f s, first beat %.4f s, length %.3f s" % (60 / per, per, off, dur))
print("beats found %d, more than 40 ms off the grid: %d, median error %.1f ms" % (len(beats), (abs(r) >= 0.04).sum(), 1000 * np.median(abs(r))))

# bar phase: which of four beats has the most low end (the kick on the bar line)
nb = int((dur - off) / per)
lo = sosfilt(butter(4, 150, "low", fs=SR, output="sos"), mono)
low = np.array([np.sqrt((lo[int((off + k * per) * SR):int((off + k * per) * SR) + int(0.12 * SR)] ** 2).mean() + 1e-12) for k in range(nb)])
phase = int(np.argmax([low[p::4].mean() for p in range(4)]))
print("bar phase %d (low hit per phase: %s)" % (phase, " ".join("%.3f" % low[p::4].mean() for p in range(4))))

# levels: where the intro, the lifts and the end are
sec = [20 * np.log10(np.sqrt((mono[int(t * SR):int((t + 1) * SR)] ** 2).mean() + 1e-12)) for t in range(int(dur))]
print("level per second (dB):", " ".join("%.0f" % v for v in sec))
tail = [20 * np.log10(np.sqrt((mono[int(t * SR):int((t + 0.1) * SR)] ** 2).mean() + 1e-12)) for t in np.arange(max(0.0, dur - 1.0), dur - 0.09, 0.1)]
print("last second per 0.1 s (dB):", " ".join("%.0f" % v for v in tail))

json.dump(dict(beat=round(float(per), 6), bpm=round(60 / float(per), 3), first=round(float(off), 4), phase=phase, dur=round(dur, 3), src=src), open(out, "w"), indent=1)
print("written", out)
