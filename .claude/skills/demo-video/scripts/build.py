# /// script
# requires-python = ">=3.11"
# dependencies = ["numpy", "pillow", "kokoro-onnx"]
# ///
from __future__ import annotations
import argparse, hashlib, json, pathlib, shutil, subprocess, urllib.request, wave
import numpy as np
from PIL import Image, ImageDraw, ImageFont

FONT_CANDIDATES = [
    "/System/Library/Fonts/Helvetica.ttc",
    "/System/Library/Fonts/Supplemental/Arial.ttf",
    "/Library/Fonts/Arial.ttf",
    "/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf",
    "/usr/share/fonts/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/liberation-sans-fonts/LiberationSans-Regular.ttf",
]
"""Caption faces to try in order: the macOS system fonts first, then the DejaVu and Liberation paths
a Linux box is likely to carry. The first that loads wins, and ``--font`` replaces the search."""
KOKORO_CACHE = pathlib.Path.home() / ".cache" / "demo-video" / "kokoro"
KOKORO_FILES = {
    "kokoro-v1.0.onnx": (
        "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/kokoro-v1.0.onnx",
        "7d5df8ecf7d4b1878015a32686053fd0eebe2bc377234608764cc0ef3636a6c5",
    ),
    "voices-v1.0.bin": (
        "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/voices-v1.0.bin",
        "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
    ),
}
"""Model files to fetch, each with the SHA-256 every run is checked against.

The digests were taken from a known-good download, not from an upstream manifest, because the
project publishes none. They guarantee every contributor uses the same bytes but do not prove
where those bytes came from. That is still useful: ~340MB is downloaded from a third-party release,
and a truncated or substituted file would otherwise fail with an opaque error inside onnxruntime.
"""
VOICES = ("am_adam", "af_heart")

WORDS_PER_MINUTE = 175
"""Speaking rate measured for the default ``am_adam`` voice, used only by ``--dry-run``.

An estimate for checking the word budget before paying for the slow TTS pass. The durations the
video is actually built from come from the synthesised audio, never from this."""


def require_binaries(*names: str) -> None:
    """Fail before any work is done if an external tool is missing.

    Without this the first ffmpeg call fails several minutes in, after the Kokoro model has
    downloaded and the voiceover has been synthesised.
    """
    missing = [n for n in names if shutil.which(n) is None]
    if missing:
        raise SystemExit(
            f"missing required binary: {', '.join(missing)}\n"
            "  install ffmpeg (it provides both ffmpeg and ffprobe) — macOS: brew install ffmpeg"
        )


def run(*a, **kw):
    """Run a subprocess, surfacing its stderr on failure rather than swallowing it.

    ``check=True`` with ``capture_output=True`` raises a CalledProcessError whose message omits
    the captured stderr, so an ffmpeg filtergraph error arrives as a bare exit code.
    """
    proc = subprocess.run(a, capture_output=True, text=True, **kw)
    if proc.returncode:
        tail = "\n  ".join((proc.stderr or "").strip().splitlines()[-15:])
        raise SystemExit(f"{a[0]} failed (exit {proc.returncode}):\n  {tail}")
    return proc


def dur(path: str) -> float:
    proc = run("ffprobe", "-v", "error", "-show_entries", "format=duration",
               "-of", "default=nokey=1:noprint_wrappers=1", path)
    return float(proc.stdout.strip())


def load_font(path: str | None, size: int) -> ImageFont.FreeTypeFont:
    for p in ([path] if path else []) + FONT_CANDIDATES:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            continue
    raise SystemExit("no usable TrueType font found; pass --font")


