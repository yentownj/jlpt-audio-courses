#!/usr/bin/env python3
"""
Step 1: Fetch & catalog strictly commercial-licensed 100% native Japanese corpora:
  1. Tatoeba explicit CC BY 4.0 (author: fal, verified Japanese Level 5 Native)
  2. University of Tokyo JVNV (litagin/jvnv_corpus_v1_no_nv, CC BY-SA 4.0, 4 pro VAs F1/F2/M1/M2)
  3. Google FLEURS ja_jp dev split (CC BY 4.0, certified native speakers)
  4. LibriVox Public Domain Japanese audiobooks + Aozora Bunko Public Domain texts:
       - Gongitsune (Nankichi Niimi, gongitsune_um_librivox)
       - Toshisyun (Ryunosuke Akutagawa, toshisyun_um_librivox)

All raw downloads stay in gitignored cache/.
"""
import json
import os
import re
import subprocess
import tarfile
import urllib.request
import wave

ROOT = "/Volumes/UDrive/ToolYoYo/jlpt-audio-courses"
CACHE = os.path.join(ROOT, "cache")
CLIPS = os.path.join(CACHE, "clips")
LIBRIVOX = os.path.join(CACHE, "librivox")
os.makedirs(CLIPS, exist_ok=True)
os.makedirs(LIBRIVOX, exist_ok=True)

UA = {"User-Agent": "Mozilla/5.0 JCodeCoursePipeline/2.0"}


def fetch_bytes(url: str, timeout: int = 30) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=timeout) as r:
        return r.read()


def download_if_missing(url: str, dst: str, timeout: int = 60) -> str:
    if os.path.exists(dst) and os.path.getsize(dst) > 1000:
        return dst
    data = fetch_bytes(url, timeout=timeout)
    with open(dst, "wb") as f:
        f.write(data)
    return dst


