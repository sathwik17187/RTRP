# ============================================================
# ONE-CELL FOOTBALL SCOUT — 100% LOCAL, NO API, NO YOLO
# ============================================================

import subprocess, sys

def install(pkg):
    subprocess.check_call([sys.executable, "-m", "pip", "install", "-q", pkg])

print("📦 Installing dependencies...")
install("fastapi")
install("uvicorn")
install("python-multipart")
install("opencv-python-headless")
install("numpy")

print("✅ All packages installed.\n")

# ============================================================
import os, time, threading, shutil
import cv2
import numpy as np
import uvicorn
import joblib
import pdfplumber
import pandas as pd
import json
import re
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

UPLOAD_DIR  = "/tmp/scout_uploads"
os.makedirs(UPLOAD_DIR, exist_ok=True)

# ── Load ML Components ──────────────────────────────────────
try:
    INJURY_MODEL = joblib.load('football_injury_model.pkl')
    LABEL_ENCODERS = joblib.load('label_encoders.pkl')
    print("✅ ML Model and Encoders loaded successfully.")
except Exception as e:
    print("⚠️ Warning: Failed to load ML models:", e)
    INJURY_MODEL = None
    LABEL_ENCODERS = None

# ============================================================
# CORE ANALYSIS — pure OpenCV motion + blob detection
# ============================================================

