import React, { useState } from 'react';
import { useLocation } from 'react-router-dom';
import { getPlayerStorageKey, savePlayerAnalysis, getSavedPlayerAnalysis } from './scoutingApi';

const InjuryPredictor = () => {
  const location = useLocation();
  const playerContext = location.state?.player;

  const [mode, setMode] = useState('pdf'); // 'pdf' or 'manual'
  const [file, setFile] = useState(null);
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);

  // Default features for manual mode
  const [formData, setFormData] = useState({
    Age: 25, Height_cm: 180, Weight_kg: 75, Position: 'Midfielder',
    Training_Hours_Per_Week: 15, Matches_Played_Past_Season: 30,
    Previous_Injury_Count: 1, Knee_Strength_Score: 80, Hamstring_Flexibility: 7,
    Reaction_Time_ms: 250, Balance_Test_Score: 8, Sprint_Speed_10m_s: 1.5,
    Agility_Score: 8, Sleep_Hours_Per_Night: 8, Stress_Level_Score: 5,
    Nutrition_Quality_Score: 8, Warmup_Routine_Adherence: 9
  });

  const handleInputChange = (e) => {
    const { name, value } = e.target;
    setFormData(prev => ({
      ...prev,
      [name]: name === 'Position' ? value : Number(value)
    }));
  };

  const handleFileChange = (e) => {
    if (e.target.files && e.target.files[0]) {
      setFile(e.target.files[0]);
    }
  };

  const handleSubmit = async (e) => {
    e.preventDefault();
    setLoading(true);
    setError(null);
    setResult(null);

    try {
      const data = new FormData();
      if (mode === 'pdf') {
        if (!file) throw new Error("Please select a PDF file.");
        data.append('file', file);
      } else {
        data.append('data', JSON.stringify(formData));
      }

      const res = await fetch('http://localhost:5501/market/players/predict-injury', {
        method: 'POST',
        body: data
      });

      if (!res.ok) {
        const errData = await res.json();
        throw new Error(errData.error || errData.details || "Failed to predict injury.");
      }

      const json = await res.json();
      setResult(json);

      // Save to local storage for the specific player context
      if (playerContext) {
        const playerKey = getPlayerStorageKey(playerContext);
        const existingAnalysis = getSavedPlayerAnalysis(playerContext) || {};
        existingAnalysis.injuryPrediction = {
           riskLevel: json.riskLevel,
           llmSummary: json.llmSummary,
           extractedStats: json.extractedStats
        };
        savePlayerAnalysis(playerKey, existingAnalysis);
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  const getRiskBadge = (level) => {
    switch (level) {
      case 0:
        return <div className="bg-green-100 text-green-800 border border-green-300 px-4 py-2 rounded-full font-bold text-lg inline-flex items-center gap-2">🟢 Low Risk</div>;
      case 1:
        return <div className="bg-yellow-100 text-yellow-800 border border-yellow-300 px-4 py-2 rounded-full font-bold text-lg inline-flex items-center gap-2">🟡 Medium Risk</div>;
      case 2:
        return <div className="bg-red-100 text-red-800 border border-red-300 px-4 py-2 rounded-full font-bold text-lg inline-flex items-center gap-2">🔴 High Risk</div>;
      default:
        return <div className="bg-gray-100 text-gray-800 px-4 py-2 rounded-full font-bold text-lg inline-flex items-center">⚪ Unknown</div>;
    }
  };

  return (
    <div className="max-w-4xl mx-auto p-6 bg-white rounded-xl shadow-lg border border-slate-100 mt-10">
      <h2 className="text-2xl font-extrabold text-slate-800 mb-6 flex items-center gap-2">
        🩺 ML Injury Predictor
      </h2>

      {/* Tabs */}
      <div className="flex bg-slate-100 p-1 rounded-lg mb-6 max-w-sm">
        <button
          type="button"
          className={`flex-1 py-2 text-sm font-semibold rounded-md transition-all ${mode === 'pdf' ? 'bg-white shadow text-blue-600' : 'text-slate-500 hover:text-slate-700'}`}
          onClick={() => setMode('pdf')}
        >
          📄 Upload PDF
        </button>
        <button
          type="button"
          className={`flex-1 py-2 text-sm font-semibold rounded-md transition-all ${mode === 'manual' ? 'bg-white shadow text-blue-600' : 'text-slate-500 hover:text-slate-700'}`}
          onClick={() => setMode('manual')}
        >
          ✍️ Manual Input
        </button>
      </div>

      <form onSubmit={handleSubmit} className="space-y-6">
        {mode === 'pdf' ? (
          <div className="border-2 border-dashed border-slate-300 rounded-xl p-8 text-center bg-slate-50">
            <input 
              type="file" 
              accept=".pdf" 
              onChange={handleFileChange}
              className="block w-full text-sm text-slate-500 file:mr-4 file:py-2 file:px-4 file:rounded-full file:border-0 file:text-sm file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100 cursor-pointer"
            />
            <p className="mt-2 text-xs text-slate-400">Upload a player health report PDF to automatically extract stats.</p>
          </div>
        ) : (
          <div className="grid grid-cols-2 md:grid-cols-3 gap-4 bg-slate-50 p-4 rounded-xl border border-slate-100 max-h-96 overflow-y-auto">
            {Object.keys(formData).map(key => (
              <div key={key} className="flex flex-col">
                <label className="text-xs font-semibold text-slate-600 mb-1 truncate" title={key.replace(/_/g, ' ')}>
                  {key.replace(/_/g, ' ')}
                </label>
                {key === 'Position' ? (
                  <select name={key} value={formData[key]} onChange={handleInputChange} className="p-2 text-sm border rounded bg-white">
                    <option>Forward</option><option>Midfielder</option><option>Defender</option><option>Goalkeeper</option>
                  </select>
                ) : (
                  <input
                    type="number" step="any" name={key}
                    value={formData[key]} onChange={handleInputChange}
                    className="p-2 text-sm border rounded bg-white" required
                  />
                )}
              </div>
            ))}
          </div>
        )}

        <button 
          type="submit" 
          disabled={loading}
          className="w-full bg-[#122447] text-white font-bold py-3 px-4 rounded-lg hover:bg-blue-900 transition-colors disabled:opacity-50 flex items-center justify-center gap-2"
        >
          {loading ? (
            <span className="animate-pulse">🔄 Analyzing with ML...</span>
          ) : (
            "✨ Generate Prediction"
          )}
        </button>
      </form>

      {error && (
        <div className="mt-6 p-4 bg-red-50 border border-red-200 text-red-700 rounded-lg text-sm">
          <strong>Error:</strong> {error}
        </div>
      )}

      {result && (
        <div className="mt-8 border-t pt-8 animate-in fade-in slide-in-from-bottom-4">
          <div className="flex items-center justify-between mb-6">
            <h3 className="text-xl font-bold text-slate-800">Results</h3>
            {getRiskBadge(result.riskLevel)}
          </div>

          <div className="bg-gradient-to-br from-indigo-50 to-blue-50 border border-indigo-100 rounded-xl p-6 relative overflow-hidden shadow-inner">
            <div className="absolute top-0 right-0 p-4 opacity-10 text-6xl">🤖</div>
            <h4 className="text-sm font-bold text-indigo-800 uppercase tracking-wider mb-2 flex items-center gap-2">
              <span className="w-2 h-2 rounded-full bg-indigo-500"></span> 
              Scout's Analysis (Physiotherapist)
            </h4>
            <p className="text-slate-700 text-base leading-relaxed italic border-l-4 border-indigo-300 pl-4 py-1">
              "{result.llmSummary}"
            </p>
          </div>

          {mode === 'pdf' && result.extractedStats && Object.keys(result.extractedStats).length > 0 && (
            <div className="mt-6">
              <h4 className="text-xs font-bold text-slate-500 uppercase mb-2">Extracted Stats from PDF:</h4>
              <div className="bg-slate-50 p-3 rounded-lg border border-slate-200 text-xs text-slate-600 font-mono overflow-x-auto">
                {JSON.stringify(result.extractedStats, null, 2)}
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};

export default InjuryPredictor;
