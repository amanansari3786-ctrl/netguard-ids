# ============================================================
# PREPARE/INTRODUCTION - PREMIUM VIDEO PRODUCTION
# Aman  •  Hindi Tutor for Preply
# ============================================================

# ------------------------------------------------------------
# 1. VOICEOVER
# ------------------------------------------------------------
# No on-machine TTS available in this environment, so we cannot
# synthesize a voice here. Production steps:
#
#   a) Paste the SCRIPT text into any free English TTS (Edge/Google/TTSMaker)
#      with a natural UK/US voice and export as WAV/MP3.
#   b) Convert to the correct format (48kHz mono, 16-bit PCM):
#
#       ffmpeg -i voiceover.mp3 -ar 48000 -ac 1 -c:a pcm_s16le voiceover.wav
#
#   c) Place the final file as:  voiceover.wav   (in the scripts dir)

VOICEOVER = "voiceover.wav"

# ------------------------------------------------------------
# 2. BACKGROUND FOOTAGE
# ------------------------------------------------------------
# Professional background = your own Preply/Career digital deliverables.
# Each image is trimmed from the aspect ratio below, slow-zoom moves,
# and text is overlaid. Idle slides hold for ~4s each so they fit the VO.

# Preferred (your real work):
BACKGROUNDS = [
    "presentation_captures/01_dashboard_empty.png",   # 0-8s  intro scene
    "presentation_captures/02_dashboard_uploaded.png",# 8-16s
    "presentation_captures/03_investigate.png",       # 16-24s
    "presentation_captures/04_timeline.png",          # 24-30s
    "presentation_captures/05_browsers.png",          # 30-36s
    "presentation_captures/06_evidence.png",          # 36-42s
    "presentation_captures/08_reports.png",           # 42-50s
    "presentation_captures/09_audit.png",             # 50-60s
]

# Fallback (if you prefer a generic professional background):
# BACKGROUNDS = ["background_abstract_blue.jpg"]

# ------------------------------------------------------------
# 3. AUDIO GUIDELINES
# ------------------------------------------------------------
# Voice: clear English, natural Indian accent, warm & relaxed.
#
# Background music:
#   - Low, calm, instrumental (no vocals, no lyrics)
#   - Very quiet under the voiceover (-18dB to -22dB)
#   - Fade in 0.0 at start, fade out 2.0s before end
#   - No music during the "Thank you!" line
#
# Voiceover level: -3dB to -6dB (clear, not too loud)

# ------------------------------------------------------------
# 4. SUBTITLES
# ------------------------------------------------------------
# Two options:
#   A) Soft burn-in (burn subtitles directly into the video) - visible, premium
#   b) Sidecar .SRT/.VTT file - professional platforms support captions

SRT = "preply_intro_60s.srt"   # burned-in or sidecar
VTT = "preply_intro_60s.vtt"   # sidecar only

# ------------------------------------------------------------
# 5. BUILD / EDITING COMMAND (ffmpeg)
# ------------------------------------------------------------
#
#   PLAN (8 background clips, each ~4s):
#     1. Convert every background image to a 4s video segment (scaled, zoomed):
#          ffmpeg -loop 1 -t 4 -i clip.png -vf "scale=1280:720:flags=lanczos, zoompan=f={z}:d=1" ...
#     2. Concatenate the 8 segments into one 32s background video.
#     3. Create the subtitle burn filter from the SRT (or draw text manually).
#     4. Mix audio: [0:a[voice]] + [1:a[music] at -20dB] -> amix.
#     5. Encode final MP4:
#          ffmpeg -i bg_concat.mp4 -i voiceover.wav -i music.wav
#                  -filter_complex "[0:v][1:v]...concat... [v]" \
#                  -map "[v]" -map 1:a -map 2:a -c:v libx264 -preset fast \
#                  -c:a aac -b:a 192k -shortest preply_intro_60s.mp4
#
#   FAST ONE-COMMAND VERSION (if you just want a working draft):
#       ffmpeg -f lavfi -i color=c=black:s=1280x720:d=60 \
#              -i voiceover.wav -i music.wav \
#              -filter_complex "[0:v]loop=loop=-1:size=1:rate=25[v]; \
#                                 [v][1:a]amix=inputs=2:duration=first[outv][a]; \
#                                 [v][2:a]amix=inputs=2:duration=first[outv2][a2]; \
#                                 [outv][outv2]amix=inputs=2:duration=first[a3][a4]" \
#              -map "[a3]" -map "[a4]" -c:v libx264 -pix_fmt yuv420p \
#              -c:a aac -b:a 192k -shortest preply_intro_60s.mp4
#
# 60s master timeline (approx):
#    0.0-3.0  intro text animation
#    3.0-4.5  "Hello! My name is Aman..."
#    4.5-9.0  "I am a native Hindi speaker..."
#    9.0-15.0 "Whether you are a complete beginner..."
#    15.0-18.0 "My lessons will be friendly..."
#    18.0-20.5 "I look forward to meeting you..."
#    20.5-23.0 "Thank you!"
#    23.0-60.0 soft background b-roll of your actual tool + subtitles

# ------------------------------------------------------------
# 6. OUTPUT
# ------------------------------------------------------------
# Deliverable:
#   preply_intro_60s.mp4          (the final 60-second video)
#   preply_intro_60s.srt          (captions for upload)
#   preply_intro_60s.vtt          (WebVTT captions)
#   voiceover.wav                 (the narration audio)

# ------------------------------------------------------------
# 7. HOW TO UPLOAD TO PREPLY
# ------------------------------------------------------------
#   - Video format: MP4, H.264 (baseline), AAC audio, 1280x720 (720p)
#   - Duration: 45-60s (keep between 30-90s)
#   - Subtitles/captions: upload the .SRT file separately in the Preply
#     video uploader, or burn them in using the "captions" option
#   - File size: under ~150MB for Preply's upload limit
#   - Cover image: generate a 1280x720 thumbnail from the first frame:
#       ffmpeg -i preply_intro_60s.mp4 -frames:v 1 cover.jpg

# End of production notes
