# local-ai-setup

Find out which local LLM your computer can actually run, then install it in one click.

`local-ai-setup` detects your CPU, RAM, GPU and VRAM, ranks a catalogue of current open models by how well they fit your machine, installs [Ollama](https://ollama.com) if needed, downloads the model you pick and configures it (context size, GPU layers) for the memory you have. A small built-in chat lets you check that it works.

- Windows, macOS and Linux. NVIDIA, AMD, Intel Arc and Apple Silicon.
- Python 3.9+ standard library only. Nothing to `pip install`.
- Web interface on `127.0.0.1` and a command line mode.
- No telemetry, no account. It talks to your local Ollama and to ollama.com for downloads, nothing else.

[English](README.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Italiano](README.it.md) · [Português](README.pt.md) · [Русский](README.ru.md)

![local-ai-setup web interface: hardware summary, Ollama status and ranked models](docs/screenshot.png)

## Quick start

You need Python 3.9 or newer. Ollama is installed for you if it is missing (after you confirm).

**Linux and macOS**

```bash
curl -L https://github.com/ACLClouds/local-ai-setup/archive/refs/heads/main.tar.gz | tar xz && python3 local-ai-setup-main/local_ai_setup.py
```

**Windows (PowerShell)**

```powershell
irm https://github.com/ACLClouds/local-ai-setup/archive/refs/heads/main.zip -OutFile las.zip; Expand-Archive las.zip . -Force; py local-ai-setup-main\local_ai_setup.py
```

No Python on Windows? `winget install Python.Python.3.12`, then open a new terminal. On macOS, `python3` comes with the Xcode command line tools (`xcode-select --install`) or Homebrew.

**With git**

```bash
git clone https://github.com/ACLClouds/local-ai-setup.git
cd local-ai-setup
python3 local_ai_setup.py
```

Your browser opens on `http://127.0.0.1:7861` (the next free port if 7861 is taken).

## What the web interface does

1. **This machine**: processor, memory, GPU and free disk space, plus the state of Ollama (not installed, installed but stopped, running).
2. **Recommended models**: the best fit for your machine on top, then every other model that fits, with filters for chat, coding, reasoning, vision, small and fast, and embeddings. Each model shows how it runs ("Runs fully on GPU", "GPU+CPU split", "CPU only" or "Too big"), the memory it needs, the download size and a rough speed.
3. **Install**: one click downloads the model through the Ollama API with live progress, then creates a tuned copy named `<model>-local:<tag>` with the right `num_ctx` and, when the model does not fit entirely in VRAM, `num_gpu`. The equivalent Modelfile is shown.
4. **Test the model**: a minimal streaming chat, so you know it works before wiring it into other tools.
5. **Next steps**: ready-to-copy commands for the terminal, Open WebUI, VS Code (Continue) and the OpenAI-compatible API.

The interface is in English, French, German, Spanish, Italian, Portuguese and Russian (picked from your browser language, switchable with the language menu at the top), works on phones, and follows your light or dark system theme.

## Command line

```text
python3 local_ai_setup.py                       start the web interface
python3 local_ai_setup.py --detect              print the detected hardware as JSON
python3 local_ai_setup.py --recommend           print the ranked model table
python3 local_ai_setup.py --recommend --use coding
python3 local_ai_setup.py --install qwen3.5:4b --yes
python3 local_ai_setup.py --no-browser --port 8080
```

| Option | Meaning |
|---|---|
| `--detect` | Print the hardware report as JSON and exit. |
| `--recommend` | Print the ranked table. Add `--json` for machine-readable output. |
| `--use` | Filter: `chat` (default), `coding`, `reasoning`, `vision`, `small`, `embeddings`, `all`. |
| `--install MODEL` | Install Ollama if needed, pull `MODEL` and create the tuned `-local` copy. |
| `--yes` | Answer yes to confirmations (installing Ollama). |
| `--speed N` | Speed target in tokens/s for the pick (default 15, 0 = best quality that fits). |
| `--max-ctx N` | Upper bound for `num_ctx`. |
| `--hardware FILE` | Use a JSON report saved with `--detect` instead of this machine: plan for another PC, or test. |
| `--no-browser`, `--port` | Web interface options. |

Example on a desktop with an RTX 4070 (12 GB) and 32 GB of RAM:

```text
Model                      Tag                 Fit                Memory  Download  Speed           num_ctx  num_gpu
-------------------------  ------------------  -----------------  ------  --------  --------------  -------  -------
Qwen 3.6 35B-A3B (MoE)     qwen3.6:35b-a3b     GPU+CPU split      26 GB   23 GB     good ~17 tok/s  16384    16
Gemma 4 26B-A4B (MoE)      gemma4:26b-a4b      GPU+CPU split      20 GB   16 GB     good ~17 tok/s  16384    16
gpt-oss 20B (MoE)          gpt-oss:latest      GPU+CPU split      16 GB   14 GB     good ~21 tok/s  16384    16
Gemma 4 12B                gemma4:12b          runs fully on GPU  9.4 GB  7.7 GB    fast ~36 tok/s  32768    all
Qwen 3.5 9B                qwen3.5:latest      runs fully on GPU  8.5 GB  6.6 GB    fast ~42 tok/s  32768    all
...
Qwen 3.6 27B               qwen3.6:27b         GPU+CPU split      20 GB   18 GB     slow ~2 tok/s   16384    33
```

## How detection works

Every probe is wrapped: a missing tool or an odd output means "unknown", never a crash.

| | Linux | macOS | Windows |
|---|---|---|---|
| CPU model, cores | `/proc/cpuinfo`, `lscpu` | `sysctl machdep.cpu.brand_string`, `hw.physicalcpu` | registry `ProcessorNameString`, `Win32_Processor` |
| AVX2 / AVX-512 | cpuinfo flags | `sysctl machdep.cpu.leaf7_features` | `IsProcessorFeaturePresent` |
| RAM total / free | `/proc/meminfo` | `sysctl hw.memsize`, `vm_stat` | `GlobalMemoryStatusEx` |
| NVIDIA | `nvidia-smi --query-gpu` | | `nvidia-smi --query-gpu` |
| AMD | `rocm-smi --json`, then `/sys/class/drm/*/mem_info_vram_total` | `system_profiler SPDisplaysDataType` | `Win32_VideoController` + registry `HardwareInformation.qwMemorySize` (AdapterRAM stops at 4 GB) |
| Intel Arc | `lspci` + known VRAM per model | | `Win32_VideoController` + known VRAM per model |
| Apple Silicon | | chip name from `sysctl`, unified memory | |
| Free disk | where Ollama stores models (`OLLAMA_MODELS` or `~/.ollama/models`) | same | same |

Integrated GPUs (Intel UHD/Iris, small AMD APU carve-outs) are listed but not counted for inference.

## How the recommendation works

- **Memory needed** = model weights in memory + KV cache for the chosen context + about 10% runtime overhead. When ollama.com publishes the memory use of a tag, that number is used as the base.
- **Usable memory**: VRAM minus a small reserve for the desktop; system RAM minus 20% (at least 2 GB) for the OS. On Apple Silicon the GPU can use about 70% of unified memory (75% from 36 GB up), which is the limit macOS sets by default. Several GPUs of the same vendor are added together.
- **Fit**: "runs fully on GPU" if it fits in usable VRAM, "GPU+CPU split" if VRAM plus RAM is enough, "CPU only" with no usable GPU, otherwise "too big".
- **Speed**: generating a token means reading the active weights once, so tokens/s is roughly memory bandwidth divided by the bytes read per token. GPU bandwidth comes from a table of common cards (vendor default otherwise), CPU RAM is taken as about 50 GB/s. Mixture-of-Experts (MoE) models only read their active experts (3B of 35B for `qwen3.6:35b-a3b`), which is why they stay usable on CPU or split across GPU and RAM while a dense 27B model crawls. These are estimates to compare models, not benchmarks.
- **Ranking**: models that fit, then those with enough disk space, then those that reach the speed target (15 tokens/s by default, `--speed N` to change it, 0 for quality only), then by quality. On CPUs without AVX2, hybrid architectures (Qwen 3.5) count as twice as slow, as measured. Without a filter, the headline pick is a general chat model.
- **num_ctx**: the largest standard size (4K, 8K, 16K, 32K...) that still fits in the memory left over, capped at 32K on GPU, 16K when split and 8K on CPU, and never above the model's maximum.
- **num_gpu**: when a model is split, the number of layers that fit in VRAM after the KV cache and compute buffers. When it fits fully, it is left to Ollama.

The tuned model is created through `POST /api/create`:

```text
FROM gpt-oss:latest
PARAMETER num_ctx 16384
PARAMETER num_gpu 16
```

## Model catalogue

Last updated **2026-12-08**. Sizes are the default (Q4) downloads listed on [ollama.com/library](https://ollama.com/library). The data lives in [`local_ai_setup/catalog.json`](local_ai_setup/catalog.json).

| Model | Ollama tag | Download | Context | Type | Uses |
|---|---|---|---|---|---|
| Qwen 3.8 27B | `qwen3.8:latest` | 18 GB | 256K | dense | chat, coding, reasoning, vision |
| Qwen 3.6 27B | `qwen3.6:27b` | 18 GB | 256K | dense | chat, coding, reasoning, vision |
| Qwen 3.6 27B Coding | `qwen3.6:27b-coding` | 18 GB | 256K | dense | coding |
| Qwen 3.6 35B-A3B | `qwen3.6:35b-a3b` | 23 GB | 256K | MoE, 3B active | chat, coding, reasoning, vision |
| Qwen 3.6 35B-A3B Coding | `qwen3.6:35b-a3b-coding` | 23 GB | 256K | MoE, 3B active | coding |
| Qwen 3.5 0.8B | `qwen3.5:0.8b` | 1.2 GB | 256K | dense | chat, vision, small |
| Qwen 3.5 2B | `qwen3.5:2b` | 2.7 GB | 256K | dense | chat, vision, small |
| Qwen 3.5 4B | `qwen3.5:4b` | 3.3 GB | 256K | dense | chat, reasoning, vision, small |
| Qwen 3.5 9B | `qwen3.5:latest` | 6.6 GB | 256K | dense | chat, coding, reasoning, vision |
| Qwen 3.5 27B | `qwen3.5:27b` | 17 GB | 256K | dense | chat, coding, reasoning, vision |
| Qwen 3.5 35B-A3B | `qwen3.5:35b-a3b` | 22 GB | 256K | MoE, 3B active | chat, reasoning, vision |
| Qwen 3.5 122B-A10B | `qwen3.5:122b-a10b` | 81 GB | 256K | MoE, 10B active | chat, coding, reasoning, vision |
| Gemma 4 E2B | `gemma4:e2b` | 4.6 GB | 128K | dense | chat, vision, small |
| Gemma 4 E4B | `gemma4:latest` | 6.6 GB | 128K | dense | chat, vision |
| Gemma 4 12B | `gemma4:12b` | 7.7 GB | 256K | dense | chat, reasoning, vision |
| Gemma 4 26B-A4B | `gemma4:26b-a4b` | 16 GB | 256K | MoE, 3.8B active | chat, coding, reasoning, vision |
| Gemma 4 31B | `gemma4:31b` | 19 GB | 256K | dense | chat, coding, reasoning, vision |
| gpt-oss 20B | `gpt-oss:latest` | 14 GB | 128K | MoE, 3.6B active | chat, coding, reasoning |
| gpt-oss 120B | `gpt-oss:120b` | 65 GB | 128K | MoE, 5.1B active | chat, coding, reasoning |
| Qwen 3 8B | `qwen3:8b` | 5.2 GB | 40K | dense | chat, coding, reasoning |
| Qwen 3 1.7B | `qwen3:1.7b` | 1.4 GB | 40K | dense | chat, reasoning, small |
| Qwen 3 0.6B | `qwen3:0.6b` | 0.5 GB | 40K | dense | chat, small |
| Qwen3 4B | `qwen3:4b` | 2.5 GB | 256K | dense | chat, reasoning, small |
| Qwen3 30B-A3B | `qwen3:30b-a3b` | 19 GB | 256K | MoE, 3.3B active | chat, reasoning |
| Qwen3-Coder 30B-A3B | `qwen3-coder:latest` | 19 GB | 256K | MoE, 3.3B active | coding |
| DeepSeek-R1 7B | `deepseek-r1:7b` | 4.7 GB | 128K | dense | reasoning |
| DeepSeek-R1 14B | `deepseek-r1:14b` | 9 GB | 128K | dense | reasoning |
| Phi-4 mini 3.8B | `phi4-mini:latest` | 2.5 GB | 128K | dense | chat, reasoning, small |
| LFM3 1.7B | `lfm3:latest` | 1.1 GB | 256K | dense | chat, small |
| Llama 3.2 3B | `llama3.2:latest` | 2 GB | 128K | dense | chat, small |
| Llama 3.2 1B | `llama3.2:1b` | 1.3 GB | 128K | dense | chat, small |
| Gemma 3 1B | `gemma3:1b` | 0.8 GB | 32K | dense | chat, small |
| Gemma 3 270M | `gemma3:270m` | 0.3 GB | 32K | dense | chat, small |
| Qwen3 Embedding 0.6B | `qwen3-embedding:0.6b` | 0.6 GB | 32K | dense | embeddings |
| nomic-embed-text | `nomic-embed-text:latest` | 0.3 GB | 2K | dense | embeddings |

## FAQ

**Not enough VRAM for the model I want?**
Pick it anyway if it shows "GPU+CPU split": Ollama keeps as many layers as fit on the GPU (`num_gpu`) and runs the rest from RAM. It works, it is just slower. Mixture-of-Experts models (marked MoE) handle this much better than dense models of the same size, so a 35B MoE split across a 12 GB GPU and RAM is often faster than a dense 27B in the same situation.

**No GPU at all?**
That is fine. Small models (2-4B) answer at reading speed on a recent CPU, and with 32 GB of RAM or more the MoE models (`qwen3.6:35b-a3b`, `gpt-oss:latest`, `gemma4:26b-a4b`) are good choices. CPUs without AVX2 are much slower and are flagged.

**Is my AMD or Intel GPU supported?**
AMD cards use ROCm on Linux and Vulkan elsewhere; Intel Arc uses Ollama's Vulkan backend. Detection works for both; actual GPU use depends on your Ollama version and drivers.

**Mac with Apple Silicon?**
Ollama uses Metal and unified memory. The tool counts about 70-75% of your RAM as usable by the GPU. Models larger than that are marked as split or too big.

**Does it install anything without asking?**
No. Installing Ollama always asks first. On Linux it runs the official script (`curl -fsSL https://ollama.com/install.sh | sh`), which asks for your sudo password in the terminal. On macOS and Windows it downloads the official installer from ollama.com and opens it; you click through it. Models are only downloaded when you press Install.

**Is anything sent anywhere?**
No telemetry. The web interface listens on 127.0.0.1 only, rejects requests with another Host header and requires a per-run token for every action. Downloads go to ollama.com through Ollama itself.

**Ollama runs on another port or machine?**
Set `OLLAMA_HOST` as you would for Ollama, for example `OLLAMA_HOST=127.0.0.1:11435 python3 local_ai_setup.py`.

**The numbers look wrong for my machine.**
Run `python3 local_ai_setup.py --detect` and open an issue with the output and what you expected.

## Development

```bash
python3 -m unittest            # 80+ tests, standard library only
```

Tests cover parsing of `nvidia-smi`, `rocm-smi`, `system_profiler`, PowerShell and registry outputs (fixtures in `tests/fixtures`), the ranking for several machines (8 GB laptop without GPU, 16 GB + RTX 3060, 32 GB + RTX 4090, M3 Pro 18 GB, 64 GB CPU-only), `num_ctx` / `num_gpu`, and the web server end to end against a fake Ollama (`tests/fake_ollama.py`).

```text
local_ai_setup.py          entry point
local_ai_setup/
  detect.py                hardware probes and parsers
  catalog.json, catalog.py model data and validation
  recommend.py             fit, speed, num_ctx, num_gpu, ranking
  ollama.py                Ollama HTTP client
  actions.py               install Ollama, pull and configure a model
  server.py                local web server (127.0.0.1 only)
  cli.py                   command line
  static/                  HTML, CSS, JS, translations
tests/
```

## Contributing

The catalogue changes every few weeks, and pull requests to keep it current are the most useful contribution.

1. Edit `local_ai_setup/catalog.json`: tag, download size from the ollama.com tags page, `usage_gb` if the page shows a memory range, parameters (`params_b`, `active_b`, `moe`), layer count, maximum context, uses and a one-line note in the 7 languages (en, fr, de, es, it, pt, ru; English is required).
2. Update `last_updated`.
3. Run `python3 -m unittest` (the catalogue is validated by the tests).

Bug reports with the output of `--detect` are welcome, especially for GPUs we could not test. Translations: copy the `en` block in `local_ai_setup/static/i18n.js`.

## License

MIT, see [LICENSE](LICENSE). Copyright ACLClouds.

## Run it 24/7 on a server

A desktop is great for trying models. If you want a model that answers around the clock for a team, a bot or an app, you can run the same Ollama setup on a server. [ACLClouds VPS for LLMs](https://aclclouds.com/en/vps/llm?utm_source=github&utm_campaign=local-ai-setup) are sized for this.
