# Demo: FA-017 timelapse of the office

A 45-second video of the last five days of building history. The room for each floor lights up with its manager's latest
report (green done, blue timer, yellow needs you, red blocked, purple fix); dots are the reports of the last 12 hours.
The clock runs at 3 hours per second and slows to 90 seconds per second for 25 minutes either side of a health check,
with a banner showing what the check found.

## Make it

    python3 factory/demo_video.py [--days 5] [--out PATH] [--state DIR] [--shots]

- Frames come from `state/<floor>/history/*.md` (real reports, real times). Health checks are the reports that say
  "health"; the script keeps up to three, at least half a day apart.
- `factory/demo_video.swift` draws and encodes with the macOS frameworks, so no ffmpeg or Python packages are needed
  (ffmpeg is not installed here). The default output is `~/Movies/factory-office-timelapse.mp4`, outside git.
- `--shots` opens on a real panel screenshot (`herdr-app shot`) when the panel is running.

## What is missing

- The frames are drawn from history, not captured from the panel at each moment: the panel keeps no past views, so a
  true screen recording needs a capture running while the factory works (an hourly `herdr-app shot` from the timer).
- Floors are numbered, not named; there is no sound, no agent-level desks, and no day or week picker.
- Health checks are found by the word "health" in a report, so one may be missed or one extra picked.
