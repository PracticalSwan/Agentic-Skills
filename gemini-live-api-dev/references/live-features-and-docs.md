# Gemini Live Features and Documentation

This reference keeps extended technical details from the [skill](../SKILL.md) available at the relevant workflow step.

## Gemini 4 Live Capabilities

### Voices (`gemini-4-live`)

- **Extended voice library (2,000+ preset voices)**: Pass a prebuilt voice name in `speech_config.voice_config.prebuilt_voice_config.voice_name` (or `speech_config.voice_config.voice`). Always filter when listing preset voices (`v1beta` client required):
  - Python: `client.voices.list(type_=["prebuilt"])`
  - JS/TS: `ai.voices.list({ type: ["prebuilt"] })`
  - REST: `GET /v1beta/voices?type=prebuilt`
- **Custom Voice replication (Paid Tier 3 only)**: Supports replicated voices (`voice_...` IDs or stateless `voicekey_...` keys created via `POST /v1beta/voices`) passed in `speech_config.voice_config.voice`.
- **Designed voices are NOT supported**: Voice Design and Voice Remixing are TTS-only; passing a prompted/designed voice to `gemini-4-live` fails.
- **Language / accent**: Optionally set `speech_config.language_code` alongside a voice to choose a language or regional accent.

### Proactive Video

Enable proactive visual responses so the model can speak when relevant visual changes occur:
- Python: `proactivity=types.ProactivityConfig(proactive_video=True)`
- JS/TS: `proactivity: { proactiveVideo: true }`
- **Turn coverage requirement**: Requires `realtime_input_config.turn_coverage` to be `TURN_INCLUDES_AUDIO_ACTIVITY_AND_ALL_VIDEO` (default) or `TURN_INCLUDES_ALL_INPUT` (incompatible with `TURN_INCLUDES_ONLY_ACTIVITY`).
- Proactive audio remains permanently enabled (`proactive_audio: false` returns an error).

### Mid-Session Instruction & Tool Updates

Update `system_instruction` and/or `tools` dynamically without reconnecting (wire message: `BidiGenerateContentContextUpdate`):
- Python: `await session.send_context_update(system_instruction=..., tools=...)` (pass `tools=[]` to clear tools)
- JS/TS: `session.sendContextUpdate({ systemInstruction: ..., tools: ... })`
- **Prefix cache caveat**: Updating `system_instruction` or `tools` invalidates the session prefix cache.

### Implicit Session Prefix Caching

Responses report implicit session prefix cache hits via `usage_metadata.cached_content_token_count` and `cache_tokens_details` (explicit context caching is not supported).

---

## Live Translation (Gemini 4 Live Translate)

