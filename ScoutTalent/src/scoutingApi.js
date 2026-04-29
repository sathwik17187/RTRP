const DEFAULT_SCOUTING_API_BASE_URL =
  import.meta.env.VITE_SCOUTING_API_URL || 'http://localhost:8000';

const PLAYER_ANALYSIS_STORAGE_KEY = 'playerAnalysisByKey';

const normaliseBaseUrl = (url) => (url || '').trim().replace(/\/+$/, '');

export const getScoutingApiBaseUrl = () => {
  const storedUrl =
    typeof window !== 'undefined'
      ? window.localStorage.getItem('scoutTalentScoutingApiUrl')
      : '';

  return normaliseBaseUrl(storedUrl) || normaliseBaseUrl(DEFAULT_SCOUTING_API_BASE_URL);
};

const createFallbackGeneratedStats = (reportText) => ({
  goals: 0,
  assists: 0,
  touches: 0,
  tackles: 0,
  totalPoints: 0,
  sprintSpeed: 0,
  passAccuracy: 0,
  stamina: 0,
  summary: reportText || 'Video analysis completed.',
  strengths: [],
  weaknesses: [],
});

export const getPlayerStorageKey = (player) => player?._id || player?.username || player?.name || '';

export const loadStoredPlayerAnalysis = () => {
  if (typeof window === 'undefined') return {};

  try {
    return JSON.parse(window.localStorage.getItem(PLAYER_ANALYSIS_STORAGE_KEY) || '{}');
  } catch (error) {
    console.error('Failed to read saved player analysis', error);
    return {};
  }
};

export const savePlayerAnalysis = (playerKey, analysis) => {
  if (!playerKey || typeof window === 'undefined') return;

  const current = loadStoredPlayerAnalysis();
  current[playerKey] = analysis;
  window.localStorage.setItem(PLAYER_ANALYSIS_STORAGE_KEY, JSON.stringify(current));
};

export const getSavedPlayerAnalysis = (player) => {
  const playerKey = getPlayerStorageKey(player);
  if (!playerKey) return null;

  const stored = loadStoredPlayerAnalysis();
  return stored[playerKey] || null;
};

export const mergePlayerAnalysis = (player, analysis) => {
  if (!analysis || !player) return player;

  return {
    ...player,
    generatedStats: analysis.generatedStats,
    scoutingReport: analysis.reportText,
    processedVideoUrl: analysis.processedVideoUrl || player?.processedVideoUrl,
    videoAnalysis: {
      ...(player?.videoAnalysis || {}),
      analytics: analysis.analytics,
    },
    injuryPrediction: analysis.injuryPrediction || player?.injuryPrediction,
  };
};

export const uploadPlayerVideoForAnalysis = async (player, file) => {
  // Convert file to base64 for the Node backend (which proxies to Colab — avoids CORS)
  const base64 = await new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => resolve(reader.result.split(',')[1]);
    reader.onerror = reject;
    reader.readAsDataURL(file);
  });

  const response = await fetch('http://localhost:5501/market/players/analyze-video', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      player,
      video: {
        base64,
        name: file.name,
        type: file.type,
        size: file.size,
      },
    }),
  });

  if (!response.ok) {
    const errorData = await response.json().catch(() => ({ error: 'Unknown error' }));
    throw new Error(errorData.details || errorData.error || `Upload failed with status ${response.status}`);
  }

  const data = await response.json();

  return {
    analytics: data.analytics,
    reportText: data.reportText || '',
    generatedStats: data.generatedStats || createFallbackGeneratedStats(data.reportText),
    processedVideoUrl: data.processedVideoUrl || '',
    raw: data,
  };
};
