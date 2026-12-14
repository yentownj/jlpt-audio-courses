#!/usr/bin/env python3
"""
Step 4: Encode & Package all 40 Phase-A 100% Native Japanese Courses:
  - 6 N5 (2 Tatoeba fal + 4 JVNV pro VAs)
  - 10 N4 (10 JVNV pro VAs)
  - 10 N3 (6 JVNV pro VAs + 4 LibriVox Gongitsune stories)
  - 8 N2 (6 Google FLEURS + 2 LibriVox Toshisyun stories)
  - 6 N1 (6 Google FLEURS)

Uniform audio spec:
  - 22050Hz mono PCM processing -> -17 dBFS RMS loudness normalization + soft peak ceiling
  - 450ms inter-sentence pause for concatenated packs
  - 56kbps AAC-LC .m4a via native macOS afconvert
  - Backward-compatible index.json & packs/*.json + complete LICENSE-ATTRIBUTIONS.md
"""
import json
import math
import os
import struct
import subprocess
import tempfile
import wave

ROOT = "/Volumes/UDrive/ToolYoYo/jlpt-audio-courses"
CACHE = os.path.join(ROOT, "cache")
LIB_DIR = os.path.join(CACHE, "librivox")
CURATED_DIR = os.path.join(ROOT, "scripts", "curated")
DATA = os.path.join(ROOT, "data")
PACKS_DIR = os.path.join(DATA, "packs")
AUDIO_DIR = os.path.join(DATA, "audio")

os.makedirs(PACKS_DIR, exist_ok=True)
os.makedirs(AUDIO_DIR, exist_ok=True)

SAMPLE_RATE = 22050
GAP_MS = 450
AAC_BITRATE = "56000"


def load_wav_samples(wav_path: str) -> list[int]:
    with wave.open(wav_path, "rb") as wf:
        assert wf.getframerate() == SAMPLE_RATE and wf.getnchannels() == 1, f"Bad WAV format: {wav_path}"
        raw = wf.readframes(wf.getnframes())
    return list(struct.unpack(f"<{len(raw)//2}h", raw))


def normalize_samples(samples: list[int], target_rms: float = 0.14) -> list[int]:
    if not samples:
        return []
    cur_rms = math.sqrt(sum(s * s for s in samples) / max(1, len(samples))) / 32768.0
    if cur_rms < 1e-4:
        return samples
    gain = min(target_rms / cur_rms, 8.0)
    peak = max(abs(s) for s in samples) / 32768.0
    if peak * gain > 0.92:
        gain = 0.92 / max(peak, 1e-4)
    return [max(-32767, min(32767, int(round(s * gain)))) for s in samples]


def load_trim_normalize(wav_path: str) -> list[int]:
    samples = load_wav_samples(wav_path)
    if not samples:
        return []
    win = int(SAMPLE_RATE * 0.02)
    pad = int(SAMPLE_RATE * 0.07)
    thresh = 420.0
    start = 0
    for i in range(0, len(samples) - win, win):
        rms = math.sqrt(sum(s * s for s in samples[i : i + win]) / win)
        if rms > thresh:
            start = max(0, i - pad)
            break
    end = len(samples)
    for i in range(len(samples) - win, start, -win):
        rms = math.sqrt(sum(s * s for s in samples[i : i + win]) / win)
        if rms > thresh:
            end = min(len(samples), i + win + pad)
            break
    trimmed = samples[start:end] if end > start else samples
    return normalize_samples(trimmed)