def digest(path: pathlib.Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def kokoro_engine():
    """Return a Kokoro instance, downloading the model files to the cache once.

    Verified on every run rather than only after a download, so a cache corrupted or replaced since
    fetch is caught too. Costs about a second against a build that takes minutes.
    """
    from kokoro_onnx import Kokoro
    KOKORO_CACHE.mkdir(parents=True, exist_ok=True)
    for name, (url, expected) in KOKORO_FILES.items():
        dst = KOKORO_CACHE / name
        if not dst.exists():
            print(f"downloading {name} ...")
            urllib.request.urlretrieve(url, dst)
        found = digest(dst)
        if found != expected:
            raise SystemExit(
                f"{name} does not match its pinned checksum\n"
                f"  expected  {expected}\n"
                f"  found     {found}\n"
                f"  path      {dst}\n"
                "  delete that file and re-run to fetch it again"
            )
    return Kokoro(str(KOKORO_CACHE / "kokoro-v1.0.onnx"), str(KOKORO_CACHE / "voices-v1.0.bin"))


def synth(engine, voice: str, speed: float, text: str, wav_path: pathlib.Path):
    """Render `text` to a 24kHz mono wav at `wav_path`."""
    samples, sr = engine.create(text, voice=voice, speed=speed, lang="en-us")
    pcm = (np.clip(samples, -1.0, 1.0) * 32767).astype("<i2")
    with wave.open(str(wav_path), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes(pcm.tobytes())


def pad_segment(raw: pathlib.Path, dst: pathlib.Path, tail: float):
    """Rewrite one narration segment to the common format, with trailing silence.

    The segments are concatenated into a single track, so each has to arrive at the same sample
    rate, channel count and codec or the joins glitch. ``tail`` is the pause left after each spoken
    line, which is what stops one beat running into the next.
    """
    run("ffmpeg", "-y", "-i", str(raw), "-af", f"apad=pad_dur={tail}",
        "-ar", "44100", "-ac", "2", "-c:a", "pcm_s16le", str(dst))


def caption(src: pathlib.Path, text: str, dst: pathlib.Path, font: ImageFont.FreeTypeFont):
    img = Image.open(src).convert("RGBA")
    W, H = img.size
    draw = ImageDraw.Draw(img)
    margin = int(W * 0.05)
    lines, line = [], ""
    for word in text.split():
        trial = (line + " " + word).strip()
        if draw.textlength(trial, font=font) <= W - 2 * margin:
            line = trial
        else:
            lines.append(line); line = word
    if line:
        lines.append(line)
    lh = int(font.size * 1.32)
    pad = int(font.size * 0.7)
    bar_h = len(lines) * lh + 2 * pad
    y0 = H - bar_h - int(H * 0.025)
    overlay = Image.new("RGBA", img.size, (0, 0, 0, 0))
    ImageDraw.Draw(overlay).rectangle([margin // 2, y0, W - margin // 2, y0 + bar_h], fill=(8, 10, 14, 210))
    img = Image.alpha_composite(img, overlay)
    draw = ImageDraw.Draw(img)
    y = y0 + pad
    for ln in lines:
        w = draw.textlength(ln, font=font)
        draw.text(((W - w) / 2, y), ln, font=font, fill=(255, 255, 255, 255))
        y += lh
    img.convert("RGB").save(dst)


def resolve_frame(frames: pathlib.Path, image: str) -> pathlib.Path:
    """Resolve one manifest image against the frames dir, refusing anything outside it.

    A join discards the frames dir entirely when the manifest entry is absolute, and
    ``..`` walks out of it, so an unchecked path silently captions a file the capture
    step never wrote. Every beat is resolved before the model download so a mistyped
    entry costs a second rather than a download and a synthesis run.
    """
    resolved = (frames / image).resolve()
    if not resolved.is_relative_to(frames):
        raise SystemExit(f"manifest image resolves outside --frames: {image!r} -> {resolved}")
    if not resolved.is_file():
        raise SystemExit(f"manifest image not found: {resolved}")
    return resolved


def ffconcat_path(path: pathlib.Path) -> str:
    """Quote a path for an ffconcat ``file`` directive.

    The demuxer reads a single-quoted path, and a literal apostrophe must be written as
    close-quote, escaped apostrophe, reopen-quote. Without that, an output directory such
    as ``John's demo`` truncates the record and the demuxer rejects the manifest.
    """
    return "'" + str(path).replace("'", r"'\''") + "'"


def ts(t: float) -> str:
    """Format seconds as an SRT timestamp, carrying the rounded millisecond upward.

    Rounding the fraction on its own lets 999.6ms become 1000, which is not a legal
    field width and produces a cue a player may reject. Rounding to whole milliseconds
    first and splitting downward keeps every field inside its own range.
    """
    s, ms = divmod(int(round(t * 1000)), 1000)
    m, s = divmod(s, 60)
    h, m = divmod(m, 60)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--frames", required=True, help="dir holding the captured PNGs")
    ap.add_argument("--manifest", required=True, help="beats.json: [{image, narration}]")
    ap.add_argument("--out", required=True, help="output dir")
    ap.add_argument("--voice", default="am_adam", choices=VOICES, help="am_adam (US male, default) or af_heart (US female)")
    ap.add_argument("--speed", type=float, default=1.0, help="speech rate; <1 is slower/more deliberate")
    ap.add_argument("--font", default=None)
    ap.add_argument("--font-size", type=int, default=50)
    ap.add_argument("--tail", type=float, default=0.6, help="silence (s) after each line")
    ap.add_argument("--width", type=int, default=1920, help="output width px")
    ap.add_argument("--dry-run", action="store_true",
                    help="print per-beat word count + estimated seconds and exit, without synthesizing or building")
    args = ap.parse_args()

    beats = json.loads(pathlib.Path(args.manifest).read_text())

    if args.dry_run:
        total_w, total_s = 0, 0.0
        for i, b in enumerate(beats, 1):
            w = len(b["narration"].split())
            s = w / WORDS_PER_MINUTE * 60 + args.tail
            total_w += w; total_s += s
            print(f"beat {i:02d}: {w:3d} words  ~{s:4.1f}s  {b['image']}")
        print(f"total: {total_w} words  ~{total_s:.0f}s  (target: 60-120s, ~170-340 words)")
        return

    require_binaries("ffmpeg", "ffprobe")

    frames = pathlib.Path(args.frames).resolve()
    sources = [resolve_frame(frames, b["image"]) for b in beats]
    out = pathlib.Path(args.out).resolve(); out.mkdir(parents=True, exist_ok=True)
    work = out / "_build"; work.mkdir(exist_ok=True)
    font = load_font(args.font, args.font_size)
    engine = kokoro_engine()

    vlist, alist, srt, t0 = [], [], [], 0.0
    for i, (b, source) in enumerate(zip(beats, sources), 1):
        text = b["narration"]
        raw = work / f"b{i:02d}.wav"; pad = work / f"p{i:02d}.wav"; cap = work / f"c{i:02d}.png"
        synth(engine, args.voice, args.speed, text, raw)
        pad_segment(raw, pad, args.tail)
        d = dur(str(pad))
        caption(source, text, cap, font)
        vlist.append(f"file {ffconcat_path(cap)}\nduration {d:.3f}")
        alist.append(f"file {ffconcat_path(pad)}")
        srt.append(f"{i}\n{ts(t0)} --> {ts(t0 + d)}\n{text}\n")
        t0 += d
        print(f"beat {i:02d}: {d:5.2f}s  {b['image']}")

    vlist.append(f"file {ffconcat_path(work / f'c{len(beats):02d}.png')}")
    (work / "video.txt").write_text("\n".join(vlist) + "\n")
    (work / "audio.txt").write_text("\n".join(alist) + "\n")
    (out / "demo.srt").write_text("\n".join(srt))

    run("ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(work / "audio.txt"),
        "-c:a", "pcm_s16le", str(work / "narration.wav"))
    vf = f"scale={args.width}:-2,format=yuv420p"
    base = ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", str(work / "video.txt")]
    enc = ["-vf", vf, "-r", "30", "-c:v", "libx264", "-crf", "20", "-preset", "medium", "-movflags", "+faststart"]
    run(*base, "-i", str(work / "narration.wav"), *enc, "-c:a", "aac", "-b:a", "160k", "-shortest",
        str(out / "demo-narrated.mp4"))
    run(*base, *enc, "-an", str(out / "demo-silent.mp4"))
    print(f"[kokoro:{args.voice}@{args.speed}] total {t0:.1f}s -> {out / 'demo-narrated.mp4'} (+ demo-silent.mp4, demo.srt)")


if __name__ == "__main__":
    main()
