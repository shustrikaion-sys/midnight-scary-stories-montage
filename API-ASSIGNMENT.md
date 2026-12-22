# API assignment — one API, one task, all parallel (revision 22.12.2026)

IGAS rule:
1. Each API/account has exactly ONE task. No API does two jobs.
2. All lanes run in parallel — different keys, no queue between tasks.
3. An API with no task is RESERVE. A new task takes a reserve API first.
4. Old tasks keep their old APIs. Nothing already working gets reshuffled.
5. 429 on a key = stop that key for that task, take a reserve, never hammer.
Keys live only in Muse Secure Vault / GitHub Actions secrets. No values here.

## Active lanes (old tasks keep old APIs)
| API | Its one task |
|---|---|
| Gemini 1 `custom.google-gemini` | News TikTok voiceover (Puck) |
| Gemini 2 `custom.google-gemini-2` | Heavy text / analysis |
| Gemini 3 `custom.google-gemini-3` | Sites text (agent-office sites) |
| Gemini 4 `custom.google-gemini-4` | Midnight Scary Stories voiceover ONLY |
| Groq 1 `custom.groq` | News rewrite for Telegram (fast) |
| Groq 2 `custom.groq-2` | Horror story rewrite, Reddit -> own words EN |
| Z.AI `custom.zai` | Critic / verifier |
| Agnes `custom.agnes-ai` | Video generation |
| Cloudflare Workers AI | Image generation (FLUX) |
| Cohere `custom.cohere` | Embeddings / RAG (cache vectors) |
| Tavily `custom.tavily` | News/trend search (spend sparingly) |
| Serper `custom.serper` | SEO position checks |
| Firecrawl `custom.firecrawl` | Page scrape to markdown |
| YouTube Data | YouTube trend/statistics reads |
| Kaggle `custom.kaggle` | GPU heavy jobs |
| Buffer 1 `custom.buffer` | News TikTok @isranews247 publishing |
| Buffer 3 `custom.buffer-3` | Midnight Scary Stories TikTok publishing |
| Telegram bot | News channel publishing |
| GitHub `myfirstsity` | Main repos |
| GitHub `storagesasha-dot` | Storage/second repos |
| GitHub `shustrikaion-sys` | Horror montage repo + Actions render |

## Reserve pool (no task — new tasks take from here first)
- OpenRouter `custom.openrouter` (free models only)
- Requesty `custom.requesty`
- Inferbase `custom.inferbase`
- Vaaya `custom.vaaya` (text/speech/transcription — first pick for
  transcription, since Groq 2 now owns horror text only)
- Pollinations `custom.pollinations-ai` (image/TTS)
- Buffer 2 `custom.buffer-2` (publishing reserve; YouTube cancelled
  22.12.2026, so it waits for a new channel task)

## Horror voice parallelism
Story splits into up to 4 chunks voiced in parallel. Gemini 4 is the
horror lane; chunks beyond the first borrow Gemini 1-3 ONLY when their
own lanes are idle, otherwise the story voices in fewer, longer chunks
on Gemini 4 alone. In GitHub Actions the keys are secrets
`GEMINI_API_KEY_1..4`; the workflow uses whichever secrets exist
(minimum 1), so a missing secret reduces parallelism, never breaks.

## Failure discipline
Primary 429/5xx -> take a reserve API for that task, log one line,
old lanes keep running in parallel untouched. Paid models refused.
