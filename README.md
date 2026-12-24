# PoE Price Check · SyLiz

Fork ของ [Nokranger v0.1.13](https://github.com/nokranger/poe-price-check/releases/tag/v0.1.13) สำหรับเช็กราคา Path of Exile 2 จาก poe.ninja อ่าน [ผลตรวจรุ่นต้นทางและ PR ทั้งสี่](docs/review-th.md) และ [ข้อมูลที่โปรแกรมใช้](SECURITY.md)

## เลือกวิธีเช็กราคา

| วิธี | เปิดจากซอร์ส | ใช้ได้บน |
|---|---|---|
| ตลาด ค้นชื่อหรือวางไอเทม | `python run.py --market` | Windows และ Linux ที่ทดสอบแล้ว ออกแบบให้ใช้ได้บน macOS ด้วย |
| Overlay แสดงราคาข้างของในเกม | `py run.py` | Windows 10/11 บนจอหลัก |
| Terminal | `python -m poe_price -s "Divine Orb"` | Python 3.12 ขึ้นไป |

### เปิดตลาด

ใช้ Python 3.12 ขึ้นไปพร้อม Tk และฟอนต์ไทย เช่น Noto Sans Thai บน Linux
ถ้าใช้ Ubuntu และยังไม่มี Tk ให้ติดตั้งแพ็กเกจ `python3-tk` ก่อน

```sh
git clone https://github.com/SyLiz/poe-price-check.git
cd poe-price-check
python3 run.py --market
```

บน Windows ใช้ `py run.py --market` หรือเปิด `Market - PoE Price Check.exe` ในชุด onedir
บน Linux และ macOS เปิด `python3 run.py` ก็เข้าตลาดโดยตรง

![ค้นหา Orb ในหน้าตลาด](docs/market.png)

เลือกลีก พิมพ์ชื่อภาษาอังกฤษ หรือกด **วางไอเทม** เพื่อวางข้อความจากเกม กรอกจำนวนเพื่อดูราคารวมทั้งสามสกุล คลิกหัวคอลัมน์เพื่อเรียงราคา กด Ctrl+F หรือ Cmd+F เพื่อค้นหา Esc เพื่อล้าง และ F5 เพื่ออัปเดต
ราคามาจากตลาดรวม ไม่ได้ประเมินม็อดเฉพาะชิ้น ขีดแสดงว่าไม่มีข้อมูล หน้านี้อัปเดตทุก 10 นาที ไม่จับภาพ ไม่เฝ้าคลิปบอร์ด และไม่ส่งคำค้นหรือข้อความที่วางไปยังเซิร์ฟเวอร์

## Overlay บน Windows

**F2** อ่านชื่อและจำนวน ส่วน **F3** เทียบรูปไอเทมในตาราง Ritual, กระเป๋า และ stash โดยไม่ต้องอ่านชื่อ

### อ่านชื่อไทยบนแผงแลกของ (ทดลอง)

1. กด **F8 → ราคาและหน้าจอ → อ่านชื่อไทย + อังกฤษด้วย OpenThai** แล้วบันทึก ตัวเลือกนี้ปิดไว้เมื่อเริ่มใช้โปรแกรมครั้งแรก
2. เปิดแผงแลกของไว้ด้านหน้า กด **F2** หรือคลิกซ้ายที่ปุ่มลอย แล้วรอโดยไม่กดปุ่มเดิน ครั้งแรกโหลดโมเดลและรายชื่อประมาณ 4 MB จาก Hugging Face และ GitHub เก็บไว้ในเครื่อง
3. ตรวจจำนวนกับป้ายราคา แถวที่มีชื่อไทยใช้ตารางจับคู่โดยตรง ชื่อที่กำกวม จำนวนไม่ชัด หรือไม่มีราคาตรงในลีกอาจไม่มีป้าย การอ่านซ้ำและคะแนนความมั่นใจช่วยลดข้อผิดพลาด แต่ยังอ่านผิดได้

ใช้ [OpenThai 2.2 OCR Text ของ iApp](https://huggingface.co/iapp/OpenThai2.2-OCR-Text-20261127) บน CPU และ [รายชื่อ 228 คู่จาก PoeAncientsPriceHelper v3.18.0-th.1](https://github.com/zixsorus/PoeAncientsPriceHelper/blob/07480df88b07017804478d1bbe172955ab5f0d98/src/PoeAncientsPriceHelper/locales/th.json) ที่อ้างอิง PoE2DB มี 19 คู่ที่ใช้ชื่ออังกฤษเหมือนเดิม และยังไม่ได้ยืนยันทุกชื่อในเกม รองรับแถวที่มีจำนวน เช่น 2x ตามด้วยชื่อ หากไม่มีแถวภาษาไทยจะกลับไปใช้ Windows OCR สำหรับอังกฤษ โหมดนี้ไม่ได้แปลข่าวลือ Expedition, หน้าตลาด หรือข้อความ Ctrl+C

ถ้าอ่านได้แค่ `x` โปรแกรมจะปรับกรอบแล้วอ่านจำนวนซ้ำ ถ้าข้อความท้ายชื่ออย่าง `ชั้นสูง` ถูกบังจนอ่านได้แค่ `ชั้น` จะขึ้น **ระดับไม่ชัด** ให้เลื่อนเมาส์หรือป้ายที่บังออกแล้วสแกนใหม่

**ไอเทมยูนิคที่พบได้ยาก** แสดงรูปเข็มขัด **Mageblood** เหมือน `Rare Unique Item` แม้ไม่มีจำนวน เป็นมุกสำหรับรางวัลสุ่ม ไม่ได้ยืนยันว่าจะได้เข็มขัดหรือคิดราคาเข็มขัด

ตรวจจากภาพแผงที่มีชื่อไทยด้วย `py run.py --selftest-thai panel.png` โปรแกรมจะแยกนับชื่อที่จับคู่ได้ ป้ายพิเศษ และคำเตือนโดยไม่ดึงราคา

### ปุ่มลอยและเมนู

**ปุ่มลอยขอบทอง** อยู่ด้านขวาจอเมื่อเปิดครั้งแรก ลากด้วยปุ่มซ้ายเพื่อย้าย โปรแกรมจะจำตำแหน่งเมื่อปล่อยเมาส์ เปิดหรือซ่อนได้ที่ **F8 → ราคาและหน้าจอ → แสดงปุ่มลอย**

- คลิกซ้ายเมื่อเกมอยู่ด้านหน้าเพื่ออ่านชื่อและจำนวน คลิกซ้ำเพื่อซ่อนราคา
- ตัวอย่าง **6 (2 each)** หมายถึง 3 ชิ้น รวมประมาณ 6 ชิ้นละ 2 ป้ายคำนวณจากราคาต่อชิ้นที่ปัดแล้ว ส่วนสีเขียวเลือกยอดรวมสูงสุดจากราคาก่อนปัดเมื่อเทียบหลายรายการ
- คลิกขวาเพื่อจำรูปในตาราง โหมดนี้แสดงราคาต่อชิ้นเพราะไม่อ่านจำนวน

เมื่อเปิด Overlay จะมีไอคอน **Divine Orb** ที่แถบแจ้งเตือนข้างนาฬิกา หากมองไม่เห็นให้กดลูกศร **^** เพื่อดูไอคอนที่ซ่อนอยู่

- คลิกซ้ายที่ไอคอนเพื่อเปิดการตั้งค่า
- คลิกขวาเพื่อเลือก **ตั้งค่า**, **อัปเดตราคา**, **ซ่อนราคา** หรือ **ปิดโปรแกรม**
- กด **W, A, S หรือ D** ขณะเกมอยู่ด้านหน้าเพื่อซ่อนป้าย หากกำลังสแกน โปรแกรมจะทิ้งผลรอบนั้น คลิกในเกมได้ตามปกติโดยที่ราคายังอยู่
- เปิดหรือปิดได้ที่ **F8 → ราคาและหน้าจอ → ซ่อนราคาเมื่อกด W, A, S หรือ D ในเกม** ตัวจับเวลาซ่อนอัตโนมัติทำงานแยกกัน การพิมพ์ปุ่มเหล่านี้ในช่องแชตของเกมก็ซ่อนป้ายด้วย

ปิด overlay ตัวเดิมก่อนเปิด fork นี้ การตั้งค่าแยกไว้ใน `%LOCALAPPDATA%\PoePriceCheckSyLiz` เพื่อไม่สืบทอดสิทธิ์อ่านคลิปบอร์ดจากรุ่นก่อน โหมด Ctrl+C และ Trade ปิดไว้จนกว่าจะเปิดเองใน F8 → ความเป็นส่วนตัว

## ภาพตัวอย่าง (Screenshots)

ราคาโผล่ข้างของแต่ละชิ้น — กด **F6** สลับหน่วยเงินได้สด ๆ:

| divine | exalted | chaos |
|:---:|:---:|:---:|
| ![divine](docs/divine.png) | ![exalted](docs/exalt.png) | ![chaos](docs/chaos.png) |

ใช้ได้กับหลาย panel — Runeshape Combinations, ช่องเก็บของ, Currency Exchange ฯลฯ
(ขอแค่ OCR อ่านชื่อไอเทมออก + ไอเทมอยู่ในหมวดที่ดึง ก็ตีราคาได้):

| Expedition | ช่องเก็บของ | Currency Exchange |
|:---:|:---:|:---:|
| ![expedition](docs/expedition.png) | ![bag](docs/bag.png) | ![exchange](docs/exchange.png) |

หน้าตั้งค่า (กด F8) — เลือกลีก / หน่วยเงิน / ปุ่มลัด / ความทึบ / ปิดโปรแกรม:

![settings](docs/settings-fork.png)

**ใหม่ (v0.1.6) — เช็คข่าวลือ Expedition (Island Rumours):** เอาเมาส์ชี้ **Expedition Logbook**
ให้ข่าวลือโชว์ → กด **F2** → ตารางบอกว่าแต่ละข่าวลือไป **แมพไหน / มอดเด่นอะไร / เทียร์ความคุ้ม**
(สีตามเทียร์ S–F) รองรับครบทั้ง 19 ข่าวลือ:

![expedition rumours](docs/rumours.png)

---

# วิธีใช้งาน — เลือกได้ 2 แบบ

> ⚠️ **ก่อนใช้ทุกแบบ:** ตั้งเกมเป็นโหมด **Windowed** หรือ **Borderless** (ห้าม Exclusive Fullscreen)
> ไม่งั้นจับภาพหน้าจอไม่ได้ (ได้จอดำ) และ overlay จะไม่ขึ้น

### ⚡ วิธีใช้แบบเร็ว (4 ขั้นตอน)
1. ตั้งเกมเป็น **Windowed / Borderless**
2. เปิดโปรแกรม รอมุมซ้ายบนขึ้น **"พร้อม! ได้ราคา…"**
3. ในเกมเปิดหน้าต่างของ / ค่าเงิน / รางวัล
4. กด **F2** → ราคาโผล่ข้างของ (กดอีกครั้ง = ซ่อน) · **F6** สลับหน่วยเงิน · **F8** ตั้งค่า

> 💡 ในโปรแกรมมีปุ่ม **"📖 วิธีใช้งาน"** (กด F8 → ปุ่มบนสุด) อธิบายเป็นภาษาไทยให้ในตัว

## แบบที่ 1 — ไฟล์ .exe (ง่ายสุด สำหรับผู้ใช้ทั่วไป)

ใช้ชุดที่ build จาก fork นี้ เช่น `build-onedir.bat` แล้วแตก ZIP ก่อนเปิด `PoE Price Check.exe` หรือเปิด `Settings - PoE Price Check.exe` เพื่อปรับค่าก่อนเล่น ZIP จากต้นทาง v0.1.13 ไม่มีการแก้ไขของ fork นี้ หากระบบเตือนให้หยุดตรวจแหล่งที่มาและผลสแกนก่อนเปิด

## แบบที่ 2 — รันจาก source (สำหรับสายเทค / อยากตรวจสอบโค้ดเอง)

เหมาะกับคนที่อยากอ่าน/แก้โค้ด หรือไม่อยากเชื่อใจไฟล์ .exe ของคนอื่น

**สิ่งที่ต้องมี:** Windows 10/11 + Python 3.13

```bash
# 1. โหลดโค้ด (git clone หรือ Download ZIP จาก GitHub)
git clone https://github.com/SyLiz/poe-price-check.git
cd poe-price-check

# 2. ติดตั้ง dependency (WinRT, ONNX Runtime, NumPy และ Pillow สำหรับ Overlay)
py -m pip install -r requirements.txt

# 3. เปิดโปรแกรมเต็ม (overlay)
py run.py
```

รันจาก source ได้ **เครื่องมือ terminal เพิ่ม** ที่ exe ไม่มี:

```bash
# เช็คราคาในเทอร์มินัลล้วน (ไม่ต้องเปิด overlay)
py -m poe_price "Conquerors of Wraeclast" -s "Divine Orb"
py -m poe_price "Conquerors of Wraeclast" --top 20          # โชว์ 20 อันดับแพงสุด

# เครื่องมือวินิจฉัยนี้อ่านทั้งจอหลักและพิมพ์ผลใน terminal ระวังข้อมูลส่วนตัว
py -m poe_price.scan "Conquerors of Wraeclast"

# ทดสอบ OCR ด้วยภาพว่าง
py run.py --selftest        # ต้องขึ้น "SELFTEST OK"
```

### build เป็น .exe เอง (จาก source)

อยากได้ .exe ไว้ใช้/แจกเอง — **ดับเบิลคลิก [`build.bat`](build.bat)** (หรือคำสั่งข้างล่าง)
ได้ไฟล์ `dist\PoE Price Check.exe`

```bash
py -m pip install -r requirements-build.txt
py -m PyInstaller --onefile --windowed --name "PoE Price Check" ^
  --add-data "img;img" --collect-all winrt --collect-submodules poe_price run.py
```

- `--windowed` = ไม่มีหน้าต่าง cmd (log ไปที่ `%LOCALAPPDATA%\PoePriceCheckSyLiz\log.txt`)
- `--collect-all winrt` = ฝัง Windows OCR binding (จำเป็น ไม่งั้น OCR พังในไฟล์ .exe)
- build จาก `run.py` (ไม่ใช่ `poe_price/app.py` ตรง ๆ — ไม่งั้น relative import พัง)

ไฟล์ที่ build เองไม่มีลายเซ็นผู้เผยแพร่ ตรวจ SHA-256 กับแหล่งที่เชื่อถือได้เสมอ ถ้าได้รับคำเตือน อย่าเพิ่งสรุปว่าเป็นการตรวจผิด

---

# ปุ่มลัด & การตั้งค่า

| ปุ่ม | ทำอะไร |
|------|--------|
| **F2** | แสดง/ซ่อนราคา (อ่านครั้งเดียว ค้างไว้ ไม่กะพริบ — เลื่อน/เปลี่ยนของแล้วกด F2 ใหม่) |
| **Ctrl+C** (ปุ่มของเกม) | ชี้ไอเทมแล้วกด Ctrl+C → ราคาของชิ้นนั้นขึ้นข้างเมาส์ (ดู "โหมด Ctrl+C" ข้างล่าง) |
| **F3** | จำรูปไอเทมในช่อง (Ritual / กระเป๋า / stash) → ราคาขึ้นในแต่ละช่อง (ดู "โหมดจำรูป" ข้างล่าง) |
| **F6** | สลับหน่วยเงิน: divine → exalted → chaos |
| **F8** | เปิดหน้า **ตั้งค่า** (ลีก / หน่วยเงิน / ปุ่มลัด / ความทึบ / ดึงราคาใหม่) |
| **Ctrl+Alt+Q** | ออก |

> ราคาจาก F2/F3 **หายเองใน 30 วินาที** (กดปุ่มเดิมซ้ำ = ซ่อนทันที) — ปรับเป็น 10/20/60 วินาที หรือไม่หายเองได้ใน F8
>
> **กด F8 แล้วเกมถ่ายภาพหน้าจอ / หน้าตั้งค่าไม่ขึ้น?** F8 เป็นปุ่มถ่ายภาพของเกมด้วย — เปิดไฟล์
> **`Settings - PoE Price Check.exe`** ในโฟลเดอร์เดียวกัน (หรือเปิดโปรแกรมซ้ำ) หน้าตั้งค่าจะขึ้นมาเอง แล้วเปลี่ยนปุ่มได้ที่ "ปุ่มเปิดหน้านี้"
>
> F2/F3/F6/F8 เปลี่ยนได้ในหน้า Settings. สแกนพื้นที่หน้าต่างเกมที่อยู่ด้านหน้าบนจอหลัก

## โหมดจำรูป F3 (หน้าต่างที่ไม่มีชื่อ — ตั้งแต่ v0.1.12)

หน้าต่าง Ritual / กระเป๋า / stash มีแต่ไอคอน ไม่มีชื่อให้ OCR อ่าน → เลื่อนเมาส์ออกจากไอเทม แล้วกด
**F3** โปรแกรมจะเทียบรูปในแต่ละช่องกับไอคอนของ poe.ninja แล้วขึ้นราคา **ต่อ 1 ชิ้น** ในช่องนั้น
(กดอีกครั้ง = ซ่อน). ครั้งแรกโหลดรูปไอคอนก่อน ~12 MB ครั้งเดียว

- ไอคอนหน้าตัวเลข = หน่วยเงินที่ใช้อยู่ → กด **F6** เปลี่ยนเป็น divine / exalted / chaos ได้ทันที
- ลงท้าย `+` = รูปนี้เป็นได้หลายอย่าง (Greater/Perfect, เจมหลาย level, ยูนีคหลายฐาน)
  ราคาอย่างน้อยเท่านี้ → กด Ctrl+C ดูตัวจริง
- ช่องที่ไม่มั่นใจจะเว้นไว้ ไม่เดา · rare/magic ตีราคาไม่ได้
- ยังไม่รองรับ quad tab และแท็บที่ช่องไม่เป็นตาราง (เช่น currency tab)

## โหมด Ctrl+C (แม่นกว่า F2 — ตั้งแต่ v0.1.11)

เปิด F8 → ความเป็นส่วนตัว → อ่านคลิปบอร์ด แล้วเอาเมาส์ชี้ไอเทมในเกมและกด **Ctrl+C** (ฟีเจอร์ของเกมเองที่ก๊อปข้อความไอเทม) → ราคาขึ้น
ข้างเมาส์ทันที หายเองใน 15 วินาที (หรือกด F2 ซ่อน). โปรแกรมแค่ **อ่าน** ข้อความที่เกมก๊อปให้
ไม่ได้กดปุ่มแทน — ได้ชื่อ + ฐานเป๊ะ ไม่ต้องพึ่ง OCR:

- **ยูนีค** ได้ราคาของ **ฐานนั้นจริง** (เช่น Runemastered ราคาต่างจากฐานปกติมาก) · บอกถ้ายังไม่ identify
- **currency / เจม** คูณจำนวนกองให้ (เช่น 20x Divine Orb)
- rare / magic ตีราคาตาม mod ไม่ได้ (ไม่มีข้อมูลใน poe.ninja)

**ราคาเทรดจริงจาก GGG (เลือกเปิดเอง):** ติ๊ก F8 → "ถามราคาเทรดจริงจาก pathofexile.com"
→ กด Ctrl+C บนยูนีค จะขึ้นอีกบรรทัดเป็นราคาจากเว็บเทรด = **ค่ากลางของ 10 ชิ้นที่ซื้อได้ทันที
ถูกสุด** + จำนวนที่ขายอยู่. แม่นกว่า poe.ninja สำหรับยูนีคที่คนขายน้อย. **ปิดไว้เป็นค่าเริ่มต้น**
เพราะต่อเน็ตเพิ่มอีกที่ — ไม่ใช้บัญชี/cookie ของคุณ, ถามเฉพาะตอนกด, จำผล 10 นาที (ดู SECURITY.md).
ถ้าถามถี่เกิน GGG จะให้พักสักครู่ — โปรแกรมบอกบนป้ายว่าต้องรอกี่วินาที

**ราคา (cache):** ดึงอัตโนมัติตั้งแต่ **เปิดโปรแกรม** — รอ status มุมซ้ายบนขึ้น
**"พร้อม! ได้ราคา N รายการ"** สักครู่ (ครั้งแรกใช้เวลานิดนึง) จากนั้นรีเฟรชเองทุก 10 นาที (ตั้งได้ 5-10 นาทีในหน้าตั้งค่า F8)
→ **ปกติไม่ต้องกด refresh เอง**

ต้องกด refresh เองเฉพาะตอน: status ขึ้น **"ดึงราคาไม่ได้"** (เน็ตมีปัญหาตอนเปิด) หรืออยาก
ได้ราคาล่าสุดทันทีไม่ต้องรอรอบรีเฟรช → กด **F8 → "ดึงราคาใหม่ตอนนี้"** → กด F2 อ่านใหม่

**ลีก: เปลี่ยนให้เองอัตโนมัติ** — ตอนเปิดโปรแกรม (และตอนกด "ดึงราคาใหม่ตอนนี้") ถ้าลีกที่ตั้งไว้
จบไปแล้ว โปรแกรมจะย้ายไปลีกปัจจุบันให้เอง **softcore ไป softcore, HC ไป HC** และบอกบนจอว่าย้ายจากไหนไปไหน
→ **ลีกใหม่มาไม่ต้องโหลดโปรแกรมใหม่**. Standard / Hardcore / ชื่อที่พิมพ์เองจะไม่ถูกเปลี่ยน.
อยากเลือกเองก็ได้ในหน้า Settings (F8) — รายชื่อในดรอปดาวน์ดึงจาก poe.ninja

**ไอเทมใหม่:** ชื่อไอเทมดึงจาก poe.ninja ทุกรอบ — ไอเทมใหม่ในหมวดข้างล่างตีราคาได้เอง
ไม่ต้องอัปเดตโปรแกรม. ต้องอัปเดตเฉพาะตอน poe.ninja เพิ่ม "หมวด" ใหม่ทั้งหมวด
(เช่นลีก Conquerors เพิ่มหมวด Forgemarks & Bloodmarks — รองรับแล้วตั้งแต่ v0.1.9)

## หมวดที่เช็คราคาได้

Currency · Fragments · Uncut Gems · Lineage Support Gems · Essences · Soul Cores ·
Idols · Runes · Expedition · **Verisium** (รวม Alloy) · **Omens** · **Abyssal Bones** ·
**Breach Catalysts** · **Liquid Emotions** · **Forgemarks & Bloodmarks** (Sanguar / Iron / Hide / Gold / Bloodvial)

**ยูนีค (ตั้งแต่ v0.1.10):** Weapons · Armours · Accessories · Flasks · Charms · Jewels ·
Relics · Unique Tablets

> ของในหมวดพวกนี้ ถ้า OCR อ่านชื่อออก = เช็คราคาได้
>
> **ราคายูนีคเป็นราคาคร่าว ๆ** — คือราคาเฉลี่ยที่ poe.ninja โชว์สำหรับชื่อนั้น ไม่ได้ดู roll /
> corrupt / socket ของชิ้นที่ถืออยู่จริง. ถ้าชื่อเดียวมีหลายแบบ (เช่นฐานปกติกับ Runemastered)
> จะใช้ราคาของแบบที่ขายกันเยอะสุด. ยูนีคที่ยังไม่ identify (เห็นแค่ชื่อฐาน) ตีราคาไม่ได้
>
> **ยังไม่รองรับ:** Precursor Tablets, Atziri's Temple, เจมตัด (Gems)

---

# สำหรับนักพัฒนา

## โครงสร้าง

```
poe_price/
  floating.py    ปุ่มลอยอ่านชื่อและจำรูป ลากย้ายได้
  win32.py       ส่วนติดต่อ Windows ที่ปุ่มลอยและเมนูใช้ร่วมกัน
  tray.py        ไอคอนข้างนาฬิกาและเมนู
  market.py      หน้าค้นราคาและคำนวณจำนวนข้ามแพลตฟอร์ม
  network.py     จำกัดขนาดข้อมูลและปิดการตาม redirect
  models.py      โครงข้อมูล PriceEntry / PriceSnapshot
  normalizer.py  ปรับชื่อให้เป็นมาตรฐาน (API กับ OCR match กันได้)
  client.py      ยิง poe.ninja PoE2 exchange API + parse JSON
  leagues.py     รายชื่อลีก + ย้ายลีกอัตโนมัติเมื่อลีกที่ตั้งไว้จบแล้ว
  matcher.py     fuzzy matching: gem -> exact -> prefix -> fuzzy (Levenshtein)
  repository.py  cache + auto-refresh 5-10 นาที + ค้นราคา (get / match)
  capture.py     จับภาพหน้าจอด้วย ctypes ล้วน
  ocr/           อ่านข้อความจากภาพ (pluggable engine: base.py + windows_ocr.py)
  scan.py        รวม capture + OCR + match
  icon_match.py  จำรูป: หาตารางช่อง + เทียบไอคอน (Python ล้วน)
  icons.py       จำรูป: โหลด/เก็บรูปไอคอน + ถอดรหัสรูปด้วย winrt
  icon_scan.py   จำรูป: รวม ย่อภาพ + หาตาราง + ราคา (ปุ่ม F3)
  config.py      เก็บค่าตั้งค่า (JSON ที่ %LOCALAPPDATA%\PoePriceCheckSyLiz)
  overlay.py     หน้าต่างโปร่งแสง คลิกทะลุ วาดราคา (tkinter + ctypes)
  clipboard.py   โหมด Ctrl+C: เลขลำดับ clipboard + ตำแหน่งเมาส์ (อ่านอย่างเดียว)
  item_text.py   แยกข้อความไอเทมที่เกมก๊อปให้ (ชื่อ / ฐาน / rarity / จำนวนกอง)
  clip_price.py  ตีราคาไอเทมจาก Ctrl+C (exact + ราคายูนีคแยกตามฐาน)
  trade.py       ราคาเทรดจริงจาก GGG (เลือกเปิดเอง, rate limit + cache)
  hotkeys.py     global hotkey (RegisterHotKey, ctypes)
  settings.py    หน้าต่างตั้งค่า (ttk)
  app.py         ตัวโปรแกรมหลัก (overlay + hotkey + worker)
  __main__.py    CLI เช็คราคา
run.py           entry point (สำหรับ build .exe)
tests/           เทสต์ offline (ไม่ยิงเน็ต/ไม่แตะหน้าจอ)
```

## ใช้เป็น library

```python
from poe_price import PriceRepository

repo = PriceRepository(league="Conquerors of Wraeclast")
repo.fetch()
entry = repo.get("Divine Orb")          # exact -> PriceEntry | None
result = repo.match("divlne orb")       # fuzzy: ทนชื่อเพี้ยน (สำหรับ OCR)
if result.matched():
    print(result.key, result.entry.divine_value, result.entry.chaos_value)
```

## รันเทสต์

```bash
py -m unittest discover -s tests -v
```

## API & การจับคู่ราคา

`GET https://poe.ninja/poe2/api/economy/exchange/current/overview?league=<ลีก>&type=<หมวด>`

ดึง 15 หมวด (type ภายในบางตัวไม่ตรง slug): `Currency`, `Fragments`, `UncutGems`,
`LineageSupportGems`, `Essences`, `SoulCores`, `Idols`, `Runes`, `Expedition`,
`Verisium`, `Ritual`, `Abyss`, `Breach`, `Delirium`, `Forgemarks`.

ยูนีค: `GET https://poe.ninja/poe2/api/economy/stash/current/item/overview?league=<ลีก>&type=<หมวด>`
— `UniqueWeapons`, `UniqueArmours`, `UniqueAccessories`, `UniqueFlasks`, `UniqueCharms`,
`UniqueJewels`, `UniqueSanctumRelics`, `UniqueTablets` (ชื่อซ้ำเลือก non-corrupted ที่ listing
เยอะสุด; ชื่อชนกับ exchange ให้ exchange ชนะ). ราคาแปลงเป็น divine /
exalted / chaos ผ่าน `core.rates`. การจับคู่ชื่อ: gem (ปักหมุดชนิด+เลเวล) → exact →
prefix (≥10 ตัว) → fuzzy Levenshtein (>0.84) + แก้ OCR อ่านเลขเพี้ยน (1↔l/I) ใน parse_quantity

## การใช้ทรัพยากร

- **ไม่มีราคาโชว์ = ซ่อนหน้าต่าง overlay** — ไม่ให้ Windows ต้องผสมภาพทับเกมทุกเฟรม (GPU).
  ข้อความสถานะมุมซ้ายบนจึงหายเองใน 10 วินาที
- **ลำดับความสำคัญต่ำกว่าปกติ** — แย่ง CPU กันเมื่อไหร่ เกมได้ก่อน
- **สแกนเฉพาะตอนกดปุ่ม** ไม่มีการจับภาพ/OCR วนเบื้องหลัง
- คลังไอคอนของ F3 (ขนาดขึ้นอยู่กับจำนวนรูป) ถูกทิ้งเมื่อไม่ได้กด F3 นาน 3 นาที

---

# เครดิต & ข้อมูลราคา (Credits)

ข้อมูลราคาทั้งหมดมาจาก **[poe.ninja](https://poe.ninja/poe2)** — ขอบคุณที่ทำข้อมูลเศรษฐกิจ
PoE2 ให้ชุมชนใช้ฟรี 🙏 โปรแกรมนี้ดึงข้อมูลแบบ **เบามือ** (cache + รีเฟรชทุก 5-10 นาที,
อ่านอย่างเดียว ไม่ redistribute) โปรแกรมนี้ไม่ได้สังกัด poe.ninja หรือ Grinding Gear Games

ราคาเทรดจริง (ถ้าเปิดเอง) มาจาก Trade API ของ [pathofexile.com](https://www.pathofexile.com/trade2) —
ถามทีละชิ้นตามที่ผู้เล่นกด และทำตาม rate limit ที่ GGG กำหนด

# สนับสนุน (Support)

โปรแกรมนี้ฟรีและโอเพนซอร์สเต็มตัว ไม่มีล็อกฟีเจอร์ ไม่มีโฆษณา
ถ้าอยากสนับสนุนให้พัฒนาต่อ → **สมัครสมาชิกช่อง [Nokranger (YouTube)](https://www.youtube.com/c/NokrangerChannel/join)** 🙏
(หรือกดได้จากในแอป: หน้า Settings → ปุ่ม F8)

# License

[MIT License](LICENSE) © Nokranger

โอเพนซอร์ส ใช้/แก้/แจกต่อได้อย่างอิสระ
