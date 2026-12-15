#!/usr/bin/env python3
"""
Fetch / extract all clips needed for the 40 scene-refactored courses:
  - 18 single-scene JVNV conversational courses (107 utterances)
  - 22 same-article / same-topic FLEURS cohesive mini-passages (113 utterances)
Also checks existing curated/*.json to collect already-verified rubyHtml & translations.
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
CURATED = os.path.join(ROOT, "scripts", "curated")
os.makedirs(CLIPS, exist_ok=True)

UA = {"User-Agent": "Mozilla/5.0 JCodeSceneRefactor/1.0"}

# 18 Single-Scene JVNV Courses (each strictly 1 concrete real-life scene, ordered chronologically/emotionally)
JVNV_SCENES = [
    ("n5_03_scene_food_dinner", "N5", [
        "happy_regular_05", "happy_regular_14", "happy_regular_45",
        "happy_regular_72", "happy_regular_74", "happy_free_09",
    ]),
    ("n5_04_scene_home_walk", "N5", [
        "anger_regular_19", "anger_regular_28", "happy_regular_68",
        "happy_regular_48", "happy_regular_47", "happy_regular_86",
    ]),
    ("n5_05_scene_outdoor_beach", "N5", [
        "happy_regular_50", "happy_regular_01", "happy_regular_55",
        "happy_regular_06", "happy_regular_09", "happy_free_06",
    ]),
    ("n5_06_scene_vacation_concert", "N5", [
        "happy_regular_82", "happy_regular_15", "surprise_regular_64",
        "surprise_regular_15", "happy_regular_84", "happy_regular_37",
    ]),
    ("n4_01_scene_shopping_bonus", "N4", [
        "happy_regular_83", "happy_free_05", "happy_regular_29",
        "surprise_regular_22", "happy_regular_12", "surprise_regular_90",
    ]),
    ("n4_02_scene_shopping_trouble", "N4", [
        "anger_regular_34", "anger_regular_35", "anger_regular_51",
        "disgust_regular_59", "fear_regular_48",
    ]),
    ("n4_03_scene_sports_win", "N4", [
        "happy_regular_71", "happy_regular_89", "happy_regular_79",
        "happy_regular_78", "happy_regular_36", "happy_regular_07",
    ]),
    ("n4_04_scene_sports_loss", "N4", [
        "sad_regular_25", "sad_regular_02", "sad_regular_17",
        "sad_regular_39", "sad_regular_53", "sad_free_03",
    ]),
    ("n4_05_scene_study_exam", "N4", [
        "happy_regular_81", "happy_regular_87", "happy_regular_21",
        "happy_regular_16", "happy_regular_34", "sad_regular_42",
    ]),
    ("n4_06_scene_romance_friends", "N4", [
        "happy_regular_30", "happy_regular_27", "happy_regular_25",
        "happy_regular_08", "happy_regular_17", "happy_regular_35",
    ]),
    ("n3_01_scene_relationship_rift", "N3", [
        "anger_regular_43", "sad_regular_37", "sad_regular_20",
        "sad_regular_19", "sad_regular_63", "sad_regular_60",
    ]),
    ("n3_02_scene_work_onboarding", "N3", [
        "happy_regular_77", "happy_regular_44", "happy_regular_62",
        "happy_regular_46", "surprise_regular_04", "happy_regular_42",
    ]),
    ("n3_03_scene_work_stress", "N3", [
        "sad_regular_43", "sad_regular_06", "sad_regular_18",
        "disgust_regular_10", "anger_regular_59", "sad_regular_49",
    ]),
    ("n3_04_scene_business_growth", "N3", [
        "happy_regular_04", "happy_regular_67", "happy_regular_59",
        "happy_regular_80", "happy_regular_40", "happy_regular_31",
    ]),
    ("n2_01_scene_health_recovery", "N2", [
        "sad_regular_50", "fear_regular_10", "fear_regular_23",
        "sad_regular_54", "happy_regular_85", "happy_regular_20",
    ]),
    ("n2_02_scene_disaster_safety", "N2", [
        "fear_regular_03", "fear_regular_34", "fear_regular_25",
        "fear_regular_21", "fear_regular_76", "fear_free_06",
    ]),
    ("n2_03_scene_entertainment_tech", "N2", [
        "happy_free_04", "surprise_regular_60", "surprise_regular_70",
        "surprise_regular_51", "surprise_regular_20", "surprise_regular_39",
    ]),
    ("n2_04_scene_neighbors_manners", "N2", [
        "disgust_free_07", "disgust_regular_57", "disgust_regular_26",
        "disgust_regular_58", "anger_regular_46", "anger_regular_40",
    ]),
]

# 22 Cohesive Same-Article / Same-Topic FLEURS Mini-Passages
FLEURS_SCENES = [
    # N3 (6)
    ("n3_05_fleurs_kruger_safari", "N3", [1638, 1992, 1594, 1617, 1643, 1707, 1676, 1668]),
    ("n3_06_fleurs_giza_pyramids", "N3", [1824, 1838, 1740, 1537, 1870, 1934]),
    ("n3_11_fleurs_hongkong_harbour", "N3", [1742, 1892, 1801, 2003]),
    ("n3_12_fleurs_auckland_beaches", "N3", [1646, 1944, 1965, 1851, 1560]),
    ("n3_13_fleurs_cooking_chemistry", "N3", [1664, 1803, 1672, 1545, 1894, 1728, 1792]),
    ("n3_14_fleurs_winter_driving", "N3", [1640, 1952, 1921, 1793, 1959]),
    # N2 (8)
    ("n2_05_fleurs_barcelona_mediterranean", "N2", [1813, 1619, 1715, 1602, 1695]),
    ("n2_06_fleurs_europe_schengen_cruise", "N2", [1817, 1911, 1865, 1968, 1592, 1888]),
    ("n2_09_fleurs_nordic_aurora", "N2", [1856, 1731, 1526, 1767, 2000]),
    ("n2_10_fleurs_travel_money_tips", "N2", [1979, 1597, 1774, 1829, 1963]),
    ("n2_11_fleurs_lions_tigers", "N2", [1737, 1977, 1855, 1680, 1913]),
    ("n2_12_fleurs_plants_ecology", "N2", [1746, 1867, 1942, 1745, 1635]),
    ("n2_13_fleurs_severe_weather", "N2", [1719, 1783, 1971, 2001]),
    ("n2_14_fleurs_photo_wifi_tech", "N2", [1685, 1846, 1533, 1969, 1811, 1850, 1529, 1554]),
    # N1 (8)
    ("n1_01_fleurs_dinosaur_feathers", "N1", [1972, 1998, 2005, 1546, 1842, 1750]),
    ("n1_02_fleurs_moon_telescopes", "N1", [1844, 1827, 1700, 1754, 1714, 1890]),
    ("n1_03_fleurs_ai_edu_blogs", "N1", [1517, 1901, 1522, 1881, 1990, 1639, 1852]),
    ("n1_04_fleurs_independence_doc", "N1", [1849, 1935, 1776, 1964]),
    ("n1_05_fleurs_french_revolution", "N1", [1637, 1845, 1524, 1939]),
    ("n1_06_fleurs_railway_history", "N1", [1809, 1562, 1593, 1889]),
    ("n1_07_fleurs_tibetan_yoga", "N1", [1595, 1540, 1780, 1863]),
    ("n1_08_fleurs_vatican_city", "N1", [1975, 1807, 1764, 1917]),
]


def fetch_bytes(url: str, timeout: int = 45) -> bytes:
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


def main():
    # Sanity check zero duplicates
    all_jvnv = [sid for _, _, sids in JVNV_SCENES for sid in sids]
    all_fleurs = [fid for _, _, fids in FLEURS_SCENES for fid in fids]
    assert len(all_jvnv) == len(set(all_jvnv)), "Duplicate JVNV script_id!"
    assert len(all_fleurs) == len(set(all_fleurs)), "Duplicate FLEURS id!"
    print(f"Planned clips: JVNV={len(all_jvnv)} (18 courses), FLEURS={len(all_fleurs)} (22 courses)")

    # 1. Load existing clip catalogs
    existing_jvnv = {}
    for fn in ["jvnv_selected_120.json", "jvnv_phase_c_extra.json"]:
        p = os.path.join(CACHE, fn)
        if os.path.exists(p):
            for c in json.load(open(p, encoding="utf-8")):
                if os.path.exists(c["wav"]):
                    existing_jvnv[c["script_id"]] = c

    existing_fleurs = {}
    for fn in ["fleurs_catalog.json", "fleurs_test_catalog.json"]:
        p = os.path.join(CACHE, fn)
        if os.path.exists(p):
            for c in json.load(open(p, encoding="utf-8")):
                if os.path.exists(c["wav"]):
                    existing_fleurs[c["uid"]] = c

    # 2. Load raw JVNV metadata (all 477 scripts)
    avail_spk = {}
    for spk in ["F1", "F2", "M1", "M2"]:
        for fn in json.load(open(os.path.join(CACHE, f"jvnv_files_{spk}.json"), encoding="utf-8")):
            stem = os.path.splitext(os.path.basename(fn))[0]
            parts = stem.split("_", 1)
            sid = parts[1] if len(parts) > 1 and parts[0] in ("F1", "F2", "M1", "M2") else stem
            avail_spk.setdefault(sid, []).append(spk)

    jvnv_text_map = {}
    for line in open(os.path.join(CACHE, "jvnv_transcription_no_nv.csv"), encoding="utf-8"):
        if "|" in line:
            sid, txt = line.strip().split("|", 1)
            jvnv_text_map[sid.strip()] = txt.strip()

    # Fetch missing JVNV clips (3 threads)
    missing_jvnv = []
    pref_order = ["F1", "M1", "F2", "M2"]
    for idx, sid in enumerate(all_jvnv):
        if sid in existing_jvnv:
            continue
        assert sid in jvnv_text_map and sid in avail_spk, f"Unknown JVNV {sid}"
        spks = sorted(avail_spk[sid])
        pref = pref_order[idx % 4]
        spk = pref if pref in spks else spks[0]
        missing_jvnv.append((sid, spk, jvnv_text_map[sid]))

    print(f"JVNV cached: {len(all_jvnv) - len(missing_jvnv)}, to download: {len(missing_jvnv)}")

    def dl_jvnv(item):
        sid, spk, txt = item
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
            "emotion": sid.split("_")[0],
            "source": "jvnv",
            "ja": txt,
            "char_len": len(txt),
            "wav": wav,
            "duration_sec": round(dur, 3),
            "author": f"JVNV Corpus (University of Tokyo · 声优 {spk})",
            "license": "CC BY-SA 4.0",
            "source_url": "https://huggingface.co/datasets/litagin/jvnv_corpus_v1_no_nv",
        }

    if missing_jvnv:
        with ThreadPoolExecutor(max_workers=3) as ex:
            futs = [ex.submit(dl_jvnv, item) for item in missing_jvnv]
            for f in as_completed(futs):
                rec = f.result()
                existing_jvnv[rec["script_id"]] = rec
        print(f"  Downloaded {len(missing_jvnv)} JVNV clips successfully!")

    # 3. Extract any missing FLEURS clips from local tarballs
    missing_fleurs_ids = {fid for fid in all_fleurs if f"fleurs_{fid}" not in existing_fleurs}
    print(f"FLEURS cached: {len(all_fleurs) - len(missing_fleurs_ids)}, to extract locally: {len(missing_fleurs_ids)}")

    if missing_fleurs_ids:
        for split, tsv_name, tar_name in [
            ("dev", "fleurs_dev.tsv", "fleurs_dev.tar.gz"),
            ("test", "fleurs_test.tsv", "fleurs_test.tar.gz"),
        ]:
            file_map = {}
            for line in open(os.path.join(CACHE, tsv_name), encoding="utf-8"):
                cols = line.rstrip("\n").split("\t")
                if len(cols) < 3:
                    continue
                fid = int(cols[0])
                if fid in missing_fleurs_ids and fid not in [v[0] for v in file_map.values()]:
                    file_map[cols[1]] = (fid, clean_sentence(cols[2]))
            if not file_map:
                continue
            tar_path = os.path.join(CACHE, tar_name)
            with tarfile.open(tar_path, "r:gz") as tf:
                for member in tf.getmembers():
                    base = os.path.basename(member.name)
                    if base not in file_map:
                        continue
                    fid, text = file_map[base]
                    uid = f"fleurs_{fid}"
                    wav = os.path.join(CLIPS, f"{uid}.wav")
                    src = tf.extractfile(member)
                    raw_wav = os.path.join(CLIPS, f"{uid}_raw.wav")
                    with open(raw_wav, "wb") as f:
                        f.write(src.read())
                    dur = decode_to_wav(raw_wav, wav)
                    os.remove(raw_wav)
                    existing_fleurs[uid] = {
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
                    missing_fleurs_ids.discard(fid)
        assert not missing_fleurs_ids, f"Still missing FLEURS IDs: {missing_fleurs_ids}"
        print("  Extracted all missing FLEURS clips locally!")

    # Save unified clip catalog for scene refactor
    catalog = {}
    for sid in all_jvnv:
        catalog[sid] = existing_jvnv[sid]
    for fid in all_fleurs:
        uid = f"fleurs_{fid}"
        catalog[uid] = existing_fleurs[uid]

    with open(os.path.join(CACHE, "scene_refactor_clips.json"), "w", encoding="utf-8") as f:
        json.dump(catalog, f, ensure_ascii=False, indent=2)

    # 4. Harvest already-verified (rubyHtml, translation) from existing curated/*.json
    verified_map = {}
    for fn in os.listdir(CURATED):
        if not fn.endswith(".json") or "stories" in fn:
            continue
        data = json.load(open(os.path.join(CURATED, fn), encoding="utf-8"))
        for c in data:
            for item in c.get("items", []):
                key, ruby, trans = item
                if key in catalog:
                    ja = catalog[key]["ja"]
                    stripped = re.sub(r"<ruby>(.*?)<rt>.*?</rt></ruby>", r"\1", ruby)
                    stripped = re.sub(r"<[^>]+>", "", stripped)
                    if stripped == ja:
                        verified_map[key] = (ruby, trans)

    need_curate = [k for k in catalog if k not in verified_map]
    print(f"Already have verified ruby+translation: {len(verified_map)}/{len(catalog)}")
    print(f"Net-new sentences needing ruby+translation: {len(need_curate)}")

    with open(os.path.join(CACHE, "scene_verified_reuse.json"), "w", encoding="utf-8") as f:
        json.dump(verified_map, f, ensure_ascii=False, indent=2)

    with open(os.path.join(CACHE, "scene_need_curate.txt"), "w", encoding="utf-8") as f:
        for k in need_curate:
            f.write(f"{k}\t{catalog[k]['ja']}\n")


if __name__ == "__main__":
    main()
