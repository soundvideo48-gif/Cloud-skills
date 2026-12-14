"""Mix the speaker's audio (untouched) with the template's sound effects on their frames.
Usage: python -I audio.py <project> [total_frames]
Reads <project>/voice.wav, <project>/sfx_plan.json [{clip, frame, role}], the skill's sfx/cues.json (clip onset vs. the frame it
lands on) and sfx/clips/<clip>_novoice.wav. Writes <project>/audio_mix.wav (24-bit, padded to total_frames, default from timeline.js). Each sound starts so its onset keeps the same lead it had in the reference,
is normalised so its RMS sits 14 dB under the speech RMS (tails 16 dB), and gets 8 ms fades."""
import sys, os, json, numpy as np, soundfile as sf
from scipy.signal import resample_poly
SKILL = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); P = sys.argv[1]
voice_p, out_p = os.path.join(P, "voice.wav"), os.path.join(P, "audio_mix.wav")
total = int(sys.argv[2]) if len(sys.argv) > 2 else json.loads(open(os.path.join(P, "timeline.js"), encoding="utf-8").read().split("=", 1)[1].rstrip().rstrip(";"))["frames"]
FPS = 24
v, sr = sf.read(voice_p, always_2d=True)
N = int(round(total / FPS * sr)); voice = np.zeros((N, 2)); voice[:len(v)] = v[:N]; mix = np.zeros((N, 2))   # mix = SFX bus
env = np.sqrt(np.convolve((v.mean(1)) ** 2, np.ones(sr // 10) / (sr // 10), "same"))
speech_rms = np.sqrt(np.mean(env[env > np.percentile(env, 40)] ** 2))     # loudness while talking
cues = {c["id"]: c for c in json.load(open(os.path.join(SKILL, "sfx/cues.json"), encoding="utf-8"))["cues"]}
plan = json.load(open(os.path.join(P, "sfx_plan.json")))
for s in plan:
    c = cues[s["clip"]]; x, csr = sf.read(os.path.join(SKILL, f"sfx/clips/{s['clip']}_novoice.wav"), always_2d=True)
    if csr != sr: x = resample_poly(x, sr, csr, axis=0)
    if x.shape[1] == 1: x = np.repeat(x, 2, 1)
    lead = c["frame"] / FPS - c["t"]                       # onset sat this far before its visual event
    start = int(round((s["frame"] / FPS - max(0.0, lead)) * sr))
    rms = np.sqrt(np.mean(x ** 2)) + 1e-9
    g = speech_rms * 10 ** (-(16 if s["role"] == "tail" else 14) / 20) / rms
    x = x * g; fd = int(0.008 * sr); r = np.linspace(0, 1, fd)[:, None]; x[:fd] *= r; x[-fd:] *= r[::-1]
    a, b = max(0, start), min(N, start + len(x)); mix[a:b] += x[a - start:b - start]
    print(f"{s['clip']:22s} frame {s['frame']:5d}  t {start / sr:6.2f}s  gain {20 * np.log10(g):+5.1f} dB")
tail = int(0.5 * sr); mix[-tail:] *= np.linspace(1, 0, tail)[:, None]
k = 1.0                                                     # only the SFX bus is turned down if the sum would clip; the voice stays untouched
ceil = np.maximum(0.99, np.abs(voice))                      # never louder than 0.99, or than the voice already is
print(f"voice peak {np.abs(voice).max():.3f}")
for _ in range(30):
    if (np.abs(voice + k * mix) <= ceil + 1e-6).all(): break
    k *= 0.9
if k < 1: print(f"SFX bus lowered {20 * np.log10(k):.1f} dB to avoid clipping")
mix = voice + k * mix
sf.write(out_p, mix, sr, subtype="PCM_24"); print("wrote", out_p, f"{N / sr:.2f}s")