def decode_to_wav(src_path: str, dst_wav: str, sample_rate: int = 22050) -> float:
    if not os.path.exists(dst_wav) or os.path.getsize(dst_wav) < 1000:
        subprocess.run(
            ["afconvert", "-f", "WAVE", "-d", f"LEI16@{sample_rate}", "-c", "1", src_path, dst_wav],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    with wave.open(dst_wav, "rb") as wf:
        return wf.getnframes() / wf.getframerate()


def clean_sentence(text: str) -> str:
    t = text.strip()
    t = re.sub(r"([。！？])\.+$", r"\1", t)
    t = re.sub(r"\.+$", "。", t)
    t = re.sub(r"\s+", "", t)
    return t


def is_clean_japanese(text: str, min_len: int = 4, max_len: int = 100) -> bool:
    t = text.strip()
    if len(t) < min_len or len(t) > max_len:
        return False
    if not re.search(r"[\u3040-\u309f\u30a0-\u30ff]", t):
        return False
    # Exclude sensitive/violent/disturbing topics
    if re.search(
        r"[<>{}\[\]|\\/*#@_]|ホロコースト|ナチス|自殺|殺人|戦争|テロ|虐待|性的|処刑|拷問|死刑",
        t,
    ):
        return False
    return True


def catalog_tatoeba() -> list[dict]:
    print("== 1. Cataloging Tatoeba (fal, CC BY 4.0) ==")
    cand_path = os.path.join(CACHE, "candidates.json")
    with open(cand_path, encoding="utf-8") as f:
        cands = json.load(f)
    out = []
    for c in cands:
        if c.get("source") == "tatoeba" and c.get("license") == "CC BY 4.0" and os.path.exists(c["wav"]):
            out.append(c)
    with open(os.path.join(CACHE, "tatoeba_catalog.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"  Tatoeba (fal) valid native clips: {len(out)}")
    return out


def catalog_jvnv() -> list[dict]:
    print("== 2. Cataloging JVNV (University of Tokyo, CC BY-SA 4.0) ==")
    csv_path = os.path.join(CACHE, "jvnv_transcription_no_nv.csv")
    download_if_missing(
        "https://huggingface.co/datasets/litagin/jvnv_corpus_v1_no_nv/resolve/main/transcription_no_nv.csv",
        csv_path,
    )
    speaker_files = {}
    for spk in ["F1", "F2", "M1", "M2"]:
        mpath = os.path.join(CACHE, f"jvnv_files_{spk}.json")
        if not os.path.exists(mpath):
            raw = fetch_bytes(
                f"https://huggingface.co/api/datasets/litagin/jvnv_corpus_v1_no_nv/tree/main/{spk}"
            )
            arr = [x["path"] for x in json.loads(raw.decode("utf-8"))]
            with open(mpath, "w", encoding="utf-8") as f:
                json.dump(arr, f)
        with open(mpath, encoding="utf-8") as f:
            speaker_files[spk] = set(json.load(f))

    allowed_emotions = {"happy", "surprise", "sad"}
    catalog = []
    with open(csv_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if "|" not in line:
                continue
            sid, txt = line.split("|", 1)
            emo = sid.split("_")[0]
            if emo not in allowed_emotions:
                continue
            txt = clean_sentence(txt)
            if not is_clean_japanese(txt, min_len=8, max_len=65):
                continue
            # Exclude overly dark sad scripts
            if emo == "sad" and re.search(r"亡くなった|悲報|死|精神疾患|自殺|倒産|イジメ|遺書|葬式", txt):
                continue
            avail = []
            for spk in ["F1", "F2", "M1", "M2"]:
                rel = f"{spk}/{spk}_{sid}.wav"
                if rel in speaker_files[spk]:
                    avail.append(spk)
            if not avail:
                continue
            catalog.append(
                {
                    "script_id": sid,
                    "emotion": emo,
                    "ja": txt,
                    "char_len": len(txt),
                    "speakers": avail,
                    "license": "CC BY-SA 4.0",
                    "source_url": "https://huggingface.co/datasets/litagin/jvnv_corpus_v1_no_nv",
                }
            )
    with open(os.path.join(CACHE, "jvnv_catalog.json"), "w", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, indent=2)
    print(f"  JVNV clean conversational scripts: {len(catalog)}")
    return catalog


def catalog_fleurs_dev() -> list[dict]:
    print("== 3. Extracting & Cataloging all Google FLEURS ja_jp dev (CC BY 4.0) ==")
    tsv_path = os.path.join(CACHE, "fleurs_dev.tsv")
    tar_path = os.path.join(CACHE, "fleurs_dev.tar.gz")
    download_if_missing(
        "https://huggingface.co/datasets/google/fleurs/resolve/main/data/ja_jp/dev.tsv",
        tsv_path,
    )
    if not os.path.exists(tar_path):
        print("  Downloading fleurs_dev.tar.gz...")
        urllib.request.urlretrieve(
            "https://huggingface.co/datasets/google/fleurs/resolve/main/data/ja_jp/audio/dev.tar.gz",
            tar_path,
        )

    selected_by_file = {}
    seen_ids = set()
    with open(tsv_path, encoding="utf-8") as f:
        for line in f:
            cols = line.rstrip("\n").split("\t")
            if len(cols) < 3:
                continue
            utt_id, fname, raw_text = cols[0], cols[1], cols[2]
            if utt_id in seen_ids:
                continue
            text = clean_sentence(raw_text)
            if not is_clean_japanese(text, min_len=14, max_len=105):
                continue
            seen_ids.add(utt_id)
            selected_by_file[fname] = (utt_id, text)

    out = []
    with tarfile.open(tar_path, "r:gz") as tf:
        for member in tf.getmembers():
            base = os.path.basename(member.name)
            if base not in selected_by_file:
                continue
            utt_id, text = selected_by_file[base]
            wav = os.path.join(CLIPS, f"fleurs_{utt_id}.wav")
            if not os.path.exists(wav):
                src = tf.extractfile(member)
                if not src:
                    continue
                raw_wav = os.path.join(CLIPS, f"fleurs_{utt_id}_raw.wav")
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
            if 2.2 <= dur <= 16.0:
                out.append(
                    {
                        "uid": f"fleurs_{utt_id}",
                        "source": "fleurs",
                        "ja": text,
                        "char_len": len(text),
                        "wav": wav,
                        "duration_sec": round(dur, 3),
                        "author": "Google FLEURS (ja_jp)",
                        "license": "CC BY 4.0",
                        "source_url": "https://huggingface.co/datasets/google/fleurs",
                    }
                )
    out.sort(key=lambda x: x["char_len"])
    with open(os.path.join(CACHE, "fleurs_catalog.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"  Google FLEURS dev valid clips: {len(out)}")
    return out


def fetch_librivox_and_aozora():
    print("== 4. Fetching LibriVox Public Domain stories + Aozora Bunko texts ==")
    # Gongitsune (chapters 2, 3, 4, 5 are ideal 80s-177s lengths!)
    # Toshisyun (chapters 1, 2 are ideal ~192s-257s lengths!)
    downloads = [
        ("gongitsune_aozora.html", "https://www.aozora.gr.jp/cards/000121/files/628_14895.html"),
        ("toshisyun_aozora.html", "https://www.aozora.gr.jp/cards/000879/files/43015_17432.html"),
        ("gongitsune_02_niimi.mp3", "https://archive.org/download/gongitsune_um_librivox/gongitsune_02_niimi.mp3"),
        ("gongitsune_03_niimi.mp3", "https://archive.org/download/gongitsune_um_librivox/gongitsune_03_niimi.mp3"),
        ("gongitsune_04_niimi.mp3", "https://archive.org/download/gongitsune_um_librivox/gongitsune_04_niimi.mp3"),
        ("gongitsune_05_niimi.mp3", "https://archive.org/download/gongitsune_um_librivox/gongitsune_05_niimi.mp3"),
        ("toshisyun_01_akutagawa.mp3", "https://archive.org/download/toshisyun_um_librivox/toshisyun_01_akutagawa.mp3"),
        ("toshisyun_02_akutagawa.mp3", "https://archive.org/download/toshisyun_um_librivox/toshisyun_02_akutagawa.mp3"),
    ]
    for fname, url in downloads:
        dst = os.path.join(LIBRIVOX, fname)
        existed = os.path.exists(dst)
        download_if_missing(url, dst, timeout=90)
        size_kb = os.path.getsize(dst) / 1024
        if fname.endswith(".mp3"):
            wav_dst = dst.replace(".mp3", ".wav")
            dur = decode_to_wav(dst, wav_dst)
            print(f"  {fname:28s} | {'cached' if existed else 'fetched'} | {size_kb:6.1f} KB | {dur:5.1f}s")
        else:
            print(f"  {fname:28s} | {'cached' if existed else 'fetched'} | {size_kb:6.1f} KB")


def main():
    catalog_tatoeba()
    catalog_jvnv()
    catalog_fleurs_dev()
    fetch_librivox_and_aozora()
    print("\nStep 1 complete.")


if __name__ == "__main__":
    main()
