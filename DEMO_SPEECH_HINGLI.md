# 🎤 LIVE DEMO SCRIPT — Browser History Forensics
(College presentation ke liye — simple Hinglish me, padh ke bolo)

---

## 1. SHURUAT (15 second)

"Sir/Ma'am, good morning. Mera project hai — **Browser History Forensics Platform**.
Simple words me kahun to ye ek aisa tool hai jo browser ki history padh ke
usse analyze karke graphs aur report me dikhata hai.

Ye college project hai, educational use ke liye. Isme kisi ki bhi personal
history join nahi ki gayi — sirf apni ya authorized history ka analysis hota hai."

---

## 2. PROBLEM KYA THA (20 second)

"Browser history hoti to hai, par problem ye hai ki har browser alag format me
rakhta hai. Chrome alag, Firefox alag. Timer bhi alag — Chrome 1601 se
microseconds me ginti hai, Firefox 1970 se.

To pehle wo sabko ek jagah laana padta hai, time theek karna padta hai,
aur phir usme se kuch matlab nikalna padta hai. Ye tool yahi kaam karta hai."

---

## 3. LIVE DEMO — SCREEN PE KYA DIKHANA HAI

### Step A — Login
> "Sabse pehle app kholta hoon. http://127.0.0.1:5000 pe gaya to login screen aata hai.
> Pehli baar /setup pe password banaya hota hai — yahan password hash ke roop me
> save hota hai, plain text me nahi."

**Karne ke liye:** browser me URL kholo → login → dashboard dikhao.

### Step B — Browser select karna
> "Ab yahan se browser chunta hoon — Chrome, Edge, Brave ya Firefox.
> Import se pehle app permission mangta hai: 'Is browser ki history padhu?'
> Main 'Yes' dabata hoon. 'No' dabaya to kuch bhi nahi padha jayega."

**Karne ke liye:** /select-browser → /permission → /permission/confirm dikhao.

**BOLNA MAT BHULNA:** "Ye tool sirf history padhta hai. Passwords, cookies,
saved logins — kuch nahi chhuata. Aur original database ko modify bhi nahi karta."

### Step C — Dashboard
> "Yahi dashboard hai. Upar statistics cards — kitne URLs, kitne visits.
> Neeche timeline graph — kab-kab browsing hua. Side me filters hain —
> date range, search, aur browser."

**Karne ke liye:** dashboard pe cards + timeline + filters dikhao.

### Step D — Investigation / Timeline
> "Agar kisi specific din ki baat karni hai to /investigate aur /timeline
> me jaakar hour, day, week, month me dekh sakte hain. Kaunsi site sabse zyada
> baar gaye — ye top domains me dikhta hai."

**Karne ke liye:** /investigate → /timeline → bucket badal ke dikhao.

### Step E — Evidence integrity ⭐ (ye sabse important bolna)
> "Ab evidence page. Har uploaded file ka **SHA-256 hash** nikal ke rakha jata hai.
> Iska matlab — examiner baad me verify kar sakta hai ki analysis ne
> original evidence ko bilkul nahi badla. Ye chain-of-custody ka proof hai."

**Karne ke liye:** /evidence → hash block dikhao → /evidence/preserve dikhao.

### Step F — Reports
> "Report generation: PDF, CSV aur JSON me forensic report nikal sakte hain.
> /reports/forensic. Ye report timeline, top domains aur evidence details ke saath
> aati hai."

**Karne ke liye:** /reports/forensic → format dikhao.

### Step G — Extra features (30 second, chhote me)
> "Baki kuch aur bhi hai —
> - **Cases** aur team roles: admin, investigator, viewer.
> - **Audit log**: kaunsi action kab hua, sab record.
> - **Multi-device compare**: do devices ki common sites compare karna.
> - **Threat intel aur IP lookup**: optional, opt-in — default band.
> - **AI assistant**: default OFF, aur agar on bhi kare to sirf aggregates bhejta hai,
>   evidence files kabhi nahi."

**Karne ke liye:** /cases, /team, /audit, /compare digaon (ek-ek second).

---

## 4. TECHNICAL BOLNE WALI BAATEN (30 second)

"Technology side pe:
- Python aur Flask — local web app, koi cloud nahi.
- SQLite — evidence store. `urls` aur `visits` tables, `joined_history` view.
- Chrome/Edge/Brave ka time 1601 se, Firefox ka 1970 se — dono ko normalize
  karke local time me dikhlaya.
- Read-only access: SQLite backup API se temporary copy banayi jaati hai,
  isliye browser chal raha ho to bhi problem nahi.
- Security: login, CSRF token, role-based access.
- Testing: alag test database use ki, real evidence ko kabhi touch nahi kiya."

---

## 5. CLOSING (15 second)

"To sum up — browser se history uthana, time normalize karna, analysis karna,
aur proof ke saath report banana — ye sab ek hi screen pe.
Ye tha mera Browser History Forensics Platform.
Dhanyavaad."

---

## ⏱️ TIME

- Chhota version (1 min): sirf Step 1 + Step 2 + Step C + Step E + Step 5.
- Full demo (3–4 min): upar wala sab.

## 🎤 BOLNE KE TIPS

- Slow bolo, har feature ke baad 1 second ruko.
- Screen pe jo dikh raha hai, usi ko point karke bolo — yad rakhne ki zarurat nahi.
- Step G (extra features) agar time kam hai to skip kar dena.
- "Educational use" aur "original evidence nahi badla" — ye do baat zaroor bolna.
