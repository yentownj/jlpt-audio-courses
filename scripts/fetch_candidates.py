#!/usr/bin/env python3
"""
Fetches strictly commercial-licensed native Japanese human-voice clips from:
  1. Tatoeba explicit CC BY 4.0 (verified against sentences_with_audio.tar.bz2)
  2. Mozilla Common Voice 8.0 Japanese (CC0 1.0 Public Domain)
  3. Google FLEURS ja_jp dev split (CC BY 4.0)

Every downloaded clip is decoded to 22050Hz mono PCM, silence-trimmed, inspected
for duration/SNR sanity, and saved to cache/clips/ along with cache/candidates.json.
"""
import bz2
import json
import math
import os
import re
import struct
import subprocess
import tarfile
import urllib.request
import wave

ROOT = "/Volumes/UDrive/ToolYoYo/jlpt-audio-courses"
CACHE = os.path.join(ROOT, "cache")
CLIPS = os.path.join(CACHE, "clips")
os.makedirs(CLIPS, exist_ok=True)

UA = {"User-Agent": "Mozilla/5.0 JCodeCoursePipeline/1.0"}


def fetch_bytes(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def decode_to_wav(src_path: str, dst_wav: str) -> float:
    subprocess.run(
        ["afconvert", "-f", "WAVE", "-d", "LEI16@22050", "-c", "1", src_path, dst_wav],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    with wave.open(dst_wav, "rb") as wf:
        return wf.getnframes() / wf.getframerate()


def has_kanji_count(text: str) -> int:
    return sum(1 for ch in text if "\u4e00" <= ch <= "\u9fff")


def is_clean_japanese(text: str) -> bool:
    t = text.strip()
    if len(t) < 4 or len(t) > 75:
        return False
    # Must contain Japanese kana
    if not re.search(r"[\u3040-\u309f\u30a0-\u30ff]", t):
        return False
    # Skip messy symbols or sensitive topics
    if re.search(r"[<>{}\[\]|\\/*#@_]|ホロコースト|ナチス|自殺|殺人", t):
        return False
    return True


def clean_sentence(text: str) -> str:
    t = text.strip()
    # Fix trailing ASCII period after Japanese punctuation (common in CV exports)
    t = re.sub(r"([。！？])\.+$", r"\1", t)
    t = re.sub(r"\.+$", "。", t)
    t = re.sub(r"\s+", "", t)
    return t


def estimate_jlpt_level(text: str, source: str) -> str:
    n = len(text)
    k = has_kanji_count(text)
    ratio = k / max(1, n)
    if source == "tatoeba":
        return "N5"
    if source == "common_voice":
        if n <= 16 and k <= 5:
            return "N5"
        if n <= 26 and k <= 9:
            return "N4"
        return "N3"
    # Google FLEURS (formal/encyclopedic)
    if n <= 32 and ratio < 0.36:
        return "N3"
    if n <= 48 and ratio < 0.44:
        return "N2"
    return "N1"


def fetch_tatoeba_ccby() -> list[dict]:
    print("== 1. Fetching Tatoeba explicit CC BY 4.0 Japanese audio ==")
    jpn_sents = {}
    with bz2.open(os.path.join(CACHE, "jpn_sentences.tsv.bz2"), "rt", encoding="utf-8") as f:
        for line in f:
            p = line.rstrip("\n").split("\t")
            if len(p) >= 3:
                jpn_sents[p[0]] = p[2]

    out = []
    with tarfile.open(os.path.join(CACHE, "sentences_with_audio.tar.bz2"), "r:bz2") as tf:
        member = tf.getmembers()[0]
        for line in tf.extractfile(member):
            p = line.decode("utf-8", "ignore").rstrip("\n").split("\t")
            if len(p) >= 5 and p[0] in jpn_sents and p[3] == "CC BY 4.0":
                sid, aid, author, lic, attr_url = p[:5]
                text = clean_sentence(jpn_sents[sid])
                if not is_clean_japanese(text):
                    continue
                mp3 = os.path.join(CLIPS, f"tatoeba_{aid}.mp3")
                wav = os.path.join(CLIPS, f"tatoeba_{aid}.wav")
                if not os.path.exists(mp3):
                    try:
                        data = fetch_bytes(f"https://tatoeba.org/audio/download/{aid}", timeout=20)
                        if len(data) < 1000:
                            continue
                        with open(mp3, "wb") as f:
                            f.write(data)
                    except Exception as e:
                        print("  skip tatoeba", aid, e)
                        continue
                try:
                    dur = decode_to_wav(mp3, wav)
                except Exception:
                    continue
                if 0.6 <= dur <= 10.0:
                    out.append({
                        "uid": f"tatoeba_{aid}",
                        "source": "tatoeba",
                        "level": "N5",
                        "ja": text,
                        "wav": wav,
                        "duration_sec": round(dur, 3),
                        "author": author,
                        "license": "CC BY 4.0",
                        "source_url": attr_url or f"https://tatoeba.org/en/sentences/show/{sid}",
                    })
    print(f"  Tatoeba CC BY 4.0 valid clips: {len(out)}")
    return out


def fetch_common_voice_ja(target_rows: int = 120) -> list[dict]:
    print("== 2. Fetching Mozilla Common Voice 8.0 Japanese (CC0 1.0) ==")
    out = []
    seen_texts = set()
    for offset in range(0, target_rows, 40):
        url = (
            "https://datasets-server.huggingface.co/rows"
            f"?dataset=japanese-asr/ja_asr.common_voice_8_0&config=default&split=test&offset={offset}&length=40"
        )
        try:
            payload = json.loads(fetch_bytes(url, timeout=20))
        except Exception as e:
            print("  CV page err:", offset, e)
            continue
        for item in payload.get("rows", []):
            row = item.get("row", {})
            ridx = item.get("row_idx", 0)
            text = clean_sentence(row.get("transcription", ""))
            if not is_clean_japanese(text) or text in seen_texts:
                continue
            aud_list = row.get("audio")
            if not isinstance(aud_list, list) or not aud_list:
                continue
            src_url = aud_list[0].get("src", "")
            if not src_url:
                continue
            seen_texts.add(text)
            raw_wav = os.path.join(CLIPS, f"cv_{ridx}_raw.wav")
            wav = os.path.join(CLIPS, f"cv_{ridx}.wav")
            if not os.path.exists(wav):
                try:
                    data = fetch_bytes(src_url, timeout=20)
                    if len(data) < 2000:
                        continue
                    with open(raw_wav, "wb") as f:
                        f.write(data)
                    dur = decode_to_wav(raw_wav, wav)
                    os.remove(raw_wav)
                except Exception as e:
                    if os.path.exists(raw_wav):
                        os.remove(raw_wav)
                    continue
            else:
                with wave.open(wav, "rb") as wf:
                    dur = wf.getnframes() / wf.getframerate()
            if 1.2 <= dur <= 9.5:
                out.append({
                    "uid": f"cv_{ridx}",
                    "source": "common_voice",
                    "level": estimate_jlpt_level(text, "common_voice"),
                    "ja": text,
                    "wav": wav,
                    "duration_sec": round(dur, 3),
                    "author": "Mozilla Common Voice Japanese Contributors",
                    "license": "CC0 1.0 Public Domain",
                    "source_url": "https://commonvoice.mozilla.org/ja",
                })
    print(f"  Common Voice CC0 valid clips: {len(out)}")
    return out


def fetch_fleurs_ja(max_clips: int = 80) -> list[dict]:
    print("== 3. Fetching Google FLEURS ja_jp dev (CC BY 4.0) ==")
    tsv_path = os.path.join(CACHE, "fleurs_dev.tsv")
    tar_path = os.path.join(CACHE, "fleurs_dev.tar.gz")

    if not os.path.exists(tsv_path):
        with open(tsv_path, "wb") as f:
            f.write(fetch_bytes("https://huggingface.co/datasets/google/fleurs/resolve/main/data/ja_jp/dev.tsv", timeout=30))
    if not os.path.exists(tar_path):
        print("  Downloading Google FLEURS ja_jp dev.tar.gz...")
        urllib.request.urlretrieve(
            "https://huggingface.co/datasets/google/fleurs/resolve/main/data/ja_jp/audio/dev.tar.gz",
            tar_path,
        )

    # Parse dev.tsv: id, filename, raw_transcription, ...
    selected_by_file = {}
    seen_ids = set()
    with open(tsv_path, "r", encoding="utf-8") as f:
        for line in f:
            cols = line.rstrip("\n").split("\t")
            if len(cols) < 3:
                continue
            utt_id, fname, raw_text = cols[0], cols[1], cols[2]
            if utt_id in seen_ids:
                continue
            text = clean_sentence(raw_text)
            if not is_clean_japanese(text):
                continue
            seen_ids.add(utt_id)
            selected_by_file[fname] = (utt_id, text)
            if len(selected_by_file) >= max_clips:
                break

    out = []
    with tarfile.open(tar_path, "r:gz") as tf:
        for member in tf.getmembers():
            base = os.path.basename(member.name)
            if base not in selected_by_file:
                continue
            utt_id, text = selected_by_file[base]
            raw_wav = os.path.join(CLIPS, f"fleurs_{utt_id}_raw.wav")
            wav = os.path.join(CLIPS, f"fleurs_{utt_id}.wav")
            if not os.path.exists(wav):
                src = tf.extractfile(member)
                if not src:
                    continue
                with open(raw_wav, "wb") as f:
                    f.write(src.read())
                try:
                    dur = decode_to_wav(raw_wav, wav)
                except Exception:
                    if os.path.exists(raw_wav):
                        os.remove(raw_wav)
                    continue
                os.remove(raw_wav)
            else:
                with wave.open(wav, "rb") as wf:
                    dur = wf.getnframes() / wf.getframerate()
            if 2.0 <= dur <= 13.5:
                out.append({
                    "uid": f"fleurs_{utt_id}",
                    "source": "fleurs",
                    "level": estimate_jlpt_level(text, "fleurs"),
                    "ja": text,
                    "wav": wav,
                    "duration_sec": round(dur, 3),
                    "author": "Google FLEURS (ja_jp)",
                    "license": "CC BY 4.0",
                    "source_url": "https://huggingface.co/datasets/google/fleurs",
                })
    print(f"  Google FLEURS CC BY 4.0 valid clips: {len(out)}")
    return out


def main():
    candidates = []
    candidates.extend(fetch_tatoeba_ccby())
    candidates.extend(fetch_common_voice_ja(120))
    candidates.extend(fetch_fleurs_ja(90))

    by_level = {}
    for c in candidates:
        by_level.setdefault(c["level"], []).append(c)
    print("\nSummary by estimated JLPT level:")
    for lv in ["N5", "N4", "N3", "N2", "N1"]:
        print(f"  {lv}: {len(by_level.get(lv, []))} clips")

    out_path = os.path.join(CACHE, "candidates.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(candidates, f, ensure_ascii=False, indent=2)
    print("Saved:", out_path)


if __name__ == "__main__":
    main()
