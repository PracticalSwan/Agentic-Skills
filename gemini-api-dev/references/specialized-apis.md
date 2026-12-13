# Gemini Specialized API Guides

This reference keeps extended technical details from the [skill](../SKILL.md) available at the relevant workflow step.

## Decisions API

Evaluates 1 to 1,000 independent questions (`noul` yes/no, `choice` single-select, `score` ordered rubric) over shared input (text, image, audio, video, PDF) in one pass with `gemini-decision-1`, returning calibrated probabilities, `confidence`, and 0 output tokens. Fetch the [Decisions API guide](https://aistudio.google.com/docs/decisions-api.md) and [Gemini Decision 1 model page](https://aistudio.google.com/docs/models/gemini-decision-1.md) before writing code.

### Python
```python
from google import genai

client = genai.Client(http_options={"api_version": "v1beta"})

result = client.decisions.create(
    model="gemini-decision-1",
    input="The blue mug I ordered on Monday arrived cracked on Wednesday.",
    questions={
        "is_damaged": {
            "type": "noul",
            "instructions": "Did the item arrive damaged?",
        },
    },
)

answer = result.answers["is_damaged"]
print(f"P(yes)={answer.noul:.2f} confidence={answer.confidence:.2f}")
```

### JavaScript/TypeScript
```typescript
import { GoogleGenAI } from "@google/genai";

const ai = new GoogleGenAI({ apiVersion: "v1beta" });

const result = await ai.decisions.create({
    model: "gemini-decision-1",
    input: "The blue mug I ordered on Monday arrived cracked on Wednesday.",
    questions: {
        is_damaged: {
            type: "noul",
            instructions: "Did the item arrive damaged?",
        },
    },
});

const answer = result.answers?.is_damaged;
if (answer?.type === "noul") {
    console.log(`P(yes)=${answer.noul} confidence=${answer.confidence}`);
}
```

See the [Decisions API guide](https://aistudio.google.com/docs/decisions-api.md) for `choice` (`criteria` map) and `score` (`criteria` array) schemas, multimodal input blocks, REST (`POST /v1beta/decisions`), and calibration rules.

## Image Generation & Editing (Nano Banana 3)

Use `gemini-nano-banana-3` with `v1beta` (`google-genai` / `@google/genai` >= 3.8.0) when using `background="transparent"`, `mime_type="image/png"`, `"8K"`, `image_config.task` (`"upscale"` / `"svg_layering"`), or hard-mask `annotations`:

### Python
```python
import base64
from google import genai

client = genai.Client(http_options={"api_version": "v1beta"})

interaction = client.interactions.create(
    model="gemini-nano-banana-3",
    input="A brass steampunk compass game icon with crisp edges and no drop shadow.",
    response_format={
        "type": "image",
        "background": "transparent",
        "mime_type": "image/png",
        "image_size": "2K",
    },
)
with open("compass.png", "wb") as f:
    f.write(base64.b64decode(interaction.output_image.data))
```

### JavaScript/TypeScript
```typescript
import { writeFileSync } from "node:fs";
import { GoogleGenAI } from "@google/genai";

const ai = new GoogleGenAI({ httpOptions: { apiVersion: "v1beta" } });

const interaction = await ai.interactions.create({
    model: "gemini-nano-banana-3",
    input: "A brass steampunk compass game icon with crisp edges and no drop shadow.",
    response_format: {
        type: "image",
        background: "transparent",
        mime_type: "image/png",
        image_size: "2K",
    },
});
if (interaction.output_image?.data) {
    writeFileSync("compass.png", Buffer.from(interaction.output_image.data, "base64"));
}
```

See the [Image Generation guide](https://aistudio.google.com/docs/image-generation.md), [Nano Banana 3 model page](https://aistudio.google.com/docs/models/gemini-nano-banana-3.md), and [Visual Perception guide](https://aistudio.google.com/learn/visual-perception-with-nano-banana-3) for hard masks, layer decomposition, layered SVG (`svg_layering`), direct upscaling (`upscale`), `8K`, and dense 3D perception.

## Audio Transcription (Gemini Transcribe 1)

Use `gemini-transcribe-1` with `v1beta` (`1,048,576` input / `65,536` output tokens, up to **8 hours** per single request for transcription and word-level timestamps; drop-in upgrade from `gemini-3.5-transcribe`). For 1–8 hour recordings on the Interactions API, pass `background=True` and poll `client.interactions.get(interaction.id)` until `status == "completed"` to avoid synchronous HTTP timeouts. Only split audio into ≤15-minute segments when speaker diarization is enabled.

### Python
```python
from google import genai

client = genai.Client(http_options={"api_version": "v1beta"})
audio_file = client.files.upload(file="meeting.mp3")

interaction = client.interactions.create(
    model="gemini-transcribe-1",
    input=[{"type": "audio", "uri": audio_file.uri, "mime_type": audio_file.mime_type}],
    generation_config={
        "transcription_config": {
            "mode": {
                "type": "verbatim",
                "timestamp_granularities": ["word"],
                "diarization_mode": "speaker",
            },
            "custom_vocabulary": ["Gemini", "BigQuery"],
            # Optional BCP-47 hints; omit for automatic language detection (93 languages)
            "language_codes": ["en-US"],
        }
    },
)
print(interaction.output_text)
```

### JavaScript/TypeScript
```typescript
import { GoogleGenAI } from "@google/genai";

const ai = new GoogleGenAI({ httpOptions: { apiVersion: "v1beta" } });
const audioFile = await ai.files.upload({ file: "meeting.mp3", config: { mimeType: "audio/mp3" } });

const interaction = await ai.interactions.create({
    model: "gemini-transcribe-1",
    input: [{ type: "audio", uri: audioFile.uri, mime_type: audioFile.mimeType }],
    generation_config: {
        transcription_config: {
            mode: {
                type: "verbatim",
                timestamp_granularities: ["word"],
                diarization_mode: "speaker",
            },
            custom_vocabulary: ["Gemini", "BigQuery"],
        },
    },
});
console.log(interaction.output_text);
```

Key transcription rules and parsing gotchas:
- **Interactions `mode` schema**: Use `"smart"`, `{"type": "smart", "source_text": "..."}` (up to 64 KiB for voice editing; incompatible with word timestamps and diarization), or `{"type": "verbatim", "timestamp_granularities": ["word"], "diarization_mode": "speaker"}`. Avoid deprecated top-level `timestamp_granularities`, `diarization_mode`, and `adaptation_phrases`.
- **Capabilities & limits**: Up to 93 auto-detected / code-switched languages (`word_info.language_code` in verbatim Interactions; `audio_transcription.language_code` in `generateContent`). Up to 1,000 `custom_vocabulary` terms, now compatible with both speaker diarization (up to 8 speakers, ≤15 min, labels `spk:0`, `spk:1`, ...) and word timestamps (up to 8h).
- **Interactions `word_info` offsets**: Returned on all verbatim responses (when `timestamp_granularities` is omitted, each `word_info` spans a full segment with `speaker`/`language_code` and no `start_offset`/`end_offset`). `start_index` and `end_index` are **UTF-8 byte offsets** into `content.text` — encode to UTF-8 bytes before slicing non-ASCII transcripts.
- **`generateContent` (`GenerateContentConfig.audio_transcription_config`)**: Accepts `language_codes`, `custom_vocabulary`, `word_timestamp`, `diarization`, `mode` (`"VERBATIM"` or `"SMART"`), and `source_text`. Every `Part` sets both `part.text` and `part.audio_transcription.text`, and multi-speaker or code-switched responses span multiple parts with **no trailing whitespace** between turns (`response.text` concatenates parts directly). Join parts safely:
  - Python: `" ".join(p.audio_transcription.text for p in response.parts or [] if p.audio_transcription and p.audio_transcription.text)`
  - JS/TS: `(response.candidates?.[0]?.content?.parts ?? []).map((p) => p.audioTranscription?.text).filter(Boolean).join(" ")`
  - In `SMART` voice editing, if a command clears all text (e.g., `"Delete everything"`), `response.text` and `audio_transcription.text` may be `None`/unset — default to `""`.
- **Audio MIME types**: Supports `audio/wav`, `audio/mp3`, `audio/aiff`, `audio/aac`, `audio/ogg`, `audio/flac`, `audio/mpeg`, `audio/m4a`, `audio/opus`, `audio/webm`, and `audio/l16` (little-endian `s16le`; requires `;rate=<Hz>` on Interactions, e.g. `audio/l16;rate=16000`). Wrap G.711 A-law / μ-law in a container (e.g., WAV as `audio/wav`); raw headerless `audio/alaw` and `audio/mulaw` fail with HTTP 400.

See the [Audio Transcription guide](https://aistudio.google.com/docs/transcribe.md) ([`generateContent` guide](https://aistudio.google.com/docs/transcribe?generate-content=true)), [Gemini Transcribe 1 model page](https://aistudio.google.com/docs/models/gemini-transcribe-1.md), [Pricing](https://aistudio.google.com/docs/pricing#gemini-transcribe-1) (Free tier available; Paid tier $1.25 / 1M audio input tokens, $7.50 / 1M text output tokens, ~$0.0032/min; no Batch API, Flex, or Priority inference), and [Rate Limits](https://aistudio.google.com/docs/rate-limits#gemini-transcribe-1).
