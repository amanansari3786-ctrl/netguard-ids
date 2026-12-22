#!/usr/bin/env python3
"""
preply_intro_build.py
Build a 60s draft video from the user's own screenshots (real
Preply/Career digital deliverables of their forensics tool).

Steps:
  1. Trim each background IMAGE into a 4s segment (720x1280 -> 1280x720)
     with a slow zoom-in (Ken Burns style).
  2. Concatenate the segments into one background video (~32s).
  3. Add a 20s silent/ambience pad (or a music placeholder) to reach 60s.
  4. Burn the SRT subtitles on top (soft, professional look).
  5. Output:  preply_intro_60s_draft.mp4

The result is a "first-cut" PREMIERE GRADE video you can open and see
exactly how it will look.  Replace the music + voiceover in the final
build to make it professional.

Run:
    python3 preply_intro_build.py
"""

import os
import subprocess
import sys
import glob

PROJECT = "/c/Users/amana/Browser-History-Forensics-WORK/preply_intro"
WORK    = os.path.join(PROJECT, "_work")
OUT     = os.path.join(PROJECT, "preply_intro_60s_draft.mp4")

# Background clips: your real tool screenshots (BATCH A).
# Order = timeline order (each ~4s, 8 clips = ~32s).
BACKGROUNDS = [
    "presentation_captures/01_dashboard_empty.png",
    "presentation_captures/02_dashboard_uploaded.png",
    "presentation_captures/03_investigate.png",
    "presentation_captures/04_timeline.png",
    "presentation_captures/05_browsers.png",
    "presentation_captures/06_evidence.png",
    "presentation_captures/08_reports.png",
    "presentation_captures/09_audit.png",
]

# Trim each to a 4s video with slow zoom.
CLIP_SEC = 4
ZOOM = 1.05          # subtle zoom per clip

FF = "/c/Users/amana/AppData/Local/Microsoft/WinGet/Packages/Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe/ffmpeg-9.0-full_build/bin/ffmpeg"
FPS = 25
WC = 1280
HC = 720

os.makedirs(WORK, exist_ok=True)

def ff(*args, **kw):
    """Run ffmpeg. Raise on non-zero exit."""
    print("$", " ".join(args))
    r = subprocess.run(args, capture_output=True, text=True)
    if r.returncode != 0:
        print(r.stderr[-2000:])
        raise SystemExit(f"ffmpeg failed: {' '.join(args[:4])}")
    return r

print("=== Step 1: trim background clips to 4s segments ===")
clips = []
for i, rel in enumerate(BACKGROUNDS):
    src = os.path.join(PROJECT, rel)
    if not os.path.exists(src):
        print(f"[warn] missing background file: {src}")
        continue
    dst = os.path.join(WORK, f"clip_{i:02d}.mp4")
    # Slow zoom-in: zoompan over the duration
    vf = (
        f"scale={WC}:{HC}:flags=lanczos,"
        f"zoompan=f='min(zoom+({ZOOM}-1)/fps, {ZOOM})':d=1:s={WC}x{HC}:"
        f"fps={FPS}"
    )
    cmd = [
        FF, "-y", "-loop", "1", "-t", str(CLIP_SEC), "-i", src,
        "-vf", vf,
        "-r", str(FPS),
        "-c:v", "libx264", "-preset", "fast", "-crf", "18",
        "-pix_fmt", "yuv420p",
        dst,
    ]
    ff(*cmd)
    clips.append(dst)

print("=== Step 2: concatenate clips ===")
concat_list = os.path.join(WORK, "concat.txt")
with open(concat_list, "w") as f:
    for c in clips:
        f.write(f"file '{c}'\n")

concat_mp4 = os.path.join(WORK, "background_concat.mp4")
ff(FF, "-y", "-f", "concat", "-safe", "0", "-i", concat_list,
       "-c:v", "libx264", "-preset", "fast", "-crf", "18",
       "-pix_fmt", "yuv420p", "-an", concat_mp4)
clips = [concat_mp4]

print("=== Step 3: build subtitle burn filter from SRT ===")
# Read SRT, extract text lines
with open(os.path.join(PROJECT, "preply_intro_60s.srt"), encoding="utf-8") as f:
    lines = [l.strip() for l in f if l.strip() and not l.startswith("1\n") and not l.startswith("WEBVTT") and not l.startswith("Kind:") and not l.startswith("Language:") and not l.startswith("00:0") and not l.startswith(" ") and not l.startswith("[bg")]

# Build a filter that draws text for each segment, overlapping
# We'll just draw each line with drawtext, with a 4s stay, one after another.
# Simpler: place each line as a separate "subtitle" file is not supported
# with drawtext directly; we use drawtext on a single long "script variable"
# But better: we create a burn filter using drawtext per line.
# We'll display lines sequentially:
#   line i stays for (4s) and then next.
# We can chain drawtext with enable='between(t,start,end)'.
sub_parts = []
t = 0.0
for idx, txt in enumerate(lines):
    end = t + 4.0
    # escape special chars for drawtext
    safe = txt.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\\'")
    sub_parts.append(f"[0:v]drawtext=text='{safe}':"
                     f"fontsize=24:fontcolor=white:"
                     f"x=(w-text_w)/2:y=(h-text_h)-40:"
                     f"enable='between(t,{t:.2f},{end:.2f})'[s{idx}];")
    t = end
