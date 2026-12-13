# Gemini Documentation and Data Model

This reference keeps extended technical details from the [skill](../SKILL.md) available at the relevant workflow step.

## Documentation Pages

**You MUST fetch the matching page below before writing code.** These hosted docs are the source of truth for parameters, types, and edge cases — do not rely solely on the examples above.

**Core Documentation:**
- [Interactions API Overview](https://aistudio.google.com/docs/interactions-overview.md)
- [Quickstart](https://aistudio.google.com/docs/get-started.md)
- [Text Generation](https://aistudio.google.com/docs/text-generation.md)
- [Streaming](https://aistudio.google.com/docs/streaming.md)
- [Tokens](https://aistudio.google.com/docs/tokens.md)
- [API Keys](https://aistudio.google.com/docs/api-key.md)
- [API Versions](https://aistudio.google.com/docs/api-versions.md)

**Tools & Function Calling:**
- [Function Calling](https://aistudio.google.com/docs/function-calling.md)
- [Google Search](https://aistudio.google.com/docs/google-search.md)
- [Code Execution](https://aistudio.google.com/docs/code-execution.md)
- [URL Context](https://aistudio.google.com/docs/url-context.md)
- [File Search](https://aistudio.google.com/docs/file-search.md)
- [Tool Combination](https://aistudio.google.com/docs/tool-combination.md)
- [Computer Use](https://aistudio.google.com/docs/computer-use.md)
- [Maps Grounding](https://aistudio.google.com/docs/maps-grounding.md)

**Generation & Output:**
- [Structured Output](https://aistudio.google.com/docs/structured-output.md)
- [Decisions API](https://aistudio.google.com/docs/decisions-api.md)
- [Gemini Decision 1 Model](https://aistudio.google.com/docs/models/gemini-decision-1.md)
- [Thinking](https://aistudio.google.com/docs/thinking.md)
- [Thought Signatures](https://aistudio.google.com/docs/thought-signatures.md)
- [Image Generation](https://aistudio.google.com/docs/image-generation.md)
- [Nano Banana 3 Model](https://aistudio.google.com/docs/models/gemini-nano-banana-3.md)
- [Visual Perception with Nano Banana 3](https://aistudio.google.com/learn/visual-perception-with-nano-banana-3)
- [Image Understanding](https://aistudio.google.com/docs/image-understanding.md)
- [Video Generation & Editing (Omni Flash)](https://aistudio.google.com/docs/omni.md)
- [Interactive Worlds (Genie 4)](https://aistudio.google.com/docs/genie.md)
- [Genie 4 Model Card](https://aistudio.google.com/docs/models/genie-4.md)
- [Genie 4 Prompting & Controls Guide](https://aistudio.google.com/docs/genie-prompting.md)
- [Speech Generation (TTS)](https://aistudio.google.com/docs/speech-generation.md)
- [Voice Design](https://aistudio.google.com/docs/voice-design.md)
- [Voice Remixing](https://aistudio.google.com/docs/voice-remixing.md)
- [Voice Replication](https://aistudio.google.com/docs/voice-replication.md)
- [Music Generation](https://aistudio.google.com/docs/music-generation.md)
- [Embeddings](https://aistudio.google.com/docs/embeddings.md)

**Multimodal Understanding:**
- [Audio](https://aistudio.google.com/docs/audio.md)
- [Audio Transcription](https://aistudio.google.com/docs/transcribe.md)
- [Gemini Transcribe 1 Model](https://aistudio.google.com/docs/models/gemini-transcribe-1.md)
- [Video Understanding](https://aistudio.google.com/docs/video-understanding.md)
- [Document Processing](https://aistudio.google.com/docs/document-processing.md)

**Files & Context:**
- [Files](https://aistudio.google.com/docs/files.md)
- [File Input Methods](https://aistudio.google.com/docs/file-input-methods.md)
- [Long Context](https://aistudio.google.com/docs/long-context.md)
- [Caching](https://aistudio.google.com/docs/caching.md)
- [Media Resolution](https://aistudio.google.com/docs/media-resolution.md)

**Agents:**
- [Agents Overview](https://aistudio.google.com/docs/agents.md)
- [Managed Agents Quickstart](https://aistudio.google.com/docs/managed-agents-quickstart.md)
- [Antigravity Agent](https://aistudio.google.com/docs/antigravity-agent.md)
- [Agent Environments](https://aistudio.google.com/docs/agent-environment.md)
- [Agent Hooks](https://aistudio.google.com/docs/agent-hooks.md)
- [Agent Credentials](https://aistudio.google.com/docs/agent-credentials.md)
- [Building Custom Agents](https://aistudio.google.com/docs/custom-agents.md)
- [Deep Research](https://aistudio.google.com/docs/deep-research.md)

**Advanced Features:**
- [Latest Gemini Models](https://aistudio.google.com/docs/latest-model.md)
- [What's New in Gemini 4 Hydrogen](https://aistudio.google.com/docs/whats-new-gemini-4-hydrogen.md)
- [What's New in Gemini 4 Neon](https://aistudio.google.com/docs/whats-new-gemini-4-neon.md)
- [What's New in Gemini 4 Carbon](https://aistudio.google.com/docs/whats-new-gemini-4-carbon.md)
- [Long Decode](https://aistudio.google.com/docs/long-decode.md)
- [Background Execution](https://aistudio.google.com/docs/background-execution.md)
- [Flex Inference](https://aistudio.google.com/docs/flex-inference.md)
- [Priority Inference](https://aistudio.google.com/docs/priority-inference.md)

**API Reference:**
- [API Reference](https://aistudio.google.com/api-reference/interactions-api.md)
- [OpenAPI Spec](https://aistudio.google.com/api-reference/interactions.openapi.json)
- [May 2026 Breaking Changes Migration Guide](https://aistudio.google.com/docs/interactions-breaking-changes-may-2026.md)

## Data Model

An `Interaction` response contains `steps`, an array of typed step objects representing a structured timeline of the interaction turn.

### Step Types

**User steps:**
- `user_input`: User input (text, audio, multimodal). Contains `content` array.

**Model/server steps:**
- `model_output`: Final model generation. Contains `content` array with `text`, `image`, `audio`, etc.
- `thought`: Model reasoning/Chain of Thought. Has `signature` field (required) and optional `summary`.
- `function_call`: Tool call request (`id`, `name`, `arguments`).
- `function_result`: Tool result you send back (`call_id`, `name`, `result`).
- `google_search_call` / `google_search_result`: Google Search tool steps, can have a `signature` field.
- `code_execution_call` / `code_execution_result`: Code execution tool steps, can have a `signature` field.
- `url_context_call` / `url_context_result`: URL context tool steps, can have a `signature` field.
- `mcp_server_tool_call` / `mcp_server_tool_result`: Remote MCP tool steps.
- `file_search_call` / `file_search_result`: File search tool steps, can have a `signature` field.

### Content types (inside `content` array on `model_output` and `user_input` steps)
- `text`: Text content (`text` field, plus optional `annotations` such as `{"type": "speech_metadata", "speaker": "...", "style": "..."}` for TTS)
- `image`: Image content (`data`, `mime_type`, or `uri`, plus optional `annotations` such as `{"type": "image_metadata", "reference_type": "base_image" | "mask"}` for Nano Banana 3 hard masks on `v1beta`)
- `audio` / `document` / `video`: Media content with `data`, `mime_type`, or `uri`

### Streaming Event Types

| Event | Description |
|---|---|
| `interaction.created` | Interaction created; includes metadata. |
| `interaction.status_update` | Interaction-level status change. |
| `step.start` | A new step begins. Contains step `type` and initial metadata. |
| `step.delta` | Incremental data for the current step. Contains a typed `delta` object. |
| `step.stop` | The step is complete. Contains `index`. |
| `interaction.completed` | Interaction finished. Contains final `usage`. |

### Delta Types

| Delta Type | Parent Step | Description |
|---|---|---|
| `text` | `model_output` | Incremental text token. |
| `audio` | `model_output` | audio chunk (base64). |
| `image` | `model_output` | image chunk (base64). |
| `thought_summary` | `thought` | thinking summary text. |
| `thought_signature` | `thought` | Opaque signature for thought verification. |

**Status values:** `completed`, `in_progress`, `queued`, `requires_action`, `incomplete`, `failed`, `cancelled`
