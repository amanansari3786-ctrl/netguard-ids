# -*- coding: utf-8 -*-
"""V2 narration: 13 lines (intro + 11 steps + outro), audit removed, JSON added."""
import subprocess, urllib.parse, re
from pathlib import Path
ROOT=Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
OUT=ROOT/"presentation_audio2"; OUT.mkdir(exist_ok=True)
TMP=OUT/"_chunks"; TMP.mkdir(exist_ok=True)
LINES=[
"Namaste bhaiyo, swagat hai Browser History Forensics project ki presentation me. Ye web based digital forensics tool browser history ko evidence banakar uski jaanch karta hai aur report deta hai. Chaliye step by step poora project samjhte hain.",
"Step ek: login. User username aur password se andar aata hai. Bina authentication koi page nahi khulta. Aur teen roles hain — admin, investigator aur viewer. Viewer sirf dekh sakta hai, kuch badal nahi sakta.",
"Step do: dashboard. Yahan upload box, search filters, statistics, activity timeline aur recent records ek hi jagah hain. Sab numbers real database se aate hain — koi fabricated data nahi.",
"Step teen: evidence upload. CSV ya JSON file daali jati hai. Original file uploads folder me byte-for-byte safe rehti hai, aur uska SHA-256 fingerprint banta hai. Ye integrity ka proof hai. Is demo me paanch records aaye, time range 20 se 21 November ka dikh raha hai.",
"Step chaar: investigate. Keyword search se matching URLs turant filter hoti hain. Saath me date, domain, browser aur profile filters bhi chalte hain. Har row me poora detail hota hai.",
"Step paanch: timeline. Poori activity din aur hour buckets me group hoti hai, bar chart ke saath. Isse sequence aur pattern samajh aate hain.",
"Step chhah: browser import. Firefox, Chrome, Edge aur Brave ke profiles detect hote hain. Tool temporary copy se read karta hai — asli browser database ko kabhi nahi badalta.",
"Step saat: evidence vault. Har file ka hash, source, browser aur import time dikhta hai. Chain of custody record hoti hai. Duplicate hashes pakde jate hain, originals kabhi nahi hataaye jate.",
"Step aath: cases. Investigation cases banaye jate hain, unme evidence link kiye jate hain aur notes rakhe jate hain. Reporting ke time ek case alag se export ho sakta hai.",
"Step nau: reports. PDF, CSV aur JSON — teenon format me export. PDF me evidence inventory, SHA-256, timeline aur methodology hoti hai. Dashboard par bhi CSV, PDF aur JSON ke buttons hain.",
"Step das: IP intelligence. Tool sirf wahi IP nikalta hai jo evidence me literally likha ho. Koi IP nahi banaya jata, koi visitor location nahi batayi jati. Country lookup sirf tab jab user khud click kare.",
"Step gyarah: team aur roles. Admin, investigator aur viewer — kaun kya kar sakta hai ye yahan define hota hai. Ye viva me samajhane ke kaam aata hai.",
"To ye tha poora project — login se lekar report tak, har kadam real data par, evidence hamesha preserved. Dhanyavaad!",
]
MAX=140
def chunks(text):
    parts=re.split(r'(?<=[.!?])\s+',text); out=[]
    cur=""
    for part in parts:
        while len(part)>MAX:
            cut=part.rfind(',',0,MAX)
            if cut<40: cut=MAX
            if cur: out.append(cur); cur=""
            out.append(part[:cut+1].strip()); part=part[cut+1:].strip()
        if len(cur)+len(part)+1<=MAX: cur=(cur+" "+part).strip()
        else:
            if cur: out.append(cur)
            cur=part
    if cur: out.append(cur)
    return out
for i,line in enumerate(LINES,1):
    segs=[]
    for j,part in enumerate(chunks(line),1):
        url="https://translate.google.com/translate_tts?ie=UTF-8&tl=hi&client=tw-ob&q="+urllib.parse.quote(part)
        seg=TMP/f"l{i:02d}_{j:02d}.mp3"
        subprocess.run(["curl","-s","--max-time","30","-A","Mozilla/5.0",url,"-o",str(seg)],check=True)
        dur=subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(seg)],capture_output=True,text=True).stdout.strip()
        assert dur and float(dur)>0.5,(i,j,part[:50])
        segs.append(seg)
    lst=TMP/f"l{i:02d}.txt"; lst.write_text("\n".join(f"file '{s.as_posix()}'" for s in segs))
    out=OUT/f"line{i:02d}.mp3"
    subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",str(lst),"-c","copy",str(out)],check=True)
    print(i,"OK",out.stat().st_size)
print("LINES",len(LINES))