def apply_edge_fade(samples: list[int], fade_ms: int = 25) -> list[int]:
    n = min(int(SAMPLE_RATE * fade_ms / 1000), len(samples) // 4)
    if n <= 0:
        return samples
    out = list(samples)
    for i in range(n):
        w = i / n
        out[i] = int(round(out[i] * w))
        out[-1 - i] = int(round(out[-1 - i] * w))
    return out


def encode_m4a(samples: list[int], m4a_path: str) -> int:
    with tempfile.TemporaryDirectory() as tmp:
        tmp_wav = os.path.join(tmp, "out.wav")
        with wave.open(tmp_wav, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(SAMPLE_RATE)
            wf.writeframes(struct.pack(f"<{len(samples)}h", *samples))
        subprocess.run(
            ["afconvert", "-f", "m4af", "-d", "aac", "-b", AAC_BITRATE, tmp_wav, m4a_path],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    return os.path.getsize(m4a_path)


def main():
    # Load clip maps (Phase A + Phase C)
    clip_map = {}
    with open(os.path.join(CACHE, "tatoeba_catalog.json"), encoding="utf-8") as f:
        for c in json.load(f):
            clip_map[c["uid"]] = c
    for fn in ["fleurs_catalog.json", "fleurs_test_catalog.json"]:
        p = os.path.join(CACHE, fn)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                for c in json.load(f):
                    clip_map[c["uid"]] = c
    for fn in ["jvnv_selected_120.json", "jvnv_phase_c_extra.json"]:
        p = os.path.join(CACHE, fn)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                for c in json.load(f):
                    clip_map[c["script_id"]] = c

    # Load curated definitions (Phase A + Phase C)
    concat_courses = []
    for fn in [
        "curated_n5_n4.json",
        "curated_n3_n2_n1.json",
        "curated_phase_c_jvnv_12.json",
        "curated_phase_c_fleurs_n3n2_18.json",
        "curated_phase_c_fleurs_n1_16.json",
    ]:
        p = os.path.join(CURATED_DIR, fn)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                concat_courses.extend(json.load(f))

    story_courses = []
    for fn in [
        "curated_stories.json",
        "curated_phase_c_stories_a7.json",
        "curated_phase_c_stories_b7.json",
    ]:
        p = os.path.join(CURATED_DIR, fn)
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                story_courses.extend(json.load(f))

    # Clean stale pack & audio files (e.g., removed Common Voice packs)
    expected_ids = {c["id"] for c in concat_courses} | {c["id"] for c in story_courses}
    for folder, ext in [(PACKS_DIR, ".json"), (AUDIO_DIR, ".m4a")]:
        for fname in os.listdir(folder):
            if fname.endswith(ext):
                cid = fname[: -len(ext)]
                if cid not in expected_ids:
                    os.remove(os.path.join(folder, fname))
                    print(f"Removed obsolete file: {fname}")

    gap_samples = [0] * int(SAMPLE_RATE * GAP_MS / 1000)
    built_records = []

    # 1. Build 34 concatenated courses
    for course in concat_courses:
        cid = course["id"]
        all_samples = []
        sentences = []
        authors = []
        licenses = []
        source_urls = []
        speakers_used = []
        cursor = 0

        for idx, (key, ruby_html, translation) in enumerate(course["items"]):
            cand = clip_map.get(key)
            if not cand:
                raise RuntimeError(f"Missing clip '{key}' for course {cid}")
            norm = load_trim_normalize(cand["wav"])
            start_ms = int(round(cursor * 1000 / SAMPLE_RATE))
            cursor += len(norm)
            end_ms = int(round(cursor * 1000 / SAMPLE_RATE))
            all_samples.extend(norm)
            if idx < len(course["items"]) - 1:
                all_samples.extend(gap_samples)
                cursor += len(gap_samples)

            sentences.append(
                {
                    "index": idx,
                    "startMs": start_ms,
                    "endMs": end_ms,
                    "ja": cand["ja"],
                    "rubyHtml": ruby_html,
                    "translation": translation,
                }
            )
            if cand.get("speaker") and cand["speaker"] not in speakers_used:
                speakers_used.append(cand["speaker"])
            auth = (
                "JVNV Corpus (University of Tokyo, F1/F2/M1/M2)"
                if cand["source"] == "jvnv"
                else cand["author"]
            )
            if auth not in authors:
                authors.append(auth)
            if cand["license"] not in licenses:
                licenses.append(cand["license"])
            if cand["source_url"] not in source_urls:
                source_urls.append(cand["source_url"])

        total_ms = int(round(cursor * 1000 / SAMPLE_RATE))
        m4a_path = os.path.join(AUDIO_DIR, f"{cid}.m4a")
        audio_bytes = encode_m4a(all_samples, m4a_path)

        source_type = "tatoebaPack" if course["track"] == "basics" else "librivoxStory"
        changes_note = (
            "Filtered natural utterances, trimmed silence, normalized loudness (-17 dBFS), "
            "concatenated with 450ms pauses and encoded to 56kbps AAC M4A."
        )
        attribution = {
            "author": " / ".join(authors),
            "license": " & ".join(licenses),
            "sourceUrl": source_urls[0] if source_urls else "",
            "changes": changes_note,
        }
        speaker_info = course["speakerInfo"]
        if speakers_used:
            speaker_info = f"专业日本声优 · {'/'.join(speakers_used)}"

        pack_json = {
            "id": cid,
            "sourceType": source_type,
            "level": course["level"],
            "track": course["track"],
            "voiceType": course["voiceType"],
            "speakerInfo": speaker_info,
            "category": course["category"],
            "tags": course.get("tags", []),
            "date": "真人原声",
            "titleJa": course["titleJa"],
            "titleTranslated": course["titleTranslated"],
            "summary": course["summary"],
            "audioPath": f"audio/{cid}.m4a",
            "audioBytes": audio_bytes,
            "durationMs": total_ms,
            "attribution": attribution,
            "sentences": sentences,
            "vocab": course["vocab"],
        }
        with open(os.path.join(PACKS_DIR, f"{cid}.json"), "w", encoding="utf-8") as f:
            json.dump(pack_json, f, ensure_ascii=False, indent=2)
        built_records.append(pack_json)
        print(f"Built {cid:30s} | {course['level']} | {course['track']:14s} | {len(sentences):2d} sents | {total_ms/1000:5.1f}s | {audio_bytes/1024:5.1f} KB")

    # 2. Build 6 LibriVox connected story courses
    for story in story_courses:
        cid = story["id"]
        wav_path = os.path.join(LIB_DIR, story["wavFile"])
        raw_samples = load_wav_samples(wav_path)
        total_wav_sec = len(raw_samples) / SAMPLE_RATE

        cues = story["cues"]
        clip_start_sec = max(0.0, cues[0][0] - 0.12)
        clip_end_sec = min(total_wav_sec, cues[-1][1] + 0.25)

        start_idx = int(round(clip_start_sec * SAMPLE_RATE))
        end_idx = int(round(clip_end_sec * SAMPLE_RATE))
        sliced = apply_edge_fade(normalize_samples(raw_samples[start_idx:end_idx]), fade_ms=25)
        total_ms = int(round(len(sliced) * 1000 / SAMPLE_RATE))

        sentences = []
        prev_end = 0
        for idx, (st_s, en_s, ja, ruby_html, translation) in enumerate(cues):
            st_ms = max(prev_end, int(round((st_s - clip_start_sec) * 1000)))
            en_ms = min(total_ms, int(round((en_s - clip_start_sec) * 1000)))
            if en_ms <= st_ms:
                en_ms = min(total_ms, st_ms + 300)
            prev_end = en_ms
            sentences.append(
                {
                    "index": idx,
                    "startMs": st_ms,
                    "endMs": en_ms,
                    "ja": ja,
                    "rubyHtml": ruby_html,
                    "translation": translation,
                }
            )

        m4a_path = os.path.join(AUDIO_DIR, f"{cid}.m4a")
        audio_bytes = encode_m4a(sliced, m4a_path)

        pack_json = {
            "id": cid,
            "sourceType": "librivoxStory",
            "level": story["level"],
            "track": story["track"],
            "voiceType": story["voiceType"],
            "speakerInfo": story["speakerInfo"],
            "category": story["category"],
            "tags": story.get("tags", []),
            "date": "真人原声",
            "titleJa": story["titleJa"],
            "titleTranslated": story["titleTranslated"],
            "summary": story["summary"],
            "audioPath": f"audio/{cid}.m4a",
            "audioBytes": audio_bytes,
            "durationMs": total_ms,
            "attribution": story["attribution"],
            "sentences": sentences,
            "vocab": story["vocab"],
        }
        with open(os.path.join(PACKS_DIR, f"{cid}.json"), "w", encoding="utf-8") as f:
            json.dump(pack_json, f, ensure_ascii=False, indent=2)
        built_records.append(pack_json)
        print(f"Built {cid:30s} | {story['level']} | {story['track']:14s} | {len(sentences):2d} sents | {total_ms/1000:5.1f}s | {audio_bytes/1024:5.1f} KB")

    # Sort cleanly: N5 -> N4 -> N3 -> N2 -> N1, preserving ID order within each level
    level_order = {"N5": 0, "N4": 1, "N3": 2, "N2": 3, "N1": 4}
    built_records.sort(key=lambda r: (level_order.get(r["level"], 9), r["id"]))

    index_entries = []
    attribution_lines = [
        "# JCode Real-Human Japanese Audio Courses — Commercial License Audit\n\n",
        "All audio clips in this repository are **100% genuine native Japanese human recordings** strictly filtered to commercial-permitted licenses:\n",
        "- **Public Domain / CC0**: LibriVox Japanese Audiobooks + Aozora Bunko Texts\n",
        "- **CC BY 4.0**: Google FLEURS (`ja_jp`), Tatoeba (`fal`, verified Japanese Level 5 Native)\n",
        "- **CC BY-SA 4.0**: University of Tokyo JVNV Corpus (`litagin/jvnv_corpus_v1_no_nv`, 4 professional Japanese voice actors `F1/F2/M1/M2`). Derivative JVNV audio packs in this public repository are shared under `CC BY-SA 4.0`.\n\n",
        "Zero TTS, zero non-commercial (`NC`/`ND`), and zero crowdsourced unverified clips are included.\n\n",
        "## Per-Course Attribution Registry\n",
    ]

    total_bytes = 0
    for r in built_records:
        total_bytes += r["audioBytes"]
        index_entries.append(
            {
                "id": r["id"],
                "level": r["level"],
                "track": r["track"],
                "voiceType": r["voiceType"],
                "speakerInfo": r["speakerInfo"],
                "category": r["category"],
                "tags": r["tags"],
                "titleJa": r["titleJa"],
                "titleTranslated": r["titleTranslated"],
                "summary": r["summary"],
                "sentenceCount": len(r["sentences"]),
                "durationMs": r["durationMs"],
                "audioBytes": r["audioBytes"],
                "attribution": r["attribution"],
            }
        )
        attribution_lines.append(
            f"- **{r['id']}** (`{r['level']}` · {r['category']} · {len(r['sentences'])}句 · "
            f"{round(r['durationMs']/1000,1)}s · {round(r['audioBytes']/1024)}KB): "
            f"{r['attribution']['author']} — `{r['attribution']['license']}` "
            f"({r['attribution']['sourceUrl']})\n"
        )

    with open(os.path.join(DATA, "index.json"), "w", encoding="utf-8") as f:
        json.dump({"version": 2, "courses": index_entries}, f, ensure_ascii=False, indent=2)

    with open(os.path.join(ROOT, "LICENSE-ATTRIBUTIONS.md"), "w", encoding="utf-8") as f:
        f.writelines(attribution_lines)

    print(f"\nDone! Built {len(index_entries)} courses | Total audio: {total_bytes/1024/1024:.2f} MB")


if __name__ == "__main__":
    main()