The Live API supports real-time, low-latency speech-to-speech translation across 70+ languages (4,900+ language pairs), starting in under 2 seconds (~2x faster than `gemini-3.5-live-translate-preview`), with improved speaker echo handling. Context window: 16K input (`16,384`) / 32K output (`32,768`). Does **not** support tools, thinking, or text input. For full details, see the [Live Translate Guide](https://aistudio.google.com/docs/live-api/live-translate.md).

### Model
- `gemini-4-live-translate` — The recommended translation model for all Live Translate use cases.

### Voices & Instructions
- **Default voice (instant voice replication)**: Omit `speech_config` to automatically mirror each speaker's tone, pacing, and pitch.
- **Optional extended voice library (2,000+ preset voices)**: Set `speech_config.voice_config.prebuilt_voice_config.voice_name` (as a sibling of `translation_config` inside `generationConfig` in raw WebSockets—**not** nested inside `translationConfig`) for a fixed voice across the session. Always filter preset voices via `client.voices.list(type_=["prebuilt"])` / `ai.voices.list({ type: ["prebuilt"] })` / `GET /v1beta/voices?type=prebuilt`.
- **Voices created via the Voices API (`POST /v1beta/voices`, `voice_...` / `voicekey_...`) are NOT supported** and fail at setup with `400 INVALID_ARGUMENT`.
- **Setup-time `system_instruction` (optional)**: Provide custom glossaries, domain terminology, and formality/register guidance at setup time (setup-only; no mid-session updates).

### Configuration (`TranslationConfig`)

To enable translation, specify a `TranslationConfig` (`target_language_code`, optional `echo_target_language` defaulting to `false`) inside your live session setup (requires a `v1beta` client):

- **Python SDK**: Configure the connection using `translation_config` (and optional `system_instruction` / `speech_config`) on `LiveConnectConfig`:
  ```python
  config = types.LiveConnectConfig(
      response_modalities=[types.Modality.AUDIO],
      translation_config=types.TranslationConfig(
          target_language_code="es",  # Target language code (e.g. es, fr, pl)
          echo_target_language=False,
      ),
      # Optional setup-time glossary / register guidance (setup-only)
      system_instruction="Use formal Spanish (usted) and keep product names in English.",
      # Optional fixed preset voice; omit speech_config for default instant voice replication
      # speech_config=types.SpeechConfig(
      #     voice_config=types.VoiceConfig(
      #         prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Kore")
      #     )
      # ),
      input_audio_transcription=types.AudioTranscriptionConfig(),
      output_audio_transcription=types.AudioTranscriptionConfig(),
  )

  async with client.aio.live.connect(model="gemini-4-live-translate", config=config) as session:
      pass
  ```
- **Raw WebSockets**: Place `translationConfig` (and optional `speechConfig` as a sibling—not nested inside `translationConfig`) inside `generationConfig`:
  ```json
  {
    "setup": {
      "model": "models/gemini-4-live-translate",
      "generationConfig": {
        "responseModalities": ["AUDIO"],
        "translationConfig": {
          "targetLanguageCode": "es",
          "echoTargetLanguage": false
        },
        "speechConfig": {
          "voiceConfig": {
            "prebuiltVoiceConfig": {
              "voiceName": "Kore"
            }
          }
        }
      }
    }
  }
  ```

---

## Live Streaming Transcription (Gemini Transcribe Live 1)

The Live API supports real-time streaming speech-to-text over WebSockets (`v1beta`) with low-latency interim hypotheses, finalized transcripts, multi-turn voice editing, and Hybrid VAD. For full details, see the [Live Transcription Guide](https://aistudio.google.com/docs/live-api/live-transcribe.md), [Gemini Transcribe Live 1 Model Card](https://aistudio.google.com/docs/models/gemini-transcribe-live-1.md), and [Colab Cookbook](https://colab.research.google.com/github/google-gemini/cookbook/blob/main/quickstarts/Get_started_transcribe.ipynb).

### Model & Limits
- **Model**: `gemini-transcribe-live-1` (drop-in upgrade from `gemini-3.5-transcribe-live`, which remains available as previous generation).
- **Audio input**: Native 8 kHz (`audio/pcm;rate=8000`) and 16 kHz (`audio/pcm;rate=16000`) 16-bit little-endian PCM, with lower turn-taking latency and improved telephony, noisy-environment, short-reply, and alphanumeric-code accuracy.
- **Session limits**: Up to **10 minutes** continuous streaming (reconnect to continue); `131,072` input / `65,536` output tokens.
- **Languages & vocabulary**: 88 languages with automatic language detection (`server_content.input_transcription.language_code` populated when available) and up to 1,000 terms in `custom_vocabulary`.

### Modes & SMART Voice Editing
- `VERBATIM` (default): exact word-for-word transcript.
- `SMART` (`mode: "SMART"`): removes filler words, applies formatting, and enables multi-turn voice editing by default. Optional initial `source_text` (up to 64 KiB) in setup is automatically updated after each turn.

> [!IMPORTANT]
> **SMART client buffer semantics & caveats:**
> - `server_content.input_transcription.text` (`serverContent.inputTranscription.text`) returns the **entire cumulative/updated transcript so far** on each finalized turn — **replace** your active document buffer instead of appending.
> - `server_content.interim_input_transcription` (`serverContent.interimInputTranscription`) streams the literal spoken instruction — **do not overwrite** the document buffer with interim text.
> - If a voice edit clears all text (e.g., *"Delete everything"*), `text` is unset (`None`/`undefined`) — treat it as `""`.
> - **Output cap**: Effective `8,192`-token per-turn output cap for Live SMART voice editing (long documents ~30+ KiB may truncate).

> [!WARNING]
> **Unsupported on Live API (`400 INVALID_ARGUMENT`)**: Speaker diarization and word/utterance timestamp offsets are **not** supported (`startOffset`/`endOffset` are not populated). Passing `word_timestamp=true` or `diarization=true` in `input_audio_transcription` returns **`400 INVALID_ARGUMENT`** in all modes.

### Ephemeral Tokens (Raw WebSockets)
When authenticating raw WebSocket clients with an ephemeral token (`POST /v1beta/auth_tokens` with `bidiGenerateContentSetup`), connect to **`BidiGenerateContentConstrained`** (connecting to `BidiGenerateContent` fails with WS `1008`):
```text
wss://generativelanguage.googleapis.com/ws/google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContentConstrained?access_token=${EPHEMERAL_TOKEN}
```

### Python
```python
config = types.LiveConnectConfig(
    response_modalities=["TEXT"],
    input_audio_transcription=types.AudioTranscriptionConfig(
        mode="SMART",
        custom_vocabulary=["Gemini", "BigQuery"],
        # Optional initial text (up to 64 KiB) for multi-turn voice editing:
        # source_text="The meeting is at 2:00 PM tomorrow.",
    ),
)

document_buffer = ""
async with client.aio.live.connect(model="gemini-transcribe-live-1", config=config) as session:
    # Stream native 8 kHz (telephony) or 16 kHz 16-bit LE PCM audio
    await session.send_realtime_input(
        audio=types.Blob(data=chunk, mime_type="audio/pcm;rate=16000")
    )
    # Hybrid VAD: notify turn end on client-detected silence for zero latency
    await session.send_realtime_input(audio_stream_end=True)

    async for msg in session.receive():
        sc = msg.server_content
        if sc and sc.interim_input_transcription:
            # Show interim spoken instruction separately; do not overwrite document_buffer
            print("Interim:", sc.interim_input_transcription.text)
        if sc and sc.input_transcription:
            # SMART mode returns the full cumulative/updated transcript — replace, don't append
            document_buffer = sc.input_transcription.text or ""
            print("Final:", document_buffer)
```

### JavaScript
```javascript
let documentBuffer = '';

const session = await ai.live.connect({
  model: 'gemini-transcribe-live-1',
  config: {
    responseModalities: ['text'],
    inputAudioTranscription: {
      mode: 'SMART',
      customVocabulary: ['Gemini', 'BigQuery'],
      // Optional initial text (up to 64 KiB) for multi-turn voice editing:
      // sourceText: 'The meeting is at 2:00 PM tomorrow.',
    },
  },
  callbacks: {
    onmessage: (msg) => {
      if (msg.serverContent?.interimInputTranscription) {
        // Show interim spoken instruction separately; do not overwrite documentBuffer
        console.log('Interim:', msg.serverContent.interimInputTranscription.text);
      }
      if (msg.serverContent?.inputTranscription) {
        // SMART mode returns the full cumulative/updated transcript — replace, don't append
        documentBuffer = msg.serverContent.inputTranscription.text ?? '';
        console.log('Final:', documentBuffer);
      }
    },
  },
});

// Stream native 8 kHz (audio/pcm;rate=8000) or 16 kHz (audio/pcm;rate=16000) 16-bit LE PCM
session.sendRealtimeInput({ audio: { data: chunkBase64, mimeType: 'audio/pcm;rate=16000' } });
session.sendRealtimeInput({ audioStreamEnd: true }); // Hybrid VAD
```

### Raw WebSockets
```json
{
  "setup": {
    "model": "models/gemini-transcribe-live-1",
    "generationConfig": {
      "responseModalities": ["TEXT"],
      "speechConfig": {
        "voiceConfig": {}
      }
    },
    "inputAudioTranscription": {
      "mode": "SMART",
      "customVocabulary": ["Gemini", "BigQuery"]
    }
  }
}
```

---

## Documentation Lookup

### When MCP is Installed (Preferred)

If the **`search_docs`** tool (from the Google MCP server) is available, use it as your **only** documentation source:

1. Call `search_docs` with your query
2. Read the returned documentation
3. **Trust MCP results** as source of truth for API details — they are always up-to-date.

> [!IMPORTANT]
> When MCP tools are present, **never** fetch URLs manually. MCP provides up-to-date, indexed documentation that is more accurate and token-efficient than URL fetching.

### When MCP is NOT Installed (Fallback Only)

If no MCP documentation tools are available, fetch from the official docs index:

**llms.txt URL**: `https://aistudio.google.com/llms.txt`

This index contains links to all documentation pages in `.md` format. Use web fetch tools to:

1. Fetch `llms.txt` to discover available documentation pages
2. Fetch specific pages (e.g., `https://aistudio.google.com/docs/live-api/session-management.md`)

### Key Documentation Pages

> [!IMPORTANT]
> Those are not all the documentation pages. Use the `llms.txt` index to discover available documentation pages

- [Live API Overview](https://aistudio.google.com/docs/live-api.md) — getting started, raw WebSocket usage
- [Thinking in Live API](https://aistudio.google.com/docs/live-api/thinking.md) — background reasoning, conversational updates, `server_content.interaction_status`, non-blocking tools
- [Model Card: Gemini 4 Live](https://aistudio.google.com/docs/models/gemini-4-live.md) — unified low-latency and background-reasoning voice agent model & migration guide
- [Model Card: Gemini 4 Live Translate](https://aistudio.google.com/docs/models/gemini-4-live-translate.md) — real-time speech-to-speech translation model & migration guide
- [Model Card: Gemini Transcribe Live 1](https://aistudio.google.com/docs/models/gemini-transcribe-live-1.md) — real-time streaming speech-to-text, 8 kHz/16 kHz PCM, SMART voice editing, and limits
- [Live Transcription](https://aistudio.google.com/docs/live-api/live-transcribe.md) — real-time speech-to-text, interim hypotheses, SMART formatting & voice editing, and Hybrid VAD
- [Live Translate](https://aistudio.google.com/docs/live-api/live-translate.md) — configuration options and capabilities for translation
- [Live API Capabilities Guide](https://aistudio.google.com/docs/live-api/capabilities.md) — voice config, transcription config, VAD configuration, media resolution
- [Live API Tool Use](https://aistudio.google.com/docs/live-api/tools.md) — function calling (sync and async), Google Search grounding
- [Session Management](https://aistudio.google.com/docs/live-api/session-management.md) — context window compression, session resumption, GoAway signals
- [Ephemeral Tokens](https://aistudio.google.com/docs/live-api/ephemeral-tokens.md) — secure client-side authentication for browser/mobile
- [WebSockets API Reference](https://aistudio.google.com/api-reference/live.md) — raw WebSocket protocol details
- [Migration & Upgrading Guide](migration.md) — step-by-step checklists and code examples for Gemini 4 Live and Gemini 4 Live Translate
