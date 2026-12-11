"""Sound mix for a product video: voice phrases, a music bed held a fixed distance under the voice, quiet ticks on real clicks.
Usage: python mix.py <plan.json> <out.wav> [--under 19] [--lufs -16] [--peak -2]
Needs numpy and ffmpeg on PATH. Writes <out.wav> and the stems <out>-voice.wav, <out>-music.wav, <out>-sfx.wav, then prints the numbers to check.

plan.json (file paths are relative to the plan file):
{
 "end": 44.86,                                              video length, s
 "voice": [{"id": "p1", "file": "vo/p1.wav", "at": 0.15}],   phrase clips cut from one take, with their start times
 "music": {"file": "music/track.m4a", "at": -0.03},          track time at video 0 (below 0: that much silence first)
 "ticks": {"file": "sfx/tick.wav", "times": [8.15, 10.95]},  optional: one time per real click
 "sections": {"story": [3.9, 29.7], "montage": [29.7, 35.9]} optional: loudness is printed per section
}

The bed: the track's own level steps (a quiet intro, a louder part) are evened out by a slow gain, so the bed stays in range everywhere.
There are no word ducks. The bed fades out over the last FADE seconds."""
import argparse, json, os, shutil, subprocess
import numpy as np

ap = argparse.ArgumentParser()
ap.add_argument("plan"); ap.add_argument("out")
ap.add_argument("--under", type=float, default=19.0, help="dB of the bed under the voice")
ap.add_argument("--lufs", type=float, default=-16.0, help="integrated loudness of the mix")
ap.add_argument("--peak", type=float, default=-2.0, help="true peak ceiling, dBFS")
a = ap.parse_args()

SR = 48000; FF = shutil.which("ffmpeg") or "ffmpeg"
VOICE = -13.0                      # level of the spoken parts before the final gain, dBFS RMS
TICK = -31.0                       # tick peak before the final gain, dBFS
SWING = 0.8                        # the bed may sit this many dB over or under its target where the track itself is louder or quieter
FADE = 1.3                         # fade out of the bed at the end, s
P = json.load(open(a.plan)); D = os.path.dirname(os.path.abspath(a.plan)); path = lambda f: os.path.join(D, f)
END = P["end"]; N = int(round(END * SR))
db = lambda x: 20 * np.log10(max(float(x), 1e-9))
rms = lambda x: float(np.sqrt((x ** 2).mean() + 1e-18))


def load(f, ch=2, pre=(), post=()):
    raw = subprocess.run([FF, "-loglevel", "error", *pre, "-i", f, *post, "-ac", str(ch), "-ar", str(SR), "-f", "f32le", "-"], capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.float32).reshape(-1, ch).astype(np.float64)


def active(x):                     # 20 ms frames within 10 dB of the loudest frame
    h = 960; e = np.array([(x[i:i + h] ** 2).mean() for i in range(0, len(x) - h, h)]) + 1e-12
    return np.sqrt(e[10 * np.log10(e) > 10 * np.log10(e.max()) - 10].mean())


