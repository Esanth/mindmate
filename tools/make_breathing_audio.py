"""Build static/audio/breathing.wav (exactly 3 minutes) and breathing.json (phase timings).

Windows only (uses the built-in System.Speech voices). Re-run after editing
content.BREATHING_SCRIPT:   python tools/make_breathing_audio.py
"""
import json
import subprocess
import sys
import tempfile
import wave
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import content  # noqa: E402

RATE = 22050
TOTAL = 180.0
INHALE, HOLD, EXHALE = 4.0, 4.0, 6.0
OUT = ROOT / "static" / "audio"


def tts(text: str, path: Path):
    ps = f"""
Add-Type -AssemblyName System.Speech
$s = New-Object System.Speech.Synthesis.SpeechSynthesizer
$v = $s.GetInstalledVoices() | Where-Object {{ $_.VoiceInfo.Name -like '*Zira*' }} | Select-Object -First 1
if ($v) {{ $s.SelectVoice($v.VoiceInfo.Name) }}
$s.Rate = -3
$fmt = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo({RATE}, [System.Speech.AudioFormat.AudioBitsPerSample]::Sixteen, [System.Speech.AudioFormat.AudioChannel]::Mono)
$s.SetOutputToWaveFile('{path}', $fmt)
$s.Speak(@'
{text}
'@)
$s.Dispose()
"""
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], check=True)


def load(path: Path) -> np.ndarray:
    with wave.open(str(path)) as w:
        data = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    # trim silence at both ends
    idx = np.where(np.abs(data) > 0.01)[0]
    return data[idx[0]: idx[-1] + 1] if len(idx) else data


def main():
    s = content.BREATHING_SCRIPT
    with tempfile.TemporaryDirectory() as td:
        td = Path(td)
        clips = {}
        for key in ("intro", "inhale", "hold", "exhale", "outro"):
            p = td / f"{key}.wav"
            tts(s[key], p)
            clips[key] = load(p)
    n = int(TOTAL * RATE)
    voice = np.zeros(n, dtype=np.float32)
    pad = np.zeros(n, dtype=np.float32)
    t_all = np.arange(n) / RATE

    def put(clip, at):
        i = int(at * RATE)
        j = min(n, i + len(clip))
        voice[i:j] += clip[: j - i]

    intro_len = len(clips["intro"]) / RATE
    outro_len = len(clips["outro"]) / RATE
    cycle = INHALE + HOLD + EXHALE
    first = round(intro_len + 2.0, 2)
    cycles = int((TOTAL - first - outro_len - 3.0) // cycle)
    schedule = [{"phase": "intro", "start": 0.0, "end": first}]
    put(clips["intro"], 0.5)
    t = first
    for _ in range(cycles):
        for phase, dur in (("inhale", INHALE), ("hold", HOLD), ("exhale", EXHALE)):
            schedule.append({"phase": phase, "start": round(t, 2), "end": round(t + dur, 2)})
            put(clips[phase] * 0.9, t + 0.05)
            i, j = int(t * RATE), int((t + dur) * RATE)
            seg = t_all[i:j] - t
            if phase == "inhale":
                env = np.sin(np.pi / 2 * seg / dur) ** 2
            elif phase == "hold":
                env = np.ones_like(seg)
            else:
                env = np.cos(np.pi / 2 * seg / dur) ** 2
            pad[i:j] = env
            t += dur
    schedule.append({"phase": "outro", "start": round(t, 2), "end": TOTAL})
    put(clips["outro"], t + 1.0)

    # Soft warm pad (A minor-ish open fifth) that swells with each breath, plus a very quiet bed.
    tone = (np.sin(2 * np.pi * 220 * t_all) + 0.6 * np.sin(2 * np.pi * 330 * t_all) + 0.3 * np.sin(2 * np.pi * 440 * t_all)) / 1.9
    tremolo = 0.85 + 0.15 * np.sin(2 * np.pi * 0.25 * t_all)
    bed = 0.025 * np.sin(2 * np.pi * 110 * t_all) * tremolo
    mix = voice * 0.85 + tone * pad * 0.07 * tremolo + bed
    fade = int(2 * RATE)
    mix[:fade] *= np.linspace(0, 1, fade) ** 0.5 if voice[:fade].max() == 0 else 1
    mix[-fade:] *= np.linspace(1, 0, fade)
    mix = np.clip(mix / max(1e-6, np.abs(mix).max()) * 0.9, -1, 1)

    OUT.mkdir(parents=True, exist_ok=True)
    with wave.open(str(OUT / "breathing.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())
    (OUT / "breathing.json").write_text(json.dumps(schedule, indent=1))
    print(f"wrote {OUT / 'breathing.wav'} ({TOTAL:.0f}s, {cycles} breaths) and breathing.json")


if __name__ == "__main__":
    main()