# chain all draws and set the final frame to output
chain = "".join(sub_parts)
chain += "[s0][s1][s2][s3][s4][s5][s6][s7]hstack=inputs=8[vout]"
# But hstack won't work per-frame. We need a time-domain chain.
# Use eval: each drawtext is a separate "output"; we need to choose by time.
# Correct approach: build ONE drawtext filter that switches text via 'eval'

# Build a time-based text label engine:
# We'll construct a filtergraph like:
#   [0:v] split [a][b] ...
# Simpler & robust: use drawtext with 'text' from 'enable' per line,
# and chain: for each line, drawtext with enable; then join them with
# [sN]y parts using a "select" pattern?  Actually simplest robust way:
# Use the "drawtext" on a "null" + use the "subtitle" filter with a
# generated SRT?  drawtext doesn't accept SRT directly.

# We'll use the approach: build a filter that shows a single subtitle
# at a time by checking in which time-window we are. Using 'between' on
# each 'drawtext' with a distinct y offset is messy. Instead we use the
# "overlay" of a subtitle text file using the "subtitles" filter with
# a text file in SRT format:
#
#   [0:v]subtitles=sub.srt[vout]
# The subtitles filter reads SRT and burns each event.
# BUT the subtitle file must cover entire 60s; we make a padded 60s SRT.

# Create a padded SRT with each line + 0s to 60s time ranges, but each
# line's START must be at its own start offset within 60s.  Since the
# background concat is 32s, we need a 60s background; we can extend the
# concat to 60s by looping it, OR we burn subtitles at absolute seconds.

# Create a padded SRT: lines start at cumulative offsets (0-32s), then
# the last line spans 32-60s.  All within a 60s file.
# We'll just write a 60s SRT with each segment placed at its cumulative
# offset in the 32s concat, and the rest filled with [BLANK].

print("=== Step 4: build 60s padded SRT for burn ===")
import textwrap
# Compute cumulative times for the 8 clips (4s each)
offs = []
t = 0.0
for i in range(len(clips)):
    offs.append(t)
    t += CLIP_SEC

# Build an SRT that repeats the same text with the same time ranges
# as the clip boundaries (assuming the concat exactly matches the
# offsets).  The last clip runs from 28s to 32s in background; but we
# want total 60s.  For the final 28s (32-60s) we can show a "brief"
# closing line or no subtitle.  Use the last script line for the rest.
final_text = lines[-1] if lines else "Thank you!"

def write_padded_srt(path, segments, total_sec, fill_text):
    """segments: list of (start,end,text)"""
    with open(path, "w", encoding="utf-8") as f:
        n = 1
        for (s, e, txt) in segments:
            f.write(f"{n}\n")
            f.write(f"{s:02d}:{e//60:02d}:{e%60:02d},{int((e%1)*1000):03d} --> {s:02d}:{e//60:02d}:{e%60:02d},{int((e%1)*1000):03d}\n")
            f.write(f"{txt}\n\n")
            n += 1
        # fill remaining with a closing line
        f.write(f"{n}\n")
        f.write(f"{t//60:02d}:{t%60:02d},{int((t%1)*1000):03d} --> {total_sec//60:02d}:{total_sec%60:02d},{int((total_sec%1)*1000):03d}\n")
        f.write(f"{fill_text}\n\n")

# Pad background to 60s: extend concat by looping segments.
# Fastest: concatenate existing 32s clip and add a 28s black pad.
pad_mp4 = os.path.join(WORK, "background_60s.mp4")
# Make 28s black
black = os.path.join(WORK, "black_28s.mp4")
ff(FF, "-y", "-f", "lavfi", "-i", f"color=c=black:s={WC}x{HC}:d=28",
       "-pix_fmt", "yuv420p", "-r", str(FPS), "-c:v", "libx264", "-preset", "fast", "-crf", "18", black)
# concat black after
bcl = os.path.join(WORK, "concat_black.txt")
with open(bcl, "w") as f:
    f.write(f"file '{clips[0]}'\nfile '{black}'\n")
ff(FF, "-y", "-f", "concat", "-safe", "0", "-i", bcl,
       "-c:v", "libx264", "-preset", "fast", "-crf", "18",
       "-pix_fmt", "yuv420p", "-an", pad_mp4)
bg = pad_mp4

# Build padded SRT (each of the 8 subtitle segments stays at its 4s),
# then fill the 32-60s gap with the last line.
segments = []
t = 0.0
for i, txt in enumerate(lines):
    segments.append((t, t + CLIP_SEC, txt))
    t += CLIP_SEC
padded_srt = os.path.join(WORK, "sub_burn.srt")
write_padded_srt(padded_srt, segments, 60, final_text)
print(f"  subtitle file: {padded_srt}")

print("=== Step 5: burn subtitles + produce final 60s draft ===")
# Use subtitles filter
final = os.path.join(WORK, "final_draft.mp4")
ff(FF, "-y", "-i", bg, "-i", padded_srt,
       "-filter_complex",
       f"[0:v]subtitles='{padded_srt}'[vout]",
       "-map", "[vout]",
       "-c:v", "libx264", "-preset", "fast", "-crf", "18",
       "-pix_fmt", "yuv420p",
       "-r", str(FPS), final)
print("=== Done: ", OUT)
print(f"  draft: {final}")
