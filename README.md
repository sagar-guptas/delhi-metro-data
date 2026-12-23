# Delhi Metro — Live Auto-Update Feed

Static JSON delta-sync feed hosted on **GitHub Pages** for the **Delhi Metro** Android app (`com.delhimetro.app`).

Whenever a user's Wi-Fi or mobile data turns on, the app checks `manifest.json` and downloads only changed packs (`timetable`, `fares`, `alerts`, `network`).

## Automatic Updates (Optional Official GTFS Sync)
1. Sign up free at **Delhi Transport Stack** (`delhi.transportstack.in`) and copy your API token.
2. In this GitHub repository, open **Settings → Secrets and variables → Actions → New repository secret**.
3. Create a secret named `DTS_API_TOKEN` with your token.
4. The GitHub Action in `.github/workflows/auto-update.yml` runs every week (or manually via **Actions → Run workflow**), refreshes official GPS coordinates where matched, recomputes SHA-256 hashes, and bumps `manifest.json`.

## Manual Updates
Edit any of `alerts-pack.json`, `fares-pack.json`, `timetable-pack.json`, or `network-pack.json` and push — the workflow automatically recalculates hashes and bumps the version so all phones update seamlessly!
