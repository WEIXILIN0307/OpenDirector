# OpenDirector PR #259 wheel validation

Tested commit `7c4ab5070a51d5ceff03981a332248311902754c` on base `d083cbc129862d62fc5ddf3d3e265cc6d5db3c2a`. The wheel ran outside the checkout with an existing model environment and cached model snapshots. [proof.json](proof.json) records the wheel digest, model profile revisions, selected CLI output, and artifact hashes.

- **GPU preflight.** An inherited numeric mask with a matching physical `--gpu` still returned `gpu_visibility_unresolved`. With the assigned UUID mask and no selector, planning reported `gpu_selection_required`. With both the mask and matching selector, planning was eligible. These probes did not start a model.
- **Real inference.** [Image PNG](zimage-bf16-output.png), [bilingual TTS MP3](qwen3-tts-06b-output.mp3), and [initial](qwen3-asr-06b-output-transcript.json) and [post-restart](qwen3-asr-06b-restart-output-transcript.json) ASR transcripts.
- **Lifecycle.** The installed CLI blocked replacement and managed verification while the original ASR worker remained. After the session drained, the same port restarted under a new process and transcribed the sample again. All three test services stopped.
- **Application.** The outputs were registered manually through existing project operations. [Screenshot](reopened.png) and [browser recording](application-reopen.mp4) show the project after an application restart and browser reload. The recording uses the generated MP3 as its soundtrack. It is not an application timeline export.
