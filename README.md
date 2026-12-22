# Midnight Scary Stories — montage on GitHub Actions

English mystical TikTok (account isranewsisra, rename to Midnight Scary
Stories when TikTok allows). Scary stories retold in own words, picture +
mystical music + whispered voice. No ads. API assignment: see
`API-ASSIGNMENT.md` (one task, one key, named fallback).

## How an episode is made (GitHub shustrikaion-sys)
1. `input/story.txt` — episode text (English, own words).
2. `tts_4keys.py` — splits story into up to 4 chunks, voiced IN PARALLEL,
   chunk i on `GEMINI_API_KEY_i` secret; Gemini 4 is horror-voice only.
   Uses whichever secrets exist (minimum 1). On 429/5xx rotates key.
   Voice: Puck, hushed horror storyteller, almost a whisper.
3. `input/images.txt` — direct URLs of free stock photos (Wikimedia/Pexels).
   `input/music.txt` — one direct MP3 URL, quiet under voice; empty or
   failed download = render without music, run does not break.
4. `montage.py` — vertical 1080x1920, images whole with blur fill (no
   stretch), slow zoom, voice loud, music ducked.
5. Workflow `.github/workflows/montage.yml` runs on push to `input/**`
   (or montage/tts/workflow files) and manually from the Actions tab.
   Result: `video` artifact (out.mp4, kept 7 days) -> Buffer 3 -> TikTok.

## Secrets (one time, repo owner)
Repo -> Settings -> Secrets and variables -> Actions -> New repository
secret: `GEMINI_API_KEY_1`, `GEMINI_API_KEY_2`, `GEMINI_API_KEY_3`,
`GEMINI_API_KEY_4`. At least one is required for voice; all four give
full parallel speed. Key values never go into files or chat.
