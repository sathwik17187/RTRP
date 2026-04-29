const fs = require('fs');
const http = require('http');

const videoData = fs.readFileSync('test_video.mp4');
const base64Video = videoData.toString('base64');

const payload = JSON.stringify({
  player: { username: "Test Player", teamname: "Test Team", position: "Forward", jersey: "10" },
  video: {
    base64: base64Video,
    name: 'test_video.mp4',
    type: 'video/mp4',
    size: videoData.length
  }
});

const req = http.request({
  hostname: 'localhost',
  port: 5501,
  path: '/market/players/analyze-video',
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Content-Length': Buffer.byteLength(payload)
  }
}, res => {
  let data = '';
  res.on('data', chunk => data += chunk);
  res.on('end', () => console.log('Response:', res.statusCode, data));
});

req.on('error', e => console.error('Error:', e));
req.write(payload);
req.end();
