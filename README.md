# 🏀 Hoops Coach AI — Local Setup Guide

A real-time AI basketball coach that watches you practice through your phone's camera and gives live spoken audio coaching cues.

---

## How It Works

1. You open the app on your **phone browser**
2. Your phone camera streams your practice session
3. Every few seconds, a frame is sent to Claude's Vision API
4. Claude analyzes your body position, shooting form, dribbling, footwork, etc.
5. The app **speaks coaching cues aloud** through your phone speaker in real time
6. At the end, you get a full session summary with recommended drills

---

## Quick Start

### Step 1 — Install Python dependencies

```bash
cd hoops-coach
pip install -r requirements.txt
```

### Step 2 — Set your Anthropic API key

**Mac / Linux:**
```bash
export ANTHROPIC_API_KEY=sk-ant-your-key-here
```

**Windows (Command Prompt):**
```cmd
set ANTHROPIC_API_KEY=sk-ant-your-key-here
```

**Windows (PowerShell):**
```powershell
$env:ANTHROPIC_API_KEY = "sk-ant-your-key-here"
```

Get your API key at: https://console.anthropic.com/

### Step 3 — Find your computer's local IP address

**Mac / Linux:**
```bash
ifconfig | grep "inet " | grep -v 127.0.0.1
```

**Windows:**
```cmd
ipconfig
```

Look for something like `192.168.1.42` — this is your local IP.

### Step 4 — Start the server

```bash
python app.py
```

You'll see:
```
🏀 Hoops Coach AI starting...
   Open on your phone: http://<your-ip>:5500
```

### Step 5 — Open on your phone

Make sure your phone and computer are on the **same WiFi network**.

Open your phone's browser and go to:
```
http://192.168.1.42:5500
```
(replace with your actual IP from Step 3)

> **iOS tip:** Safari works best on iPhone for camera + audio access.
> **Android tip:** Chrome works best on Android.

---

## Phone Setup Tips

- **Camera placement:** Put your phone 8–12 feet away, at chest height or on the floor angled upward
- **Lighting:** Face a light source — don't have bright light behind you
- **Volume:** Turn your phone volume UP — the coach speaks through the speaker
- **Full body:** Make sure your entire body (head to feet) is visible

---

## Settings Explained

| Setting | Options | Notes |
|---------|---------|-------|
| Focus | Full / Shooting / Dribbling / Footwork / Defense | Narrows what the AI looks for |
| Camera | Back / Front | Back camera = better quality for setup on a table/tripod |
| Analysis Speed | Fast (2s) / Balanced (4s) / Detailed (7s) | Faster uses more API credits |

---

## Tuning the Coach

You can adjust these in `app.py`:

- **`COACHING_SYSTEM_PROMPT`** — Change the coach's personality, cue style, language
- **`analysis_interval`** — Default gap between frames (seconds)
- **`FOCUS_PROMPTS`** — Customize what each focus mode looks for

---

## Project Structure

```
hoops-coach/
├── app.py                  ← Flask server + Claude API calls
├── requirements.txt        ← Python dependencies
├── templates/
│   └── index.html          ← Phone UI (4 screens)
└── static/
    ├── css/style.css       ← Dark athletic UI theme
    └── js/coach.js         ← Camera, frame capture, TTS, API calls
```

---

## Troubleshooting

**Camera won't start on phone**
- Must be accessed via HTTP on local network (not localhost)
- iOS: use Safari, allow camera when prompted
- Android: use Chrome, allow camera when prompted

**No audio / TTS not speaking**
- Make sure phone volume is turned up
- On iOS, tap the screen once first (browser requires a user gesture to enable audio)
- Try unmuting with the speaker icon during the session

**"API not connected" warning**
- Make sure `ANTHROPIC_API_KEY` is set before running `python app.py`
- Restart the server after setting the key

**Phone can't reach the server**
- Verify phone and computer are on the same WiFi
- Check your IP address again with `ifconfig` or `ipconfig`
- Make sure no firewall is blocking port 5500

---

## API Usage & Cost

Each frame analysis uses ~500–800 tokens (vision request).

Rough cost estimates at 4-second intervals for a 10-minute session:
- ~150 API calls
- ~$0.10–0.20 per session (Claude Opus)

Use "Balanced (4s)" or "Detailed (7s)" to keep costs lower.

---

## Future Ideas

- [ ] Pose estimation overlay (MediaPipe / MoveNet running locally in browser)
- [ ] Rep counting (count jump shots, dribble moves)
- [ ] Multi-angle support (second camera angle)
- [ ] Session recording + highlight export
- [ ] Custom drill programs that adapt to detected weaknesses
