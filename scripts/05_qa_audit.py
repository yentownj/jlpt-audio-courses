#!/usr/bin/env python3
"""
Step 5: Automated QA Audit Gate for jlpt-audio-courses before publishing.
Fails with non-zero exit code if ANY schema, timing, ruby, audio, or license check fails.
"""
import json
import os
import re
import subprocess
import sys

ROOT = "/Volumes/UDrive/ToolYoYo/jlpt-audio-courses"
DATA = os.path.join(ROOT, "data")
PACKS_DIR = os.path.join(DATA, "packs")
AUDIO_DIR = os.path.join(DATA, "audio")

ALLOWED_LICENSES = {
    "CC BY 4.0",
    "CC BY-SA 4.0",
    "Public Domain (CC0)",
}


def check_ruby_balanced(html: str) -> bool:
    return html.count("<ruby>") == html.count("</ruby>") == html.count("<rt>") == html.count("</rt>")


def probe_audio_duration_sec(m4a_path: str) -> float:
    out = subprocess.check_output(["afinfo", m4a_path], text=True)
    m = re.search(r"estimated duration:\s*([0-9.]+)\s*sec", out)
    if not m:
        raise RuntimeError(f"Could not parse duration from afinfo for {m4a_path}")
    return float(m.group(1))


def main():
    errors = []
    with open(os.path.join(DATA, "index.json"), encoding="utf-8") as f:
        index = json.load(f)

    courses = index.get("courses", [])
    if len(courses) != 100:
        errors.append(f"Expected 100 courses, found {len(courses)}")

    level_counts = {}
    track_counts = {}
    total_bytes = 0
    total_sents = 0
    seen_ids = set()

    for entry in courses:
        cid = entry["id"]
        if cid in seen_ids:
            errors.append(f"Duplicate course ID: {cid}")
        seen_ids.add(cid)

        lv = entry["level"]
        level_counts[lv] = level_counts.get(lv, 0) + 1
        tr = entry.get("track", "")
        track_counts[tr] = track_counts.get(tr, 0) + 1

        if entry.get("voiceType") != "native_human":
            errors.append(f"{cid}: voiceType is not native_human")

        lic = entry.get("attribution", {}).get("license", "")
        if lic not in ALLOWED_LICENSES:
            errors.append(f"{cid}: disallowed license '{lic}'")
        if "Common Voice" in entry.get("attribution", {}).get("author", ""):
            errors.append(f"{cid}: unexpected Common Voice author")

        pack_path = os.path.join(PACKS_DIR, f"{cid}.json")
        audio_path = os.path.join(AUDIO_DIR, f"{cid}.m4a")
        if not os.path.exists(pack_path):
            errors.append(f"{cid}: missing pack json")
            continue
        if not os.path.exists(audio_path):
            errors.append(f"{cid}: missing audio m4a")
            continue

        actual_bytes = os.path.getsize(audio_path)
        total_bytes += actual_bytes
        if actual_bytes < 20000:
            errors.append(f"{cid}: audio too small ({actual_bytes} bytes)")
        if actual_bytes != entry["audioBytes"]:
            errors.append(f"{cid}: audioBytes mismatch index={entry['audioBytes']} disk={actual_bytes}")

        try:
            dur_sec = probe_audio_duration_sec(audio_path)
            if abs(dur_sec * 1000 - entry["durationMs"]) > 350:
                errors.append(
                    f"{cid}: duration mismatch index={entry['durationMs']}ms probed={dur_sec*1000:.0f}ms"
                )
        except Exception as e:
            errors.append(f"{cid}: afinfo failed: {e}")

        with open(pack_path, encoding="utf-8") as f:
            pack = json.load(f)

        sents = pack.get("sentences", [])
        total_sents += len(sents)
        if len(sents) != entry["sentenceCount"] or len(sents) < 4:
            errors.append(f"{cid}: bad sentence count {len(sents)}")

        prev_end = 0
        for s in sents:
            st = s.get("startMs")
            en = s.get("endMs")
            if st is None or en is None or st < 0 or en <= st:
                errors.append(f"{cid}[{s.get('index')}]: invalid timing {st}-{en}")
            elif st < prev_end - 10:
                errors.append(f"{cid}[{s.get('index')}]: overlapping timing {st} < {prev_end}")
            if en and en > pack["durationMs"] + 80:
                errors.append(f"{cid}[{s.get('index')}]: endMs {en} > durationMs {pack['durationMs']}")
            prev_end = en or prev_end

            ja = (s.get("ja") or "").strip()
            rb = (s.get("rubyHtml") or "").strip()
            tr_txt = (s.get("translation") or "").strip()
            if not ja or not rb or not tr_txt:
                errors.append(f"{cid}[{s.get('index')}]: empty ja/rubyHtml/translation")
            if not check_ruby_balanced(rb):
                errors.append(f"{cid}[{s.get('index')}]: unbalanced ruby tags")
            # Verify stripped ruby matches ja
            stripped = re.sub(r"<ruby>(.*?)<rt>.*?</rt></ruby>", r"\1", rb)
            stripped = re.sub(r"<[^>]+>", "", stripped)
            if stripped != ja:
                errors.append(f"{cid}[{s.get('index')}]: ruby stripped text != ja: '{stripped}' vs '{ja}'")

        if len(pack.get("vocab", [])) < 3:
            errors.append(f"{cid}: fewer than 3 vocab items")

    # Check orphan files
    for fname in os.listdir(PACKS_DIR):
        if fname.endswith(".json") and fname[:-5] not in seen_ids:
            errors.append(f"Orphan pack file: {fname}")
    for fname in os.listdir(AUDIO_DIR):
        if fname.endswith(".m4a") and fname[:-4] not in seen_ids:
            errors.append(f"Orphan audio file: {fname}")

    expected_levels = {"N5": 10, "N4": 18, "N3": 20, "N2": 28, "N1": 24}
    if level_counts != expected_levels:
        errors.append(f"Level counts {level_counts} != expected {expected_levels}")

    if total_bytes > 70 * 1024 * 1024:
        errors.append(f"Total audio size {total_bytes/1024/1024:.2f} MB exceeds 70 MB Phase C budget")

    print("=== QA AUDIT SUMMARY ===")
    print(f"Courses     : {len(courses)} ({level_counts})")
    print(f"Tracks      : {track_counts}")
    print(f"Sentences   : {total_sents}")
    print(f"Total Audio : {total_bytes/1024/1024:.2f} MB")
    if errors:
        print(f"\nFAILED with {len(errors)} errors:")
        for e in errors[:30]:
            print("  -", e)
        sys.exit(1)
    print("\nPASSED 100% — Zero errors!")


if __name__ == "__main__":
    main()
