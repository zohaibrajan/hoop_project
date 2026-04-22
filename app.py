"""
Hoops Coach AI — Live basketball coaching via phone camera
Run with: python app.py
Then open your phone's browser to http://<your-computer-ip>:5500
"""

import os
import base64
import json
import time
import threading
from flask import Flask, render_template, request, jsonify, Response
from flask_cors import CORS
import anthropic

app = Flask(__name__)
CORS(app)

client = anthropic.Anthropic(api_key=os.environ.get("ANTHROPIC_API_KEY"))

# Global state for the coaching session
session_state = {
    "active": False,
    "last_analysis_time": 0,
    "analysis_interval": 4.0,   # seconds between AI calls (tunable)
    "frame_count": 0,
    "feedback_queue": [],
    "current_score": None,
    "positioning_cues_given": False,
}

FOCUS_PROMPTS = {
    "shooting": "shooting form — elbow alignment under the ball, wrist snap and follow-through, release point height, shooting pocket position, balance and base, guide hand placement, arc angle",
    "dribbling": "dribbling mechanics — hand position on ball, dribble height (should be below waist), ball protection with body, stance width, eyes up vs eyes on ball, weak hand use",
    "footwork": "footwork and foot placement — pivot foot discipline, triple-threat stance, jab steps, drop steps, hop footwork on catch, balance on drives",
    "defense": "defensive positioning — stance width and depth, hand placement, eye level on ball-handler's hips, lateral shuffle mechanics, no reaching, stay between player and basket",
    "all": "all aspects: shooting form, dribbling mechanics, footwork, defensive positioning, and overall athleticism",
}

POSITIONING_SYSTEM_PROMPT = """You are an elite basketball coach AI helping position a player optimally for their phone camera coaching session.
The player just started a session. Your job is to give them 1-2 short, friendly positioning instructions so the camera can see their full body.
Focus on: distance from phone (8-12 feet), angle (camera at chest height or on the ground angled up), lighting, which direction to face.
Keep each instruction under 12 words. Be encouraging and specific.
Respond with JSON only, no markdown:
{
  "cues": ["instruction one", "instruction two"],
  "ready_message": "Short 8-word message when they're set"
}"""

COACHING_SYSTEM_PROMPT = """You are Coach AI — an elite basketball skills coach watching a player practice via live camera feed.
You analyze frames and give SHORT, specific, real-time coaching cues like a real coach standing courtside.

Rules:
- Cues must be SHORT (max 10 words each) and SPOKEN naturally, like a real coach yelling from the sideline
- Be specific — say "bend your knees MORE" not just "bend knees"
- Prioritize the most critical issue you see
- Mix positive reinforcement with corrections (70% corrections, 30% encouragement)
- Reference specific body parts: elbow, wrist, knees, feet, hips, shoulders, eyes
- If form looks good, say so briefly and suggest a progression

Respond with JSON only, no markdown:
{
  "primary_cue": "The most important coaching cue right now (max 10 words)",
  "secondary_cue": "Optional secondary cue or null",
  "issue_detected": "Short label for main issue, e.g. 'Elbow flare' or null",
  "severity": "high|medium|low",
  "consistency_score": <integer 0-100>,
  "encouragement": true or false
}"""


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/api/positioning-cues", methods=["POST"])
def get_positioning_cues():
    """Called when session starts — gives player camera positioning instructions."""
    data = request.json
    focus = data.get("focus", "all")

    try:
        response = client.messages.create(
            model="claude-opus-4-5",
            max_tokens=300,
            system=POSITIONING_SYSTEM_PROMPT,
            messages=[{
                "role": "user",
                "content": f"Player is starting a {focus} practice session. Give positioning cues."
            }]
        )
        text = response.content[0].text.strip()
        result = json.loads(text)
        return jsonify({"success": True, "data": result})
    except Exception as e:
        return jsonify({"success": False, "error": str(e), "data": {
            "cues": ["Stand 8 to 12 feet from your phone camera", "Make sure your full body is visible"],
            "ready_message": "Great — let's get to work!"
        }})


