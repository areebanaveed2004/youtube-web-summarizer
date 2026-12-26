# YouTube & Web Summarizer

Turn YouTube videos and web research into summaries, study notes, quizzes, and flashcards in **English, Urdu, or Roman Urdu**.

[Quick start](#quick-start) | [How it works](#how-it-works) | [Agent and tools](#agent-and-tools) | [Tests](#tests) | [Troubleshooting](#troubleshooting)

## Project overview

When a lecture makes a claim, checking it usually means finding the right moment in the video, searching for other accounts, and keeping track of which source said what. This Python app brings those steps into a single Streamlit workspace called **Source notebook**.

For example, paste a lecture URL on the first line and enter `What limits the efficiency of pumped hydro storage?` on the second. Choose **technical**, then **Summarize**. Once both inputs succeed, select **Compare successful sources** and ask *Which assumptions explain the different efficiency estimates?* Use the timestamps and source links to check the answer.

## Key features

- **Work with up to five inputs** per run, mixing YouTube links and web topics.
- **Choose a format** from short, detailed, technical, study notes, quiz, or flashcards.
- **Explore the evidence** through clickable video timestamps, numbered web sources, and follow-up questions.
- **Compare results** to identify shared findings, disagreements, and missing evidence.
- **Export your work** as Markdown or PDF. Markdown preserves clickable timestamp links.

## Technology stack

| Technology | Role |
| --- | --- |
| Python 3.13 and Streamlit | Run the web interface, manage the current session, and expose command-line entry points |
| LangGraph | Route each input and pass state between extraction, search, and summarization |
| LangChain and Gemini | Select tools in the optional agent, analyze video, and generate summaries and answers |
| Tavily | Return web search snippets and their source URLs |
| youtube-transcript-api | Retrieve available YouTube captions and timing information |
| yt-dlp, FFmpeg, and faster-whisper | Download audio, convert it to WAV, and transcribe speech locally |
| fpdf2 and uharfbuzz | Create PDF downloads with text shaping for scripts such as Urdu |

## System architecture

The diagram follows one input through the default Streamlit workflow. It shows a video cache miss with visual mode off. Each additional line follows its own path.

```mermaid
flowchart TD
    A[One input line] --> B{Input type}
    B -->|YouTube URL| C[Fetch captions]
    B -->|Web topic| D[Search with Tavily]
    C -->|Available| E[Shared summarizer]
    C -->|Unavailable| F[Analyze video with Gemini]
    F -->|Success| E
    F -->|Failure| G[Download audio and run Whisper]
    G -->|Success| E
    G -->|Failure| X[Report source error]
    D -->|Usable snippets| E
    D -->|No usable results| X
    E --> H{Multiple chunks?}
    H -->|Yes| I[Summarize chunks and combine notes]
    H -->|No| J[Generate selected format]
    I --> J
    J --> K[Display result and references]
    K --> L[Ask about source excerpts]
    K -->|Two or more successes| M[Compare summaries]
    K --> N[Export Markdown or PDF]
    M --> N
```

## How it works

### 1. Route each input

`main_graph.py` validates YouTube links and sends each valid input to the video or search graph. The router uses Python rules, so choosing a path costs no model call. The graphs share fields defined in `state.py` for source text, references, results, and errors.

### 2. Gather evidence

**YouTube.** The video graph extracts the video ID and checks for cached text for that ID and visual setting. On a cache miss, it tries captions first, preferring manually created tracks. If captions fail, Gemini attempts to describe the speech and visuals. Selecting visual mode reverses those two steps, which helps when slides or diagrams carry important information.

If both methods fail, yt-dlp and FFmpeg prepare a temporary WAV file. Whisper transcribes it locally and records segment times. The first use may download model weights. If all three methods fail, the graph reports the failure and skips summarization.

**Web.** Tavily returns up to six results for each topic. The search step filters out empty snippets and invalid links, groups results by URL, and labels the remaining snippets with IDs such as `[S1]`. The app keeps the URL list separately so readers can open the original pages.

### 3. Summarize and attach references

Both paths feed the same summarizer. A source of up to 12,000 characters takes one summary call. Longer sources are split into passages, preferably at line breaks. Gemini produces notes for each passage, then the code groups up to four sets of notes at a time and repeats until one input remains for the selected output format.

The app checks generated reference markers against the input text. For example, a matching `[125s]` becomes a link to **2:05** in the video. An unknown marker is labeled as an unverified reference.

### 4. Compare or ask a follow-up

**Compare** sends the successful summaries to Gemini and keeps their original document numbers. **Follow-up questions** use the underlying transcripts or search snippets. The app ranks passages by words shared with the question and sends up to three passages per document plus the last six chat messages. A new submission resets the conversation.

## Agent and tools

The optional command `python agent.py` starts a LangChain agent. Gemini decides which tools to call for a natural-language request. Both tools reuse the same LangGraph pipelines as the app.

| Tool in `tools.py` | When to use it |
| --- | --- |
| `summarize_youtube_video(youtube_url)` | Summarize a specific YouTube link supplied by the user |
| `search_and_summarize(topic)` | Find web evidence for a question or topic |

For example, ask the agent to compare a supplied lecture URL with web research on its main claim. The agent can call both tools and combine their results. Each extra call can consume API quota. For a single URL or topic, use the direct router in `main_graph.py`.

## System prompts

[View prompts.py](prompts.py) to edit the eight instructions. The agent receives its own system prompt. The other tasks send instructions in a system message and keep the source material, media, or question in a separate human message.

| Prompt | Responsibility |
| --- | --- |
| `MAIN_AGENT_PROMPT` | Choose tools, preserve source links, and report missing evidence |
| `VIDEO_EXTRACTION_PROMPT` | Record speech and visible details in chronological order |
| `CHUNK_SUMMARIZER_PROMPT` | Preserve facts, caveats, and references from each passage |
| `FINAL_SUMMARIZER_PROMPT` | Combine notes into short, detailed, technical, or study output |
| `QUIZ_GENERATION_PROMPT` | Produce multiple-choice questions with explanations and an answer key |
| `FLASHCARD_GENERATION_PROMPT` | Create question-and-answer cards covering one concept each |
| `COMPARISON_PROMPT` | Identify agreements, conflicts, and gaps across documents |
| `FOLLOW_UP_PROMPT` | Answer from retrieved excerpts and flag insufficient evidence |

## Project guide

| Files | Responsibility |
| --- | --- |
| `app.py`, `run.bat` | Streamlit interface and Windows launcher |
| `main_graph.py`, `state.py` | Input routing and shared LangGraph state |
| `video_graph.py`, `transcriber.py`, `gemini_video.py` | Video extraction, caching, captions, and audio fallback |
| `search.py`, `summarizer.py` | Tavily search, chunking, summaries, and timestamps |
| `agent.py`, `tools.py` | Optional agent, tools, and follow-up retrieval |
| `prompts.py`, `setting.py` | Eight system prompts, output formats, language options, and provider settings |
| `test_*.py`, `live_check.py`, `check_local_video.py` | Offline tests and opt-in integration checks |
| `requirements.txt`, `.env.example`, `.gitignore` | Dependencies, configuration template, and local file exclusions |

## Quick start

### 1. Download the project

On GitHub, choose **Code → Download ZIP**. Extract the archive and open a terminal in the folder containing `requirements.txt` and `app.py`.

If you use Git, copy the repository's HTTPS URL from **Code** and replace `YOUR-USERNAME` below with the repository owner's username.

```bash
git clone https://github.com/YOUR-USERNAME/youtube-web-summarizer.git
cd youtube-web-summarizer
```

### 2. Check prerequisites

- Use Python 3.13 with pip. The project was tested on Windows with Python 3.13.
- Install FFmpeg and make sure `ffmpeg -version` works in your terminal if you want the local audio transcription fallback.
- Have a Gemini API key ready for summaries, comparisons, and questions. Web searches also require a Tavily API key. Internet access is required for online sources and Gemini.

### 3. Create a virtual environment and install dependencies

Choose the commands for your platform. Each installation creates its own `yt_web` environment. The Windows launcher expects that exact folder name.

**Windows PowerShell**

```powershell
py -3.13 --version
py -3.13 -m venv yt_web
.\yt_web\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
if (!(Test-Path .env)) { Copy-Item .env.example .env }
```

If PowerShell blocks activation, skip that step and replace `python` in the remaining commands with `.\yt_web\Scripts\python.exe`. You can also use Command Prompt and activate with `yt_web\Scripts\activate.bat`.

**macOS or Linux**

```bash
python3.13 --version
python3.13 -m venv yt_web
source yt_web/bin/activate
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python -m pip check
test -f .env || cp .env.example .env
```

### 4. Configure environment variables

Open the new `.env` file in a text editor. Paste your own keys after the equals signs and save the file. Leave the key fields in `.env.example` blank.

```dotenv
GEMINI_API_KEY=
TAVILY_API_KEY=
GEMINI_MODEL=gemini-3.5-flash
WHISPER_MODEL=small
CACHE_HOURS=24
```

| Variable | Purpose |
| --- | --- |
| `GEMINI_API_KEY` | Required for Gemini generation, including summaries and follow-ups |
| `TAVILY_API_KEY` | Required for web search |
| `GEMINI_MODEL` | Gemini model used by the app and agent |
| `WHISPER_MODEL` | Local speech recognition model size |
| `CACHE_HOURS` | Lifetime of cached video text in hours. Set to `0` to disable caching |
| `PDF_FONT` | Optional path to a Unicode TrueType font for PDF export |

Get a Gemini key from Google AI Studio and a Tavily key from your Tavily dashboard. API usage can incur charges. Existing environment variables take precedence over `.env`. Restart the app after changing settings.

**Never commit `.env`, API keys, or downloaded transcripts.** The repository includes `.env.example` as a template.

### 5. Start the app

```bash
python -m streamlit run app.py
```

On Windows you can also double-click `run.bat` after setup. Open the local URL printed in the terminal, usually `http://localhost:8501`. The page title is **Source notebook**.

To stop the server, press Ctrl+C. Run `deactivate` if you activated the environment. Next time, reactivate it and start Streamlit again. You only need to reinstall dependencies when they change.

## Try your first summary

1. Enter a topic such as `How does pumped hydro energy storage work?` or paste a YouTube video URL. Put each additional input on its own line.
2. Choose **short**, **detailed**, **technical**, **study**, **quiz**, or **flashcards** and select a language.
3. Select **Analyze slides and visuals with Gemini first** if diagrams or demonstrations matter. Click **Summarize**.
4. If at least two sources succeed, choose **Compare successful sources**. Ask a question below the results or download the summaries and comparison. Exports exclude chat history.

## Command line

Run these commands in the activated environment. Replace `VIDEO_ID_HERE` with an actual 11-character YouTube video ID.

```bash
python main_graph.py "Solar energy storage" --mode technical
python main_graph.py "https://youtu.be/VIDEO_ID_HERE" --visual --language "Roman Urdu"
python agent.py "Compare rooftop solar and community solar using web sources"
```

The app and `main_graph.py` route each input directly. The optional `agent.py` entry point lets Gemini choose tools and may make additional API calls.

## Privacy and storage

Web queries go to Tavily. Video URLs, extracted text, summaries, and chat context may go to Gemini. Local Whisper transcription still uses Gemini for summarization. Only process material you have permission to use.

Extracted video text is cached in `.cache/` for 24 hours by default. Set `CACHE_HOURS=0` to disable caching. Remove existing cache files separately if needed. Temporary audio is cleaned up after processing.

## Tests

Run the offline suite from the project root. It uses simulated provider responses and does not require working API keys. PDF tests require a suitable font.

```bash
python -m unittest -v
```

Optional live checks use real credentials, network access, and API quota. Run only the checks you need.

```bash
python live_check.py model
python live_check.py web video
```

To check the first 35 seconds of a local video without sending it to an API, use `python check_local_video.py "path/to/video.mp4"`. This requires FFmpeg and previously downloaded Whisper weights.

## Troubleshooting

| Symptom | What to check |
| --- | --- |
| Python cannot find a package | Activate `yt_web` and rerun `python -m pip install -r requirements.txt`. |
| Gemini returns 401, 404, or 429 | Check the key for 401, model availability for 404, and quota for 429. Restart after edits. |
| No web results | Check `TAVILY_API_KEY`, the network connection, and your Tavily quota. |
| Video extraction fails | Try a public video. Check FFmpeg and network access. Some videos restrict automated access. |
| PDF export fails or Urdu characters are missing | Set `PDF_FONT` in `.env` to the full path of a Unicode TrueType font with the required glyphs. The default is Windows Arial. |

## Limitations

- YouTube can restrict captions or downloads. Whisper depends on audio access and cannot recover visual details.
- Web summaries use search snippets. A matching source ID confirms that the marker appeared in the input. Readers should still check whether the linked source supports the claim.
- Gemini-generated timestamps can be approximate. Word matching may miss relevant passages when a question uses different terminology or another language.
- Long videos and multi-source requests can increase latency and API costs.

## Future improvements

Possible next steps include semantic retrieval for multilingual questions, a progress indicator for long videos, and a way to inspect the original excerpt beside each cited claim.
