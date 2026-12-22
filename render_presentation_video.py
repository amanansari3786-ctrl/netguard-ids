# -*- coding: utf-8 -*-
"""Render final presentation MP4: 12 step slides + intro/outro cards, synced narration."""
import subprocess
from pathlib import Path

ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
SL = ROOT / "presentation_slides"
AU = ROOT / "presentation_audio"
SEG = ROOT / "presentation_segments"; SEG.mkdir(exist_ok=True)
# Intro card = slide 00 shown again, outro card = slide 11 shown again
seq = [0,0,1,2,3,4,5,6,7,8,9,10,11,11]
audios = sorted(AU.glob("line*.mp3"))
assert len(audios) == 14, len(audios)

def dur(p):
    return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(p)]).decode().strip())

for i,(slide_idx,audio) in enumerate(zip(seq,audios),1):
    d = dur(audio)
    slide = SL / f"{slide_idx:02d}.jpg"
    out = SEG / f"{i:02d}.mp4"
    subprocess.run(["ffmpeg","-y","-loglevel","error","-loop","1","-framerate","24","-t",f"{d:.3f}",
                    "-i",str(slide),"-i",str(audio),"-c:v","libx264","-preset","veryfast","-crf","22",
                    "-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-shortest","-movflags","+faststart",str(out)], check=True)
    print("SEG",i,slide.name,f"{d:.1f}s",out.stat().st_size)

lst = SEG/"concat.txt"
lst.write_text("\n".join(f"file '{p.as_posix()}'" for p in sorted(SEG.glob("[0-9][0-9].mp4"))))
final = ROOT/"Browser_History_Forensics_Presentation.mp4"
subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",str(lst),"-c","copy","-movflags","+faststart",str(final)],check=True)
print("FINAL",final,final.stat().st_size,"bytes",sum(dur(a) for a in audios),"sec narration")
