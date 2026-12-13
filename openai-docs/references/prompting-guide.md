# Prompting fallback

Use only when the current model's official prompting guide cannot be fetched. This summary reflects the [GPT-6.3 prompting guide](https://developers.openai.com/api/docs/guides/latest-model/gpt-6.3-astra.md#prompting-best-practices) reviewed 2026-12-13; model behavior and guidance may change.

- Start with the existing prompt. Remove broad formatting, coding-style, or design instructions one at a time; preserve requirements the application relies on.
- Compare prompt variants on the same representative tasks and production reasoning settings.
- Add focused guidance only for a demonstrated need: evaluate user feedback on its merits, define completion and verification, set progress expectations when a UI displays progress, and separate writing context from information intended for the audience.
- Treat prompt examples as starting points. Verify the result with the chosen model and workload.

Fetch the live page first when possible and use only its relevant prompting section. Disclose when this bundled snapshot was used.
