#!/usr/bin/env python3
"""Runs inside the network-less checker container.

Input:  /in/<index>.<ext>  (copies the host took away from slskd)
Output: one line per file on stdout: "<index>\t<clean|suspect|quarantine>\t<reason>"
        /out/<index>.png   spectrogram for suspect audio
The host trusts nothing here except well-formed lines with known indexes.
"""
import os
import re
import subprocess
from concurrent.futures import ThreadPoolExecutor

import numpy as np

IN, OUT, DB = "/in", "/out", "/db"
WORKERS = 4  # each clamscan needs about 1 GB: raise --memory in soulseek-check along with this

AUDIO = {"flac", "mp3", "m4a", "aac", "ogg", "opus", "wav", "aiff", "aif", "ape", "wv", "mka"}
LOSSLESS_CODECS = {"flac", "alac", "ape", "wavpack", "tta"}
EXTRA_MIME = {"m4a": ("video/mp4",), "mka": ("video/x-matroska",), "ogg": ("application/ogg",), "opus": ("application/ogg",)}
IMAGE = {"jpg", "jpeg", "png", "gif", "webp", "bmp"}
TEXT = {"cue", "log", "nfo", "txt", "m3u", "m3u8", "accurip", "md5", "sfv", "ffp"}


def run(cmd, timeout, binary=False):
    try:
        p = subprocess.run(cmd, capture_output=True, timeout=timeout, text=not binary, stdin=subprocess.DEVNULL)
        return p.returncode, p.stdout, p.stderr
    except subprocess.TimeoutExpired:
        return -1, b"" if binary else "", "timed out"


def type_ok(path, ext):
    rc, mime, _ = run(["file", "-b", "--mime-type", "--", path], 60)
    mime = mime.strip()
    if rc != 0:
        return False, "type check failed"
    if ext in AUDIO:
        ok = mime.startswith("audio/") or mime in EXTRA_MIME.get(ext, ())
    elif ext in IMAGE:
        ok = mime.startswith("image/")
    elif ext in TEXT:
        ok = mime.startswith("text/")
    elif ext == "pdf":
        ok = mime == "application/pdf"
    else:
        return False, f"file type .{ext} not allowed ({mime})"
    return ok, "" if ok else f".{ext} file is really {mime}"


def probe(path):
    rc, out, _ = run(["ffprobe", "-v", "error", "-select_streams", "a:0", "-show_entries",
                      "stream=codec_name,sample_rate,bits_per_raw_sample,bit_rate:format=bit_rate,duration",
                      "-of", "default=nw=1", "--", path], 120)
    info = {}
    for line in out.splitlines() if rc == 0 else []:
        k, _, v = line.partition("=")
        info.setdefault(k, v)  # stream values come first and win over format ones
    return info


def decode(path, start, fmt, mono):
    cmd = ["ffmpeg", "-nostdin", "-v", "error", "-ss", str(start), "-t", "60", "-i", path, "-map", "0:a:0"]
    cmd += (["-ac", "1"] if mono else []) + ["-f", fmt, "-acodec", "pcm_" + fmt, "-"]
    rc, out, _ = run(cmd, 300, binary=True)
    return out if rc == 0 else b""


