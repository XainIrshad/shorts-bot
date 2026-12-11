# Shorts Bot: free, automatic CREEPY story Shorts

Every day GitHub runs this bot on its own servers. Each run it:

1. **Writes a new creepy story** (confession, rules-horror, found-message or second-person format) in English with Gemini (free tier), or Pollinations if Gemini fails. It picks a
   random genre, setting, character, twist and tone (millions of combinations) and checks the story against
   every earlier one, so plots, twists and titles are never repeated.
2. **Records the narration** with free Microsoft neural voices (edge-tts). A different voice is picked each time.
3. **Makes one AI picture per scene** with Pollinations (free), using one art style per story and the same
   character in every scene. If that fails it uses Pexels.
4. **Builds the video**: 1080×1920, slow zoom and pan, crossfades, film grain, vignette and flicker, red word-by-word captions, and a self-made horror soundscape (drone, heartbeat, silence, then a boom on the twist line). The soundscape is copyright-free.
5. **Uploads it to YouTube** as a Short with title, description, tags and the AI-content label.

Cost: **$0**.

---

## One-time setup (about 20 minutes)

### 1. Gemini key (writes the stories)
Go to <https://aistudio.google.com/apikey>, click **Create API key** and copy it.

### 2. YouTube upload access
1. Go to <https://console.cloud.google.com/> and create a project (for example "shorts-bot").
2. Under **APIs & Services → Library**, enable **YouTube Data API v3**.
3. Under **APIs & Services → OAuth consent screen**, choose **External**, fill in the app name and your email,
   and add yourself as a test user. Then click **Publish app** to move it to **In production**.
   If you skip this, your login stops working after 7 days.
4. Under **APIs & Services → Credentials → Create credentials → OAuth client ID**, choose **Desktop app** and
   **download the JSON**. Rename it to `client_secret.json`.
5. On your computer, in this folder:
   ```
   pip install google-auth-oauthlib
   python scripts/get_youtube_token.py
   ```
   Log in with the account that owns your channel. Google will show an "unverified app" warning because
   it's your own app: click **Advanced → Go to app**. Copy the 3 values it prints.

### 3. Add secrets to GitHub
In the repo, open **Settings → Secrets and variables → Actions → New repository secret** and add:

| Name | Value |
|---|---|
| `GEMINI_API_KEY` | from step 1 |
| `YT_CLIENT_ID` | from step 2 |
| `YT_CLIENT_SECRET` | from step 2 |
| `YT_REFRESH_TOKEN` | from step 2 |
| `POLLINATIONS_API_KEY` | recommended: free key from enter.pollinations.ai (faster, better pictures) |
| `PEXELS_API_KEY` | optional backup for images (free at pexels.com/api) |

### 4. Test it
Open **Actions → Make and upload Shorts → Run workflow**. Set upload = `no` for the first try, then download
the video from the run's **Artifacts** and watch it. When you're happy, run it with upload = `yes`.

---

## ⚠️ Important: videos start as Private
Google keeps videos uploaded from a **new, unaudited** API project **private**. To make them public:
- **For now:** open YouTube Studio and switch each video to Public (takes 10 seconds).
- **Permanent fix (free):** submit the *YouTube API Services Audit* form
  (<https://support.google.com/youtube/contact/yt_api_form>). Once you're approved, uploads go public automatically.

## Settings (`config.json`)
- `shorts_per_run`: Shorts made per run. There are 2 runs a day, and YouTube's free quota allows about 6 uploads a day.
- `privacy_status`: `public`, `unlisted` or `private`
- `voices`, `voice_rate`: narrator voices and speed
- `target_words`: story length (about 95–125 words, or 35–50 seconds)
- Schedule: edit the `cron` lines in `.github/workflows/shorts.yml` (times are in UTC; Pakistan is UTC+5)

**Music:** put royalty-free `.mp3` files in `assets/music/` (for example from the YouTube Audio Library).
The bot picks one at random and plays it quietly under the voice. Without music files, videos have voice only.

## Staying monetization-safe
YouTube may refuse to monetize mass-produced, repetitive content. To stay safe:
- Keep it to 1–2 Shorts a day, not dozens.
- Now and then, watch the uploads and delete any weak ones.
- `data/history.json` lists every story made, and the bot uses it to avoid repeats. Don't delete it.

## Run on your own PC (optional)
```
pip install -r requirements.txt     # also needs ffmpeg installed
set GEMINI_API_KEY=...              # Windows (use export on Mac/Linux)
python src/main.py --no-upload
python src/main.py --offline        # test the video builder with no internet
```
