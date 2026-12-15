# Puerto Rico Informa - daily news video pipeline

Puerto Rico crime/news videos in the style of @puertoricoinforma: source clips, Spanish script, ElevenLabsOfficial voiceover, Remotion edit.

| Folder | What it has |
|---|---|
| `demo/script.md` | Script of the 16 Dec 3-story demo |
| `demo/template/` | Remotion template and video (intro, lower third, values card, outro). Branding lives in `src/brand.json` |
| `scripts/dl.py` | Source video + photo downloader for a list of news URLs |
| `scripts/build.py` | Cuts clips, crops out channel branding, builds `timeline.json`. Shot times are specific to the 16 Dec demo |
| `voice/` | ElevenLabsOfficial API client and tests. See `voice/README.md` |
| `research/` | Competitor and similar channel links |

## Not in this repo

Source footage, extracted frames, music, voiceover MP3s, rendered videos and API keys. To render, put the media in `demo/template/public/`.

## Run

```
cd demo/template
npm install
npx remotion render src/video.tsx Demo ../out/demo-video.mp4
```

Needs Node, ffmpeg, Python 3.11 and yt-dlp. The API key is read from the `ELEVENLABSOFFICIAL_API_KEY` environment variable.