def cutoff_hz(samples, sr):
    """Frequency of a lossy/resampler cliff: >35 dB drop within ~1 kHz, staying low above it.

    Natural roll-off in real recordings is gradual, so it does not match.
    """
    n = 8192
    frames = len(samples) // n
    if frames < 4:
        return None
    win = np.hanning(n)
    power = np.zeros(n // 2 + 1)
    for i in range(frames):
        power += np.abs(np.fft.rfft(samples[i * n:(i + 1) * n] * win)) ** 2
    db = 10 * np.log10(np.convolve(power / frames, np.ones(9) / 9, mode="same") + 1e-30)
    freqs = np.fft.rfftfreq(n, 1 / sr)
    top = sr / 2 * 0.98
    for f in np.arange(10000, top - 1500, 100):
        before = np.median(db[(freqs >= f - 1200) & (freqs < f - 200)])
        after = np.percentile(db[(freqs > f + 300) & (freqs < top)], 90)
        if before - after > 35:
            edge = freqs[(freqs >= f - 200) & (freqs <= f + 1500) & (db > before - 20)]
            return float(edge.max()) if edge.size else float(f)
    return None


def check_audio(path, idx):
    notes, info_notes = [], []  # info_notes are reported but do not make a file suspect
    info = probe(path)
    codec = info.get("codec_name", "")
    if not codec:
        return "suspect", ["no audio stream found"]
    sr = int(info.get("sample_rate") or 0)
    dur = float(info.get("duration") or 0) if re.fullmatch(r"[\d.]+", info.get("duration", "")) else 0
    lossless = codec in LOSSLESS_CODECS or codec.startswith("pcm_")

    # Integrity: FLAC carries an MD5 of the audio; everything else gets a full decode.
    if codec == "flac":
        rc, _, err = run(["flac", "-t", "-s", "--", path], 900)
        if rc != 0:
            notes.append("FLAC integrity check failed (audio does not match its MD5, or file is corrupt)")
        elif "MD5 signature" in err:
            info_notes.append("note: FLAC has no MD5 signature (common with some download tools), so tampering can't be ruled out")
    else:
        rc, _, err = run(["ffmpeg", "-nostdin", "-v", "error", "-i", path, "-map", "0:a:0", "-f", "null", "-"], 900)
        if rc != 0 or err.strip():
            notes.append("decode errors (corrupt or tampered file)")

    start = min(30.0, dur * 0.3)
    raw = decode(path, start, "f32le", True)
    cut = cutoff_hz(np.frombuffer(raw, dtype="<f4"), sr) if raw and sr else None
    if cut is not None:
        k = f"{cut / 1000:.1f} kHz"
        if lossless and sr <= 48000 and cut < 21000:
            notes.append(f"likely transcoded from lossy: sharp cutoff at {k} (MP3 cuts at ~16 kHz for 128 kbps, ~19-20.5 kHz for V0/320)")
        elif lossless and sr > 48000 and cut < 25000:
            notes.append(f"likely upsampled from 44.1/48 kHz: {sr / 1000:g} kHz file with a sharp cutoff at {k}")
        br = int(info.get("bit_rate") or 0) if (info.get("bit_rate") or "").isdigit() else 0
        if not lossless and br >= 256000 and cut < 17500:
            notes.append(f"likely upscaled from a lower bitrate: {br // 1000} kbps but audio stops at {k}")

    if lossless and int(info.get("bits_per_raw_sample") or 0) > 16:
        ints = np.frombuffer(decode(path, start, "s32le", False), dtype="<i4")
        used = np.bitwise_or.reduce(ints) if ints.size else 0
        if used and (int(used) & 0xFFFF) == 0:
            notes.append(f"{info['bits_per_raw_sample']}-bit file holds only 16-bit audio (padded)")

    if notes:
        run(["ffmpeg", "-nostdin", "-v", "error", "-ss", str(start), "-t", "60", "-i", path, "-lavfi",
             "showspectrumpic=s=1200x600:legend=1", "-frames:v", "1", "-y", f"{OUT}/{idx}.png"], 300)
    return ("suspect" if notes else "clean"), notes + info_notes


def clamscan(names):
    """Return {name: reason} for infected files, and for all of these files if the scan itself failed."""
    rc, out, _ = run(["clamscan", "--no-summary", "--infected", "--stdout", "-d", DB,
                      "--max-filesize=2000M", "--max-scansize=4000M", "--alert-exceeds-max=yes",
                      "--alert-encrypted=yes", *(f"{IN}/{n}" for n in names)], 7200)
    if rc not in (0, 1):
        return dict.fromkeys(names, "virus scan failed")
    found = {}
    for line in out.splitlines():
        m = re.fullmatch(r"/in/(.+?): (.+) FOUND", line)
        if m and m.group(1) in names:
            found[m.group(1)] = f"virus: {m.group(2)}"
    return found


def check(name, infected):
    idx, ext = name.split(".", 1)
    path = f"{IN}/{name}"
    verdict, notes = "clean", []
    try:
        if name in infected:
            verdict, notes = "quarantine", [infected[name]]
        else:
            ok, why = type_ok(path, ext)
            if not ok:
                verdict, notes = "quarantine", [why]
            elif ext in AUDIO:
                verdict, notes = check_audio(path, idx)
    except Exception as e:  # one bad file must not hide verdicts for the rest
        verdict, notes = "quarantine", [f"checker error: {type(e).__name__}"]
    reason = "; ".join(notes).replace("\t", " ").replace("\n", " ")[:300]
    return f"{idx}\t{verdict}\t{reason}"


def main():
    names = sorted(n for n in os.listdir(IN) if re.fullmatch(r"\d+\.[a-z0-9]{1,8}", n))
    by_size = sorted(names, key=lambda n: os.path.getsize(f"{IN}/{n}"), reverse=True)
    groups = [group for i in range(WORKERS) if (group := by_size[i::WORKERS])]
    with ThreadPoolExecutor(WORKERS) as pool:
        infected = {}
        for found in pool.map(clamscan, groups):
            infected |= found
        for line in pool.map(lambda name: check(name, infected), names):
            print(line, flush=True)


if __name__ == "__main__":
    main()
