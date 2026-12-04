"""Text to speech with free local tools. Kokoro (open-source neural TTS) if its model files are present,
otherwise the built-in macOS `say` voice."""
import json
import subprocess
import wave
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CFG = json.loads((ROOT / "config.json").read_text())["tts"]
MODELS = Path.home() / "Library" / "Application Support" / "ai-runs-this" / "kokoro"
_kokoro = None


def _get_kokoro():
    global _kokoro
    if _kokoro is None:
        from kokoro_onnx import Kokoro
        _kokoro = Kokoro(str(MODELS / "kokoro-v1.0.onnx"), str(MODELS / "voices-v1.0.bin"))
    return _kokoro


def kokoro_available() -> bool:
    try:
        import kokoro_onnx  # noqa: F401
    except ImportError:
        return False
    return (MODELS / "kokoro-v1.0.onnx").exists() and (MODELS / "voices-v1.0.bin").exists()


def duration(path: Path) -> float:
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def speak(text: str, out_wav: Path) -> float:
    """Writes a 24 kHz mono WAV, returns its duration in seconds."""
    out_wav.parent.mkdir(parents=True, exist_ok=True)
    if CFG.get("backend") == "kokoro" and kokoro_available():
        import soundfile as sf
        samples, sr = _get_kokoro().create(text, voice=CFG["voice"], speed=CFG.get("speed", 1.0), lang="en-us")
        sf.write(str(out_wav), samples, sr)
    else:
        aiff = out_wav.with_suffix(".aiff")
        subprocess.run(["say", "-v", CFG["fallback_say_voice"], "-r", "185", "-o", str(aiff), text], check=True)
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(aiff), "-ar", "24000", "-ac", "1",
                        str(out_wav)], check=True)
        aiff.unlink(missing_ok=True)
    return duration(out_wav)


def backend_name() -> str:
    return "kokoro" if (CFG.get("backend") == "kokoro" and kokoro_available()) else "macOS say"
