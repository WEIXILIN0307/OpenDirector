# OpenDirector PR #259 evidence

Tested commit `df426664f1d6ec38811cd78d38d711b02158dfe9` and base `319d7cfcccfd32f9d762b4a0a74de7be4e93c656`. The `0.1.6` wheel was installed away from the source checkout. The GPU host reused a model environment and cached snapshots. The wheel SHA-256 was `9ed254a72ea02774d29ec05e0e4eafd92c7828a796706a8ba77aa9222cf6e88c`.

[proof.json](proof.json) includes the selected CLI receipts, artifact hashes, and service/GPU process observations. Private host paths and unrelated device details are omitted.

| File | Evidence |
| --- | --- |
| [Z-Image PNG](zimage-bf16-output.png) | Raw output from the installed verifier. |
| [Qwen3-TTS MP3](qwen3-tts-06b-output.mp3) | Raw output from the installed verifier. FFmpeg decoded the full file. The exact bilingual input and voice are in the receipt. |
| [Initial ASR transcript](qwen3-asr-06b-output-transcript.json) and [post-restart transcript](qwen3-asr-06b-restart-output-transcript.json) | Text extracted from two native vLLM responses to the same TTS file. The receipt includes the model response hashes and local character comparison. |
| [Reopened project](reopened.png) and [browser recording](application-reopen.mp4) | Actual wheel-installed app showing manually registered verifier outputs after an app restart and browser reload. The recording uses the generated MP3 as its audio track. |

For the shutdown fault injection, the harness briefly suspended the owned ASR service leader and its GPU worker. The installed CLI returned `shutdown_pending` for stop, status, start, and managed verify while the worker still had a GPU allocation. The original service record stayed intact. The harness resumed the paused processes, let the CLI stop the session, checked that its GPU workers disappeared, and restarted the same port. The restarted service transcribed the sample again and was then stopped.

The regression test separately covers a Linux session with an exited leader and a surviving worker. Together these checks cover response semantics, restart gating, GPU drainage and the next inference request.