def analyze_video(path: str) -> dict:
    print(f"🎬 Analyzing: {os.path.basename(path)}")

    cap       = cv2.VideoCapture(path)
    total     = int(cap.get(cv2.CAP_PROP_FRAME_COUNT))
    fps       = cap.get(cv2.CAP_PROP_FPS) or 30
    duration  = total / fps

    print(f"📊 {total} frames @ {fps:.0f}fps — {duration:.1f}s")

    # ── Background subtractor for motion detection ─────────
    fgbg         = cv2.createBackgroundSubtractorMOG2(
                       history=200, varThreshold=50, detectShadows=False)

    motion_per_frame = []
    player_positions = []  # list of (frame_idx, cx, cy, area)

    # Skip frames to speed up analysis on laptop CPU
    sample_step = 5
    frame_idx   = 0

    while True:
        ret, frame = cap.read()
        if not ret:
            break

        if frame_idx % sample_step == 0:
            # Resize small for speed
            small     = cv2.resize(frame, (320, 180))
            gray      = cv2.cvtColor(small, cv2.COLOR_BGR2GRAY)
            fgmask    = fgbg.apply(gray)

            # Remove noise
            kernel    = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
            fgmask    = cv2.morphologyEx(fgmask, cv2.MORPH_OPEN, kernel)
            fgmask    = cv2.dilate(fgmask, kernel, iterations=2)

            # Find contours = moving blobs = players
            contours, _ = cv2.findContours(
                fgmask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)

            motion_total = 0
            for cnt in contours:
                area = cv2.contourArea(cnt)
                if 30 < area < 2000:  # filter noise + too-large blobs
                    M  = cv2.moments(cnt)
                    if M["m00"] != 0:
                        cx = int(M["m10"] / M["m00"])
                        cy = int(M["m01"] / M["m00"])
                        player_positions.append((frame_idx, cx, cy, area))
                        motion_total += area

            motion_per_frame.append((frame_idx, motion_total))

        # Removed artificial delay to run at actual speed on your laptop
        frame_idx += 1

    cap.release()

    if not player_positions:
        raise ValueError("No motion detected in video.")

    # ── Split video into 3 phases ──────────────────────────
    phase_size  = total // 3
    phases      = {
        "Opening"    : [p for p in player_positions if p[0] < phase_size],
        "Transition" : [p for p in player_positions if phase_size <= p[0] < 2 * phase_size],
        "Finish"     : [p for p in player_positions if p[0] >= 2 * phase_size],
    }

    def phase_stats(pts):
        if not pts:
            return {"count": 0, "avg_x": 0, "avg_y": 0, "peak_motion": 0}
        xs      = [p[2] for p in pts]  # note: 320px wide scaled
        ys      = [p[3] for p in pts]
        areas   = [p[3] for p in pts]
        return {
            "count"       : len(pts),
            "avg_x"       : round(float(np.mean(xs)), 1),
            "avg_y"       : round(float(np.mean(ys)), 1),
            "peak_motion" : round(float(max(areas)), 1)
        }

    stats = {phase: phase_stats(pts) for phase, pts in phases.items()}

    # ── Peak activity frame ────────────────────────────────
    if motion_per_frame:
        peak_frame = max(motion_per_frame, key=lambda x: x[1])[0]
        peak_time  = round(peak_frame / fps, 1)
    else:
        peak_time  = 0.0

    # ── Total blobs detected (rough player count) ──────────
    all_areas   = [p[3] for p in player_positions]
    avg_motion  = round(float(np.mean(all_areas)), 1) if all_areas else 0

    # ── Simple activity grade ──────────────────────────────
    if avg_motion > 500:
        grade = "A"
        summary = "High intensity, rapid transitions, clinical finish."
    elif avg_motion > 250:
        grade = "B"
        summary = "Good movement patterns with clear tactical intent."
    elif avg_motion > 100:
        grade = "C"
        summary = "Moderate activity. Some hesitation in transition phase."
    else:
        grade = "D"
        summary = "Low motion detected. Possible static play or camera issue."

    # ── Build report ───────────────────────────────────────
    report = f"""
### Tactical Analysis Report: Goal Sequence Tracking

Video duration: {duration:.1f}s | Frames analyzed: {len(motion_per_frame)} samples

---
#### 1. Phase Breakdown

**Opening Phase**
- Detected blobs: {stats['Opening']['count']}
- Avg position (x,y): ({stats['Opening']['avg_x']}, {stats['Opening']['avg_y']})
- Peak motion area: {stats['Opening']['peak_motion']}

**Transition Phase**
- Detected blobs: {stats['Transition']['count']}
- Avg position (x,y): ({stats['Transition']['avg_x']}, {stats['Transition']['avg_y']})
- Peak motion area: {stats['Transition']['peak_motion']}

**Finishing Phase**
- Detected blobs: {stats['Finish']['count']}
- Avg position (x,y): ({stats['Finish']['avg_x']}, {stats['Finish']['avg_y']})
- Peak motion area: {stats['Finish']['peak_motion']}

---
#### 2. Movement Pattern

- Peak activity moment: {peak_time}s into the sequence
- Average motion intensity: {avg_motion}
- Total motion events detected: {len(player_positions)}

---
#### 3. Scout's Verdict

- **Grade**: {grade}
- **Summary**: {summary}
- **Coaching Tip**: Focus on the transition phase ({phase_size // int(fps)}s mark) where the most positional shifts occurred.
"""

    return {
        "status"      : "success",
        "duration_s"  : round(duration, 1),
        "peak_time_s" : peak_time,
        "grade"       : grade,
        "report"      : report.strip()
    }

# ============================================================
# FASTAPI APP
# ============================================================

app = FastAPI(title="Football Scout API - Local")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/")
def root():
    return {"status": "Football Scout API is running 🟢 (Local Mode)"}

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/analyze")
async def analyze(file: UploadFile = File(...)):
    allowed = [".mp4", ".avi", ".mov", ".mkv", ".webm"]
    ext = os.path.splitext(file.filename)[-1].lower()
    if ext not in allowed:
        raise HTTPException(status_code=400, detail=f"Unsupported file type: {ext}")

    save_path = os.path.join(UPLOAD_DIR, file.filename)
    with open(save_path, "wb") as f:
        shutil.copyfileobj(file.file, f)

    print(f"📁 File saved: {save_path}")

    try:
        result = analyze_video(save_path)
        return JSONResponse(result)
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if os.path.exists(save_path):
            os.remove(save_path)

