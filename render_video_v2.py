# -*- coding: utf-8 -*-
"""Render final v2 video: intro + 11 slides + outro = 13 segments."""
import subprocess
from pathlib import Path
ROOT=Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
SL=ROOT/"presentation_slides2"; AU=ROOT/"presentation_audio2"; SEG=ROOT/"presentation_segments2"; SEG.mkdir(exist_ok=True)
seq=[0,0,1,2,3,4,5,6,7,8,9,10,10]
audios=sorted(AU.glob("line*.mp3")); assert len(audios)==13,len(audios)
def dur(p): return float(subprocess.check_output(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(p)]).decode().strip())
for i,(si,a) in enumerate(zip(seq,audios),1):
    d=dur(a); out=SEG/f"{i:02d}.mp4"
    subprocess.run(["ffmpeg","-y","-loglevel","error","-loop","1","-framerate","24","-t",f"{d:.3f}","-i",str(SL/f"{si:02d}.jpg"),"-i",str(a),
                    "-c:v","libx264","-preset","veryfast","-crf","22","-pix_fmt","yuv420p","-c:a","aac","-b:a","128k","-shortest","-movflags","+faststart",str(out)],check=True)
lst=SEG/"concat.txt"; lst.write_text("\n".join(f"file '{p.as_posix()}'" for p in sorted(SEG.glob("[0-9][0-9].mp4"))))
final=ROOT/"Browser_History_Forensics_Presentation.mp4"
subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",str(lst),"-c","copy","-movflags","+faststart",str(final)],check=True)
print("FINAL",final,final.stat().st_size,"bytes",round(sum(dur(a) for a in audios)),"sec")