def smooth(x, sec):                # moving mean, Hann window
    w = np.hanning(int(sec * SR) | 1); w /= w.sum()
    return np.convolve(np.pad(x, len(w) // 2, mode="edge"), w, mode="valid")[:len(x)]


# ---- voice: one gain for all phrases (they are cuts of one take) ----
clips = [load(path(v["file"]), 1)[:, 0] for v in P["voice"]]
vg = 10 ** (VOICE / 20) / active(np.concatenate(clips))
voice = np.zeros((N, 2)); spans = []
for v, x in zip(P["voice"], clips):
    x = x * vg; f = int(0.012 * SR); x[:f] *= np.linspace(0, 1, f); x[-f:] *= np.linspace(1, 0, f)
    i0 = int(v["at"] * SR); n = min(len(x), N - i0)
    voice[i0:i0 + n] += x[:n, None]
    spans.append((v["at"], v["at"] + n / SR))
sp = np.zeros(N, bool)
for s, e in spans: sp[int(s * SR):int(e * SR)] = True

# ---- music: a slow gain that holds the bed under the voice ----
START = P["music"]["at"]; padn = int(round(max(0.0, -START) * SR))
m = load(path(P["music"]["file"]), pre=("-ss", f"{max(0.0, START):.4f}"), post=("-t", str(END + 1)))
music = np.zeros((N, 2)); n = min(N - padn, len(m)); music[padn:padn + n] = m[:n]
env = 10 * np.log10(smooth(music.mean(axis=1) ** 2, 0.7) + 1e-9)             # level of the track over about 0.7 s, dB
ref = float(np.median(env[sp]))
want = (VOICE - a.under) + np.clip(0.2 * (env - ref), -SWING, SWING)
gain = smooth(want - env, 0.4)                                               # dB; a level step of the track is taken up over about 0.5 s
music *= (10 ** (gain / 20))[:, None]
music *= 10 ** ((VOICE - a.under) / 20) / rms(music.mean(axis=1)[sp])
t = np.arange(N) / SR
music *= (np.clip(t / 0.04, 0, 1) * np.clip((END - t) / FADE, 0, 1) ** 1.5)[:, None]

# ---- ticks: one per real click; none on typing ----
sfx = np.zeros((N, 2)); TICKS = P.get("ticks", {}).get("times", [])
if TICKS:
    tick = load(path(P["ticks"]["file"]))
    pk = int(np.argmax(np.abs(tick).max(axis=1))); tick = tick * 10 ** (TICK / 20) / np.abs(tick).max()
    for at in TICKS:
        i0 = int(at * SR) - pk; c = max(0, -i0); i0 = max(0, i0); n = min(len(tick) - c, N - i0)
        if n > 0: sfx[i0:i0 + n] += tick[c:c + n]

out = os.path.abspath(a.out); base = os.path.splitext(out)[0]; tmp = base + "-premix.wav"
os.makedirs(os.path.dirname(out), exist_ok=True)
subprocess.run([FF, "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_f32le", tmp], input=(voice + music + sfx).astype(np.float32).tobytes(), check=True)


def loud(f, s=None, e=None):       # integrated loudness (LUFS) and true peak (dBFS)
    cut = [] if s is None else ["-ss", str(s), "-t", str(e - s)]
    r = subprocess.run([FF, "-hide_banner", "-nostats", *cut, "-i", f, "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(r.split("Integrated loudness:")[-1].split("I:")[1].split("LUFS")[0]), float(r.split("True peak:")[-1].split("Peak:")[1].split("dBFS")[0])


g_db = a.lufs - loud(tmp)[0]
for _ in range(3):                 # limiter a little under the ceiling, then the gain trimmed again to the target
    subprocess.run([FF, "-loglevel", "error", "-y", "-i", tmp, "-af", f"volume={g_db:.2f}dB,alimiter=limit={10 ** ((a.peak - 0.4) / 20):.4f}:attack=4:release=60:level=false:asc=1", "-ar", str(SR), "-c:a", "pcm_s24le", out], check=True)
    g_db += a.lufs - loud(out)[0]
os.remove(tmp)
g = 10 ** (g_db / 20)
for name, x in (("voice", voice), ("music", music), ("sfx", sfx)):
    subprocess.run([FF, "-loglevel", "error", "-y", "-f", "f32le", "-ar", str(SR), "-ac", "2", "-i", "-", "-c:a", "pcm_s24le", f"{base}-{name}.wav"], input=(x * g).astype(np.float32).tobytes(), check=True)

# ---- the numbers to check ----
mon = music.mean(axis=1) * g
vlev = db(active(np.concatenate([voice[int(s * SR):int(e * SR), 0] for s, e in spans])) * g)
I, TP = loud(out)
print(f"mix {I:.1f} LUFS, true peak {TP:.1f} dBFS, final gain {db(g):+.1f} dB, length {END:.2f} s")
print(f"voice (spoken parts) {vlev:.1f} dBFS; music under words {db(rms(mon[sp])):.1f} dBFS ({vlev - db(rms(mon[sp])):.1f} dB under the voice)")
under = [vlev - db(rms(mon[int(s * SR):int(e * SR)])) for s, e in spans]
print("music under each phrase (dB under the voice):", " ".join(f"{v.get('id', i)} {u:.1f}" for i, (v, u) in enumerate(zip(P["voice"], under))), "| range %.1f to %.1f" % (min(under), max(under)))
on = env[::SR // 100] > ref - 30                                              # where the track plays
gs = gain[::SR // 100]; step = np.abs(np.diff(gs))[on[1:] & on[:-1]] * 100 * 0.15
print(f"bed gain where the track plays: range {gs[on].max() - gs[on].min():.1f} dB, fastest change {step.max():.2f} dB in 150 ms")
starts = sorted(s for s, _ in spans); ends = sorted(e for _, e in spans)
gaps = [s - e for s, e in zip(starts[1:], ends)]
print(f"voice: first word {starts[0]:.2f} s, last word ends {ends[-1]:.2f} s, hold after it {END - ends[-1]:.2f} s, longest gap between two phrases {max(gaps) if gaps else 0:.2f} s")
if TICKS: print(f"ticks: {len(TICKS)}, peak {TICK + db(g):.1f} dBFS")
sec = {k: loud(out, s, e)[0] for k, (s, e) in P.get("sections", {}).items()}
if sec:
    first = next(iter(sec.values()))
    print("loudness per section:", ", ".join(f"{k} {v:.1f} LUFS ({v - first:+.1f} LU)" for k, v in sec.items()))
print("written", out)