@app.post("/predict-injury")
async def predict_injury(file: UploadFile = File(None), data: str = Form(None)):
    if not INJURY_MODEL:
        raise HTTPException(status_code=500, detail="ML Model not loaded.")
        
    stats = {}
    if file:
        try:
            with pdfplumber.open(file.file) as pdf:
                text = "\n".join(page.extract_text() for page in pdf.pages if page.extract_text())
            features = ['Age', 'Height_cm', 'Weight_kg', 'Training_Hours_Per_Week', 'Matches_Played_Past_Season', 'Previous_Injury_Count', 'Knee_Strength_Score', 'Hamstring_Flexibility', 'Reaction_Time_ms', 'Balance_Test_Score', 'Sprint_Speed_10m_s', 'Agility_Score', 'Sleep_Hours_Per_Night', 'Stress_Level_Score', 'Nutrition_Quality_Score', 'Warmup_Routine_Adherence']
            for f in features:
                match = re.search(fr"{f.replace('_', ' ')}:\s*([\d.]+)", text, re.IGNORECASE)
                if match:
                    stats[f] = float(match.group(1))
            pos_match = re.search(r"Position:\s*([A-Za-z]+)", text, re.IGNORECASE)
            if pos_match:
                stats['Position'] = pos_match.group(1).strip()
        except Exception as e:
            raise HTTPException(status_code=400, detail=f"PDF Parsing error: {str(e)}")
    elif data:
        try:
            stats = json.loads(data)
        except:
            raise HTTPException(status_code=400, detail="Invalid JSON data.")
    else:
        raise HTTPException(status_code=400, detail="Provide file or data.")

    features_order = ['Age', 'Height_cm', 'Weight_kg', 'Position', 'Training_Hours_Per_Week', 'Matches_Played_Past_Season', 'Previous_Injury_Count', 'Knee_Strength_Score', 'Hamstring_Flexibility', 'Reaction_Time_ms', 'Balance_Test_Score', 'Sprint_Speed_10m_s', 'Agility_Score', 'Sleep_Hours_Per_Night', 'Stress_Level_Score', 'Nutrition_Quality_Score', 'Warmup_Routine_Adherence', 'Injury_Next_Season']
    
    defaults = {
        'Age': 25.0, 'Height_cm': 180.0, 'Weight_kg': 75.0, 'Position': 'Midfielder',
        'Training_Hours_Per_Week': 15.0, 'Matches_Played_Past_Season': 30.0,
        'Previous_Injury_Count': 1.0, 'Knee_Strength_Score': 80.0, 'Hamstring_Flexibility': 7.0,
        'Reaction_Time_ms': 250.0, 'Balance_Test_Score': 8.0, 'Sprint_Speed_10m_s': 1.5,
        'Agility_Score': 8.0, 'Sleep_Hours_Per_Night': 8.0, 'Stress_Level_Score': 5.0,
        'Nutrition_Quality_Score': 8.0, 'Warmup_Routine_Adherence': 9.0, 'Injury_Next_Season': 0.0
    }
    
    for k in stats:
        if k in defaults and k != 'Position':
            try:
                defaults[k] = float(stats[k])
            except:
                pass
        elif k == 'Position':
            defaults[k] = str(stats[k])
            
    try:
        pos = defaults['Position']
        pos_enc = LABEL_ENCODERS['Position'].transform([pos])[0]
    except Exception:
        pos_enc = 0
    defaults['Position'] = pos_enc
    
    df = pd.DataFrame([defaults], columns=features_order)
    try:
        prediction = int(INJURY_MODEL.predict(df)[0])
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Prediction error: {str(e)}")
    
    return {"riskLevel": prediction, "extractedStats": stats}

# ============================================================
# START SERVER
# ============================================================

if __name__ == "__main__":
    print("\n" + "="*60)
    print("🚀 Starting FastAPI server locally...")
    print("✅ YOUR API IS LIVE ON LOCALHOST!")
    print("🔗 Base URL : http://localhost:8000")
    print("📋 Analyze  : http://localhost:8000/analyze  [POST]")
    print("❤️  Health   : http://localhost:8000/health   [GET]")
    print("="*60)
    print("\n📌 Test with curl:")
    print('curl -X POST "http://localhost:8000/analyze" -F "file=@your_video.mp4"')
    print("\n⚠️  Press Ctrl+C to stop the server.\n")
    
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