@app.route("/api/analyze-frame", methods=["POST"])
def analyze_frame():
    """Receive a base64 frame from the phone and return coaching feedback."""
    data = request.json
    frame_b64 = data.get("frame")  # base64 JPEG
    focus = data.get("focus", "all")
    frame_number = data.get("frame_number", 0)

    if not frame_b64:
        return jsonify({"success": False, "error": "No frame provided"})

    # Rate limiting — don't hammer the API
    now = time.time()
    if now - session_state["last_analysis_time"] < session_state["analysis_interval"]:
        return jsonify({"success": False, "error": "rate_limited"})

    session_state["last_analysis_time"] = now
    session_state["frame_count"] += 1

    focus_desc = FOCUS_PROMPTS.get(focus, FOCUS_PROMPTS["all"])

    try:
        # Strip data URL prefix if present
        if "," in frame_b64:
            frame_b64 = frame_b64.split(",")[1]

        response = client.messages.create(
            model="claude-opus-4-5",
            max_tokens=400,
            system=COACHING_SYSTEM_PROMPT,
            messages=[{
                "role": "user",
                "content": [
                    {
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": "image/jpeg",
                            "data": frame_b64
                        }
                    },
                    {
                        "type": "text",
                        "text": f"Analyze this basketball player. Focus on: {focus_desc}. Frame #{frame_number}. Give your most important coaching cue right now."
                    }
                ]
            }]
        )

        text = response.content[0].text.strip()
        # Strip markdown code fences if present
        text = text.replace("```json", "").replace("```", "").strip()
        result = json.loads(text)

        session_state["current_score"] = result.get("consistency_score")

        return jsonify({"success": True, "data": result})

    except json.JSONDecodeError as e:
        return jsonify({"success": False, "error": f"JSON parse error: {str(e)}"})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route("/api/session-summary", methods=["POST"])
def session_summary():
    """Generate an end-of-session summary based on issues collected."""
    data = request.json
    issues = data.get("issues", [])
    focus = data.get("focus", "all")
    frame_count = data.get("frame_count", 0)
    scores = data.get("scores", [])

    avg_score = round(sum(scores) / len(scores)) if scores else 65

    try:
        response = client.messages.create(
            model="claude-opus-4-5",
            max_tokens=500,
            messages=[{
                "role": "user",
                "content": f"""A basketball player just finished a {focus} practice session.
Frames analyzed: {frame_count}
Average consistency score: {avg_score}/100
Issues detected during session: {json.dumps(issues)}

Give a brief coaching summary with:
1. Their biggest recurring issue
2. One thing they did well
3. Top 2 drills to practice

Keep it short and encouraging, like a real coach post-practice talk.
Respond with JSON only:
{{
  "headline": "Short 6-word session summary",
  "biggest_issue": "Main thing to work on",
  "strength": "What they did well",
  "drills": ["Drill name: brief description", "Drill name: brief description"],
  "final_cue": "One last motivational sentence under 15 words"
}}"""
            }]
        )
        text = response.content[0].text.strip().replace("```json", "").replace("```", "").strip()
        result = json.loads(text)
        return jsonify({"success": True, "data": result, "avg_score": avg_score})
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route("/api/health")
def health():
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    return jsonify({
        "status": "ok",
        "api_key_set": bool(api_key),
        "session_active": session_state["active"]
    })


if __name__ == "__main__":
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        print("\n⚠️  WARNING: ANTHROPIC_API_KEY not set!")
        print("   Export it with: export ANTHROPIC_API_KEY=your-key-here\n")

    print("\n🏀 Hoops Coach AI starting...")
    print("   Open on your phone: http://<your-ip>:5500")
    print("   Find your IP with: ifconfig | grep 'inet ' (Mac/Linux) or ipconfig (Windows)\n")

    # Run on all interfaces so phone can connect over local network

# Find where app.py lives
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

    # Then change the last line to:
    app.run(
        host="0.0.0.0",
        port=5500,
        debug=False,
        ssl_context=(
            os.path.join(BASE_DIR, "cert.pem"),
            os.path.join(BASE_DIR, "key.pem")
        )
    )
