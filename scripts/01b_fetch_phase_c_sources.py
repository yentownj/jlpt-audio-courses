#!/usr/bin/env python3
"""
Phase C Step 1: Fetch expanded commercial-licensed native corpora:
  1. Google FLEURS ja_jp test split (CC BY 4.0) -> extract all clean unique utterances
  2. LibriVox Public Domain chapters (14 chapters across 4 classic Japanese works):
       - gongitsune_01_niimi, gongitsune_06_niimi
       - toshisyun_03..06_akutagawa
       - akairosokutoningyo_01..04_ogawa
       - goodbye_01..04_dazai
  3. Remaining 84 clean unused JVNV scripts (CC BY-SA 4.0) with 3-thread retry backoff
"""
import json
import os
import re
import subprocess
import tarfile
import time
import urllib.request
import wave
from concurrent.futures import ThreadPoolExecutor, as_completed

ROOT = "/Volumes/UDrive/ToolYoYo/jlpt-audio-courses"
CACHE = os.path.join(ROOT, "cache")
CLIPS = os.path.join(CACHE, "clips")
LIBRIVOX = os.path.join(CACHE, "librivox")
os.makedirs(CLIPS, exist_ok=True)
os.makedirs(LIBRIVOX, exist_ok=True)

UA = {"User-Agent": "Mozilla/5.0 JCodeCoursePipeline/3.0"}


def fetch_bytes(url: str, timeout: int = 60) -> bytes:
    last_err = None
    for attempt in range(4):
        try:
            req = urllib.request.Request(url, headers=UA)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:
            last_err = e
            time.sleep(1.2 * (attempt + 1))
    raise last_err


def download_stream(url: str, dst: str) -> None:
    if os.path.exists(dst) and os.path.getsize(dst) > 10000:
        return
    tmp = dst + ".part"
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=180) as r, open(tmp, "wb") as f:
        while True:
            chunk = r.read(1024 * 256)
            if not chunk:
                break
            f.write(chunk)
    os.replace(tmp, dst)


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
    t = re.sub(r"^\.+", "", t)
    t = re.sub(r"([。！？])\.+$", r"\1", t)
    t = re.sub(r"\.+$", "。", t)
    t = re.sub(r"\s+", "", t)
    return t


def is_clean_japanese(text: str, min_len: int = 12, max_len: int = 105) -> bool:
    t = text.strip()
    if len(t) < min_len or len(t) > max_len:
        return False
    if not re.search(r"[\u3040-\u309f\u30a0-\u30ff]", t):
        return False
    if re.search(
        r"[<>{}\[\]|\\/*#@_]|ホロコースト|ナチス|自殺|殺人|戦争|テロ|虐待|性的|処刑|拷問|死刑|爆弾|殺害|遺体|受刑者|死者|負傷|暗殺|射殺|略奪|襲撃|ハラスメント|ガン|末期",
        t,
    ):
        return False
    return True


