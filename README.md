# ScoutTalent AI - Football Scouting & Injury Prediction

![Logo](https://res.cloudinary.com/dhuado5jg/image/upload/v1760805592/logowithbg_yqkneu.png)

ScoutTalent is a comprehensive football scouting and talent management platform. It leverages AI and Machine Learning to provide objective player evaluations, video-based performance analysis, and predictive injury risk assessment.

## Key Features
- **Objective Scouting**: Points-based evaluation using performance metrics.
- **Video Analysis**: Automated player tracking and tactical reporting from match footage.
- **ML Injury Predictor**: Random Forest-based injury risk assessment from health reports (PDF or manual stats).
- **Player Marketplace**: Agents can list players for clubs to discover and shortlist.
- **Real-time Chat**: Secure communication between scouts, agents, and players.
- **AI Assistant**: LLM-powered scouting and physiotherapist analysis.

## Requirements

### Frontend
- **Node.js**: v20+ 
- **Vite + React**: v5+
- **Tailwind CSS**: For premium styling

### Backend (Node.js)
- **Express**: v4+
- **MongoDB**: Atlas or local instance
- **Socket.io**: For real-time messaging
- **Ollama**: Local LLM server for AI chat and analysis

### AI Service (Python)
- **FastAPI**: For high-performance API endpoints
- **scikit-learn**: For Random Forest ML models
- **pdfplumber**: For health report extraction
- **pandas & joblib**: For data processing and model loading
- **OpenCV & Ultralytics (YOLO)**: For video tracking analysis

## Setup & Installation

1. **Clone the repository**:
   ```bash
   git clone https://github.com/sathwik17187/RTRP.git
   cd RTRP
   ```

2. **Backend Setup**:
   ```bash
   cd Backend
   npm install
   ```
   Create a `.env` file in the `Backend` folder:
   ```env
   MONGO_URI=your_mongodb_uri
   OLLAMA_BASE_URL=http://localhost:11434
   OLLAMA_MODEL=moondream:latest
   ```

3. **Python AI Setup**:
   ```bash
   # In the Backend folder
   pip install fastapi uvicorn scikit-learn joblib pdfplumber pandas ultralytics opencv-python
   ```

4. **Frontend Setup**:
   ```bash
   cd ../ScoutTalent
   npm install
   ```

## Running the Application

To run the full application, you need to open **four separate terminals**:

### Terminal 1: React Frontend
```bash
cd ScoutTalent
npm run dev
```

### Terminal 2: Python AI Service
```bash
cd Backend
python3 local_scout_api.py
```

### Terminal 3: Node.js Main Backend
```bash
cd Backend
node Plimg.js
```

### Terminal 4: Real-time Chat Server
```bash
cd Backend
node chat.js
```

Open your browser at `http://localhost:5173`.

## Preview
![Home Page](https://res.cloudinary.com/dhuado5jg/image/upload/v1760806311/0f4fc1f0-3c6d-49ec-b579-e254cb58c10b.png)
![Market Page](https://res.cloudinary.com/dhuado5jg/image/upload/v1760806709/04be8e33-11ba-45c2-a531-2ceaae9a11cc.png)
