# -*- coding: utf-8 -*-
"""Record detailed Hinglish narration; Google TTS has a short-text limit, so chunk + concat."""
import subprocess, urllib.parse, re
from pathlib import Path

ROOT = Path(r"C:/Users/amana/Browser-History-Forensics-WORK")
OUT = ROOT / "presentation_audio"; OUT.mkdir(exist_ok=True)
TMP = OUT / "_chunks"; TMP.mkdir(exist_ok=True)

LINES = [
"Namaste bhaiyo, aur swagat hai Browser History Forensics tool ki is poori presentation me. Ye project ek web based digital forensics platform hai, jo browser history aur evidence ko systematically collect, analyze aur report karta hai. Hum step by step poora project samjhenge — login se lekar final report tak.",
"Step ek: secure login. Sabse pehle user ko username aur password se login karna hota hai. Har page authentication ke bina block ho jata hai. Iska matlab hai ki evidence koi bhi random visitor nahi dekh sakta. Aur jo bhi login hota hai, wo audit log me automatically record ho jata hai. Ye forensics tool ka pehla safety layer hai.",
"Step do: dashboard. Login karte hi dashboard khulta hai. Yahan upar upload evidence ka option hai, right me search aur filters hain, neeche statistics cards hain, activity timeline hai, aur recent records ki table hai. Sabse important baat — yahan koi fake ya sample number nahi dikhte. Har counter seedha real database se aata hai. Dashboard abhi khali hai kyunki humne abhi koi file upload nahi ki.",
"Step teen: evidence upload. Ab hum ek asli CSV file upload karte hain. Tool file ke original bytes ko bilkul unchanged save karta hai — uploads folder me. Uske baad uska SHA-256 hash generate hota hai, jo integrity ka proof hai. Agar koi aaye aur kee de ki file badal gayi, to hash compare karke turant pata chal jayega. Is demo me paanch records import hue hain, aur time range 20 November se 21 November tak dikh raha hai. Matlab timestamps bhi sahi parse ho rahe hain.",
"Step chaar: investigate. Ab investigate page par hum keyword search karte hain — jaise example. Tool turant matching URLs filter kar deta hai. Search ke saath date range, domain, browser aur profile filters bhi milkar kaam karte hain. Har row me URL, title, domain, browser aur timestamp hota hai. Ye wo jagah hai jahan investigator actual evidence ko inspect karta hai.",
"Step paanch: timeline. Timeline page poori browsing activity ko chronological order me dikhata hai. Records ko day aur hour buckets me group kiya jata hai, aur ek bar chart banta hai. Is demo me 20 aur 21 November ke buckets dikh rahe hain, aur saath me sample URLs bhi. Isse investigator ko pattern samajhne me madad milti hai — jaise kis din kya activity zyada hui.",
"Step chhah: browser import. Ye tool seedha aapke local browser history bhi read kar sakta hai. Firefox, Chrome, Edge aur Brave — sabke profiles automatically detect hote hain. Tool native SQLite database ka safe temporary copy banakar read karta hai. Original browser database ko kabhi modify nahi karta. Ye bahut zaroori hai kyunki evidence ko badalna forensics me sabse bada mistake hota.",
"Step saat: evidence vault. Evidence page par har uploaded file ka SHA-256 hash, size, source aur import time dikhta hai. Chain of custody record hota hai ki kaunsi file kisne handle ki. Duplicate hashes bhi flag hote hain, lekin originals kabhi delete nahi hote. Ye poora system evidence integrity ke around bana hai.",
"Step aath: case management. Cases page par investigation cases banaye aur track kiye jate hain. Har case ka status hota hai, aur usse evidence records attach kiye ja sakte hain. Case notes aur custody entries sab linked rehte hain. Isse poora investigation ek organized package ban jata hai, jo college submission ya actual reporting dono ke liye useful hai.",
"Step nau: reports. Reports page se ek hi click me PDF, CSV aur JSON report export hota hai. PDF me evidence inventory, SHA-256 hashes, timeline, methodology, limitations aur conclusion hota hai. Case filter lagakar aap sirf selected evidence ka report bana sakte hain. Ye report seedha real evidence database se generate hota hai — yani jo aapne dekha, wahi report me jayega.",
"Step das: audit log. Audit page security events dikhati hai — login, rejected CSRF tokens aur similar actions. Har entry me timestamp, actor, action aur detail hota hai. Ye accountability aur tamper visibility ke liye hai. Agar koi unauthorized activity hui, to uska trace yahan milta hai.",
"Step gyarah: IP aur threat intelligence. Ye module opt-in hai — default me tool offline mode me chalta hai aur koi external API call nahi hoti. Is demo me reserved documentation IP range use kiya gaya hai, taaki koi real IP leak na ho. Findings clearly label kiye jate hain ki kya confirmed fact hai aur kya assumption. Ye approach college level project ke liye safe aur honest hai.",
"Step barah: team aur roles. Aakhir me team page me investigator roles, responsibilities aur workflow document kiya gaya hai — acquisition se lekar reporting tak. Ye slide presentation ko complete karta hai aur viva me examiner ko project ka poora flow samajhane me madad karta hai.",
"To ye tha poora Browser History Forensics project — secure login, dashboard, evidence upload with SHA-256, investigate, timeline, browser import, evidence vault, case management, reports, audit log, threat intel aur team roles. Har feature real data par chalata hai, original evidence hamesha preserved rehti hai, aur koi bhi number fabricate nahi kiya jata. Agar aapko ye presentation pasand aayi to like kar dena. Dhanyavaad!",
]

MAXCHARS = 140
def chunks(text):
    parts = re.split(r'(?<=[.!?])\s+', text)
    out, cur = [], ""
    for part in parts:
        while len(part) > MAXCHARS:
            cut = part.rfind(',', 0, MAXCHARS)
            if cut < 40: cut = MAXCHARS
            if cur: out.append(cur); cur = ""
            out.append(part[:cut+1].strip()); part = part[cut+1:].strip()
        if len(cur) + len(part) + 1 <= MAXCHARS:
            cur = (cur + " " + part).strip()
        else:
            if cur: out.append(cur)
            cur = part
    if cur: out.append(cur)
    return out

for i, line in enumerate(LINES, 1):
    parts = chunks(line)
    segs = []
    for j, part in enumerate(parts, 1):
        url = "https://translate.google.com/translate_tts?ie=UTF-8&tl=hi&client=tw-ob&q=" + urllib.parse.quote(part)
        seg = TMP / f"l{i:02d}_{j:02d}.mp3"
        subprocess.run(["curl","-s","--max-time","30","-A","Mozilla/5.0",url,"-o",str(seg)], check=True)
        dur = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(seg)], capture_output=True, text=True).stdout.strip()
        if not dur or float(dur) < 0.5:
            raise SystemExit(f"TTS failed line {i} chunk {j}: {part[:60]}")
        segs.append(seg)
    lst = TMP / f"l{i:02d}.txt"
    lst.write_text("\n".join(f"file '{s.as_posix()}'" for s in segs))
    out = OUT / f"line{i:02d}.mp3"
    subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i",str(lst),"-c","copy",str(out)], check=True)
    dur = subprocess.run(["ffprobe","-v","error","-show_entries","format=duration","-of","default=nw=1:nk=1",str(out)],capture_output=True,text=True).stdout.strip()
    print(i, f"{len(parts)} chunks", f"{dur}s", out.stat().st_size)
print("AUDIO LINES", len(LINES))
