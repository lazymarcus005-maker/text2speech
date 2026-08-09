# Text-to-Speech Server (Claude Code Hook)

TTS server ที่อ่านข้อความออกเสียงผ่าน backend ออฟไลน์ (pyttsx3 → espeak-ng) ใช้กับ **Claude Code hooks** ได้ พร้อม API ที่ใช้งานง่าย และ Docker Compose ready

เดิมเป็น `http.server` ตอนนี้เป็น **FastAPI** แล้ว (ไฟล์หลักคือ `app.py` ส่วน `server.py` เก็บไว้ backward compatible)

---

## ✨ API Endpoints

| Method | Path          | คำอธิบาย                                            |
|--------|---------------|-----------------------------------------------------|
| GET    | `/api/health` | Health check + ตรวจ backend ที่ใช้                   |
| POST   | `/api/speak`  | พูดข้อความ                                          |
| POST   | `/api/hook`   | รับ raw Claude Code hook JSON payload               |
| GET    | `/`           | รายการ endpoints                                    |

### GET /api/health
```bash
curl http://localhost:8765/api/health
# {"status":"ok","backend":"pyttsx3"}
```

### POST /api/speak
```bash
curl -X POST http://localhost:8765/api/speak \
  -H "Content-Type: application/json" \
  -d '{"message": "Hello, this is a test", "rate": 160}'
# {"spoken":"Hello, this is a test","backend":"pyttsx3"}
```
- `message` (required) — ข้อความที่จะพูด
- `rate` (optional, default 160) — ความเร็วในการพูด

### POST /api/hook
รับ JSON payload ของ Claude Code hook (Notification / Stop) แล้วแยกข้อความมาพูดให้
```bash
curl -X POST http://localhost:8765/api/hook \
  -H "Content-Type: application/json" \
  -d '{"hook_event_name":"Notification","message":"Task complete"}'
```

---

## 🐳 วิธีรันด้วย Docker Compose (แนะนำ)

```bash
# copy env (optional ถ้าอยาก override พอร์ต)
cp .env.example .env

# build + start
docker compose up -d --build

# ตรวจสถานะ
docker compose ps

# ทดสอบ
curl http://localhost:8765/api/health
```

ปิดเครื่อง / ลบ:
```bash
docker compose down
docker compose down -v   # ลบ volume ด้วย
```

พอร์ต default คือ `8765` อยากเปลี่ยนแก้ใน `docker-compose.yml` หรือ `.env`
(เปลี่ยน `8765:8765` ฝั่งซ้าย เช่น `9000:8765` = เปิดพอร์ต 9000 ภายนอก)

---

## 💻 วิธีรันแบบ Local (ไม่ใช้ Docker)

```bash
# ติดตั้ง dependency + espeak-ng (Linux)
sudo apt-get install -y espeak-ng libespeak-ng1   # หรือใช้ install.sh
pip install -r requirements.txt

# รัน
uvicorn app:app --host 0.0.0.0 --port 8765
# หรือ
python app.py
```

---

## 🤖 ใช้กับ Claude Code hooks

เอา endpoint `/api/hook` ไปใส่ใน `~/.claude/settings.json` ของเครื่องที่รัน Claude Code (เช่น remote) โดยชี้ไปที่ IP/พอร์ตของเครื่องที่รัน TTS:

```json
{
  "hooks": {
    "Notification": [{"matcher": "", "hooks": [{"type": "command",
      "command": "curl -s -X POST http://<tts-host>:8765/api/hook -H 'Content-Type: application/json' -d @-"}]}],
    "Stop": [{"matcher": "", "hooks": [{"type": "command",
      "command": "curl -s -X POST http://<tts-host>:8765/api/hook -H 'Content-Type: application/json' -d @-"}]}]
  }
}
```

> 💡 ใช้ `POST /api/hook` แทน `/hook` ตัวเดิมก็ได้ — backward compatible

---

## 🛠 ไฟล์หลัก

| ไฟล์               | บทบาท                                            |
|--------------------|--------------------------------------------------|
| `app.py`           | FastAPI server หลัก (ใหม่)                       |
| `tts.py`           | engine พูดเสียง (pyttsx3 / espeak-ng) — ไม่แก  |
| `hook.py`          | hook script สำหรับรันตรง ๆ                       |
| `server.py`        | server ตัวเดิม (เก็บไว้ backward compatible)      |
| `Dockerfile`       | build image                                      |
| `docker-compose.yml` | orchestrator                                    |
| `.env.example`     | ตัวอย่าง config                                  |

---

## 📦 Docker Image

Image ใช้ `python:3.11-slim` + ติดตั้ง `espeak-ng` เป็น system dep ให้ pyttsx3 มี backend ออฟไลน์ในตัว