def fetch_fleurs_test() -> list[dict]:
    print("== 1. Fetching Google FLEURS ja_jp test split (CC BY 4.0) ==")
    tsv_path = os.path.join(CACHE, "fleurs_test.tsv")
    tar_path = os.path.join(CACHE, "fleurs_test.tar.gz")
    if not os.path.exists(tsv_path):
        with open(tsv_path, "wb") as f:
            f.write(fetch_bytes("https://huggingface.co/datasets/google/fleurs/resolve/main/data/ja_jp/test.tsv"))
    if not os.path.exists(tar_path) or os.path.getsize(tar_path) < 100_000_000:
        print("  Downloading fleurs_test.tar.gz (~428 MB)...")
        download_stream(
            "https://huggingface.co/datasets/google/fleurs/resolve/main/data/ja_jp/audio/test.tar.gz",
            tar_path,
        )
        print(f"  Downloaded fleurs_test.tar.gz ({os.path.getsize(tar_path)/1024/1024:.1f} MB)")

    # Skip utt_ids already in dev
    existing_dev = set()
    dev_cat_path = os.path.join(CACHE, "fleurs_catalog.json")
    if os.path.exists(dev_cat_path):
        with open(dev_cat_path, encoding="utf-8") as f:
            existing_dev = {x["uid"] for x in json.load(f)}

    selected_by_file = {}
    seen_ids = set()
    with open(tsv_path, encoding="utf-8") as f:
        for line in f:
            cols = line.rstrip("\n").split("\t")
            if len(cols) < 3:
                continue
            utt_id, fname, raw_text = cols[0], cols[1], cols[2]
            uid = f"fleurs_{utt_id}"
            if uid in existing_dev or utt_id in seen_ids:
                continue
            text = clean_sentence(raw_text)
            if not is_clean_japanese(text, min_len=14, max_len=95):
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
            uid = f"fleurs_{utt_id}"
            wav = os.path.join(CLIPS, f"{uid}.wav")
            if not os.path.exists(wav):
                src = tf.extractfile(member)
                if not src:
                    continue
                raw_wav = os.path.join(CLIPS, f"{uid}_raw.wav")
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
                        "uid": uid,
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
    with open(os.path.join(CACHE, "fleurs_test_catalog.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"  FLEURS test clean unique clips: {len(out)}")
    return out


def fetch_librivox_phase_c():
    print("== 2. Fetching 14 Phase-C LibriVox Public Domain chapters ==")
    chapters = [
        ("gongitsune_01_niimi.mp3", "https://archive.org/download/gongitsune_um_librivox/gongitsune_01_niimi.mp3"),
        ("gongitsune_06_niimi.mp3", "https://archive.org/download/gongitsune_um_librivox/gongitsune_06_niimi.mp3"),
        ("toshisyun_03_akutagawa.mp3", "https://archive.org/download/toshisyun_um_librivox/toshisyun_03_akutagawa.mp3"),
        ("toshisyun_04_akutagawa.mp3", "https://archive.org/download/toshisyun_um_librivox/toshisyun_04_akutagawa.mp3"),
        ("toshisyun_05_akutagawa.mp3", "https://archive.org/download/toshisyun_um_librivox/toshisyun_05_akutagawa.mp3"),
        ("toshisyun_06_akutagawa.mp3", "https://archive.org/download/toshisyun_um_librivox/toshisyun_06_akutagawa.mp3"),
        ("akairosokutoningyo_01_ogawa.mp3", "https://archive.org/download/akai_rosoku_um_librivox/akairosokutoningyo_01_ogawa.mp3"),
        ("akairosokutoningyo_02_ogawa.mp3", "https://archive.org/download/akai_rosoku_um_librivox/akairosokutoningyo_02_ogawa.mp3"),
        ("akairosokutoningyo_03_ogawa.mp3", "https://archive.org/download/akai_rosoku_um_librivox/akairosokutoningyo_03_ogawa.mp3"),
        ("akairosokutoningyo_04_ogawa.mp3", "https://archive.org/download/akai_rosoku_um_librivox/akairosokutoningyo_04_ogawa.mp3"),
        ("goodbye_01_dazai.mp3", "https://archive.org/download/good-bye_um_librivox/goodbye_01_dazai.mp3"),
        ("goodbye_02_dazai.mp3", "https://archive.org/download/good-bye_um_librivox/goodbye_02_dazai.mp3"),
        ("goodbye_03_dazai.mp3", "https://archive.org/download/good-bye_um_librivox/goodbye_03_dazai.mp3"),
        ("goodbye_04_dazai.mp3", "https://archive.org/download/good-bye_um_librivox/goodbye_04_dazai.mp3"),
    ]
    for fname, url in chapters:
        dst = os.path.join(LIBRIVOX, fname)
        existed = os.path.exists(dst) and os.path.getsize(dst) > 10000
        download_stream(url, dst)
        wav = dst.replace(".mp3", ".wav")
        dur = decode_to_wav(dst, wav)
        print(f"  {fname:32s} | {'cached' if existed else 'fetched'} | {dur:5.1f}s")


def fetch_remaining_jvnv():
    print("== 3. Fetching remaining clean unused JVNV clips (CC BY-SA 4.0) ==")
    with open(os.path.join(CACHE, "jvnv_catalog.json"), encoding="utf-8") as f:
        jcat = json.load(f)
    with open(os.path.join(CACHE, "jvnv_selected_120.json"), encoding="utf-8") as f:
        used = {x["script_id"] for x in json.load(f)}

    # Extra clean filter for remaining JVNV scripts (skip typos, grim illness/death/disaster/vampire)
    skip_pat = re.compile(
        r"あなに|こなに|女優さは|肺がん|末期|危篤|破滅|鬱病|水害|沈没|全損|落石|伝染病|合併症|餓え|貧困|葬儀|ヴァンパイア|女装|テレパシー|妖精|隔離|高脂血症|裏切|別居|別れた|フラれた|自己嫌悪|無力さ|絶望|惨敗|挫折|虚しい|停滞|茫然|浪人生"
    )
    candidates = []
    for entry in jcat:
        if entry["script_id"] in used:
            continue
        if skip_pat.search(entry["ja"]):
            continue
        candidates.append(entry)

    # Sort by char_len (shorter -> N5/N4, longer -> N3)
    candidates.sort(key=lambda x: (x["char_len"], x["script_id"]))
    print(f"  Clean unused JVNV candidates: {len(candidates)}")

    pref_order = ["F1", "M1", "F2", "M2"]
    tasks = []
    for idx, entry in enumerate(candidates):
        avail = entry["speakers"]
        pref = pref_order[idx % 4]
        spk = pref if pref in avail else avail[idx % len(avail)]
        tasks.append((entry["script_id"], spk, entry))

    def fetch_one(item):
        sid, spk, entry = item
        uid = f"jvnv_{spk}_{sid}"
        wav = os.path.join(CLIPS, f"{uid}.wav")
        if not os.path.exists(wav) or os.path.getsize(wav) < 1000:
            url = f"https://huggingface.co/datasets/litagin/jvnv_corpus_v1_no_nv/resolve/main/{spk}/{spk}_{sid}.wav"
            raw_wav = os.path.join(CLIPS, f"{uid}_raw.wav")
            data = fetch_bytes(url, timeout=30)
            with open(raw_wav, "wb") as f:
                f.write(data)
            decode_to_wav(raw_wav, wav)
            os.remove(raw_wav)
        with wave.open(wav, "rb") as wf:
            dur = wf.getnframes() / wf.getframerate()
        return {
            "uid": uid,
            "script_id": sid,
            "speaker": spk,
            "emotion": entry["emotion"],
            "source": "jvnv",
            "ja": entry["ja"],
            "char_len": len(entry["ja"]),
            "wav": wav,
            "duration_sec": round(dur, 3),
            "author": f"JVNV Corpus (University of Tokyo · 声优 {spk})",
            "license": "CC BY-SA 4.0",
            "source_url": "https://huggingface.co/datasets/litagin/jvnv_corpus_v1_no_nv",
        }

    results = []
    with ThreadPoolExecutor(max_workers=3) as ex:
        futs = [ex.submit(fetch_one, t) for t in tasks]
        for f in as_completed(futs):
            results.append(f.result())

    results.sort(key=lambda x: (x["char_len"], x["script_id"]))
    out_path = os.path.join(CACHE, "jvnv_phase_c_extra.json")
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=2)
    print(f"  Downloaded & decoded {len(results)} extra JVNV WAV clips!")


def main():
    fetch_fleurs_test()
    fetch_librivox_phase_c()
    fetch_remaining_jvnv()
    print("\nPhase C Step 1 fetch complete.")


if __name__ == "__main__":
    main()
