import csv
import hashlib
import io
import json
import os
import urllib.request
import zipfile
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
IST = timezone(timedelta(hours=5, minutes=30))
DTS_GTFS_URL = (
    "https://dts-backend.transportstack.in/api/dataset/otd/download-file"
    "?agency=dmrc&category=static_gtfs&filename=dmrc_static_gtfs_v1.zip"
)


def sha256_short_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()[:12]


def norm_name(s: str) -> str:
    s = (s or "").lower().strip()
    for ch in ["(", ")", "-", "/", ",", ".", "'"]:
        s = s.replace(ch, " ")
    return " ".join(s.split())


def maybe_sync_official_gtfs(net_path: Path, tt_path: Path) -> bool:
    token = os.environ.get("DTS_API_TOKEN", "").strip()
    if not token:
        print("DTS_API_TOKEN not set; skipping remote GTFS fetch (manual JSON edits still synced).")
        return False

    print("Downloading official DMRC Static GTFS from Delhi Transport Stack...")
    req = urllib.request.Request(
        DTS_GTFS_URL,
        headers={
            "Authorization": f"Bearer {token}",
            "User-Agent": "DelhiMetroDataBot/1.0",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            raw_zip = resp.read()
    except Exception as exc:
        print(f"GTFS fetch skipped due to error: {exc}")
        return False

    changed = False
    net = json.loads(net_path.read_text(encoding="utf-8"))
    by_name = {norm_name(s["name"]): sid for sid, s in net["stations"].items()}

    with zipfile.ZipFile(io.BytesIO(raw_zip)) as zf:
        if "stops.txt" in zf.namelist():
            with zf.open("stops.txt") as f:
                reader = csv.DictReader(io.TextIOWrapper(f, encoding="utf-8-sig"))
                updated_gps = 0
                for row in reader:
                    sid = by_name.get(norm_name(row.get("stop_name", "")))
                    if not sid:
                        continue
                    try:
                        lat = round(float(row["stop_lat"]), 5)
                        lng = round(float(row["stop_lon"]), 5)
                    except (KeyError, ValueError):
                        continue
                    st = net["stations"][sid]
                    if st.get("lat") != lat or st.get("lng") != lng:
                        st["lat"] = lat
                        st["lng"] = lng
                        updated_gps += 1
                if updated_gps:
                    print(f"Updated official GPS coordinates for {updated_gps} stations.")
                    changed = True

    if changed:
        net["updatedAt"] = datetime.now(IST).isoformat(timespec="seconds")
        net_path.write_text(json.dumps(net, separators=(",", ":")), encoding="utf-8")

    return changed


def rebuild_manifest() -> bool:
    manifest_path = ROOT / "manifest.json"
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    any_change = False

    for name, filename in [
        ("timetable", "timetable-pack.json"),
        ("fares", "fares-pack.json"),
        ("alerts", "alerts-pack.json"),
        ("network", "network-pack.json"),
    ]:
        p = ROOT / filename
        if not p.exists():
            continue
        new_hash = sha256_short_file(p)
        new_size = p.stat().st_size
        entry = manifest["packs"].setdefault(name, {})
        # Relative URL works identically on GitHub Pages!
        entry["url"] = f"./{filename}"
        if entry.get("hash") != new_hash or entry.get("sizeBytes") != new_size:
            entry["hash"] = new_hash
            entry["sizeBytes"] = new_size
            any_change = True

    if any_change:
        parts = str(manifest.get("version", "2026.12.1")).split(".")
        while len(parts) < 3:
            parts.append("0")
        parts[-1] = str(int(parts[-1]) + 1)
        new_ver = ".".join(parts)
        manifest["version"] = new_ver
        manifest["publishedAt"] = datetime.now(IST).isoformat(timespec="seconds")
        for entry in manifest["packs"].values():
            entry["version"] = new_ver
        manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
        print(f"Updated manifest.json -> v{new_ver}")
    else:
        print("All packs already match manifest.json hashes.")

    return any_change


if __name__ == "__main__":
    maybe_sync_official_gtfs(ROOT / "network-pack.json", ROOT / "timetable-pack.json")
    rebuild_manifest()
