# local-ai-setup

Finden Sie heraus, welches lokale LLM Ihr Computer wirklich ausführen kann, und installieren Sie es mit einem Klick.

`local-ai-setup` erkennt CPU, RAM, GPU und VRAM, ordnet einen Katalog aktueller offener Modelle danach, wie gut sie zu Ihrem Rechner passen, installiert bei Bedarf [Ollama](https://ollama.com), lädt das gewählte Modell herunter und konfiguriert es (Kontextgröße, GPU-Layer) für den vorhandenen Speicher. Ein kleiner eingebauter Chat zeigt, ob alles funktioniert.

- Windows, macOS und Linux. NVIDIA, AMD, Intel Arc und Apple Silicon.
- Nur Python 3.9+ und seine Standardbibliothek. Nichts per `pip install` zu installieren.
- Weboberfläche auf `127.0.0.1` und ein Kommandozeilenmodus.
- Keine Telemetrie, kein Konto. Das Tool spricht mit Ihrem lokalen Ollama und für Downloads mit ollama.com, sonst mit niemandem.

[English](README.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Italiano](README.it.md) · [Português](README.pt.md) · [Русский](README.ru.md)

![Weboberfläche von local-ai-setup: Hardwareübersicht, Ollama-Status und sortierte Modelle](docs/screenshot.png)

## Schnellstart

Sie brauchen Python 3.9 oder neuer. Fehlt Ollama, wird es für Sie installiert (nach Bestätigung).

**Linux und macOS**

```bash
curl -L https://github.com/ACLClouds/local-ai-setup/archive/refs/heads/main.tar.gz | tar xz && python3 local-ai-setup-main/local_ai_setup.py
```

**Windows (PowerShell)**

```powershell
irm https://github.com/ACLClouds/local-ai-setup/archive/refs/heads/main.zip -OutFile las.zip; Expand-Archive las.zip . -Force; py local-ai-setup-main\local_ai_setup.py
```

Kein Python unter Windows? `winget install Python.Python.3.12`, dann ein neues Terminal öffnen. Unter macOS kommt `python3` mit den Xcode Command Line Tools (`xcode-select --install`) oder mit Homebrew.

**Mit git**

```bash
git clone https://github.com/ACLClouds/local-ai-setup.git
cd local-ai-setup
python3 local_ai_setup.py
```

Ihr Browser öffnet `http://127.0.0.1:7861` (den nächsten freien Port, falls 7861 belegt ist).

## Was die Weboberfläche macht

1. **Dieser Rechner**: Prozessor, Speicher, GPU und freier Speicherplatz, dazu der Zustand von Ollama (nicht installiert, installiert aber gestoppt, läuft).
2. **Empfohlene Modelle**: das am besten passende Modell oben, dann alle anderen, die passen, mit Filtern für Chat, Programmieren, Reasoning, Vision, klein und schnell sowie Embeddings. Bei jedem Modell steht, wie es läuft ("Komplett auf der GPU", "Aufgeteilt GPU+CPU", "Nur CPU" oder "Zu groß"), wie viel Speicher es braucht, die Downloadgröße und eine grobe Geschwindigkeit.
3. **Installieren**: Ein Klick lädt das Modell über die Ollama-API mit Live-Fortschritt herunter und legt dann eine abgestimmte Kopie namens `<model>-local:<tag>` mit passendem `num_ctx` an und, wenn das Modell nicht ganz in den VRAM passt, mit `num_gpu`. Das entsprechende Modelfile wird angezeigt.
4. **Modell testen**: ein minimaler Streaming-Chat, damit Sie sehen, dass es läuft, bevor Sie es in andere Tools einbinden.
5. **Nächste Schritte**: fertige Befehle zum Kopieren für das Terminal, Open WebUI, VS Code (Continue) und die OpenAI-kompatible API.

Die Oberfläche gibt es auf Englisch, Französisch, Deutsch, Spanisch, Italienisch, Portugiesisch und Russisch (je nach Browsersprache, oben über das Sprachmenü umschaltbar), sie funktioniert auf dem Smartphone und folgt dem hellen oder dunklen Systemdesign.

## Kommandozeile

```text
python3 local_ai_setup.py                       start the web interface
python3 local_ai_setup.py --detect              print the detected hardware as JSON
python3 local_ai_setup.py --recommend           print the ranked model table
python3 local_ai_setup.py --recommend --use coding
python3 local_ai_setup.py --install qwen3.5:4b --yes
python3 local_ai_setup.py --no-browser --port 8080
```

| Option | Bedeutung |
|---|---|
| `--detect` | Hardwarebericht als JSON ausgeben und beenden. |
| `--recommend` | Sortierte Tabelle ausgeben. Mit `--json` maschinenlesbar. |
| `--use` | Filter: `chat` (Standard), `coding`, `reasoning`, `vision`, `small`, `embeddings`, `all`. |
| `--install MODEL` | Bei Bedarf Ollama installieren, `MODEL` laden und die abgestimmte `-local`-Kopie anlegen. |
| `--yes` | Rückfragen mit Ja beantworten (Installation von Ollama). |
| `--speed N` | Zielgeschwindigkeit in Tokens/s für die Auswahl (Standard 15, 0 = beste Qualität, die passt). |
| `--max-ctx N` | Obergrenze für `num_ctx`. |
| `--hardware FILE` | Einen mit `--detect` gespeicherten JSON-Bericht statt dieses Rechners verwenden: für einen anderen PC planen oder testen. |
| `--no-browser`, `--port` | Optionen der Weboberfläche. |

Beispiel auf einem Desktop mit RTX 4070 (12 GB) und 32 GB RAM:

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

## Wie die Erkennung funktioniert

Jede Abfrage ist abgesichert: Ein fehlendes Tool oder eine ungewöhnliche Ausgabe bedeutet "unbekannt", nie einen Absturz.

| | Linux | macOS | Windows |
|---|---|---|---|
| CPU-Modell, Kerne | `/proc/cpuinfo`, `lscpu` | `sysctl machdep.cpu.brand_string`, `hw.physicalcpu` | Registry `ProcessorNameString`, `Win32_Processor` |
| AVX2 / AVX-512 | cpuinfo-Flags | `sysctl machdep.cpu.leaf7_features` | `IsProcessorFeaturePresent` |
| RAM gesamt / frei | `/proc/meminfo` | `sysctl hw.memsize`, `vm_stat` | `GlobalMemoryStatusEx` |
| NVIDIA | `nvidia-smi --query-gpu` | | `nvidia-smi --query-gpu` |
| AMD | `rocm-smi --json`, dann `/sys/class/drm/*/mem_info_vram_total` | `system_profiler SPDisplaysDataType` | `Win32_VideoController` + Registry `HardwareInformation.qwMemorySize` (AdapterRAM endet bei 4 GB) |
| Intel Arc | `lspci` + bekannter VRAM je Modell | | `Win32_VideoController` + bekannter VRAM je Modell |
| Apple Silicon | | Chipname aus `sysctl`, Unified Memory | |
| Freier Speicherplatz | dort, wo Ollama die Modelle ablegt (`OLLAMA_MODELS` oder `~/.ollama/models`) | ebenso | ebenso |

Integrierte GPUs (Intel UHD/Iris, kleine reservierte Bereiche von AMD-APUs) werden angezeigt, aber für die Inferenz nicht gezählt.

## Wie die Empfehlung funktioniert

- **Benötigter Speicher** = Modellgewichte im Speicher + KV-Cache für den gewählten Kontext + etwa 10 % Laufzeit-Overhead. Wenn ollama.com den Speicherbedarf eines Tags veröffentlicht, dient dieser Wert als Basis.
- **Nutzbarer Speicher**: VRAM minus eine kleine Reserve für den Desktop; System-RAM minus 20 % (mindestens 2 GB) für das Betriebssystem. Auf Apple Silicon kann die GPU etwa 70 % des Unified Memory nutzen (75 % ab 36 GB), das ist die Grenze, die macOS standardmäßig setzt. Mehrere GPUs desselben Herstellers werden zusammengezählt.
- **Passung**: "Komplett auf der GPU", wenn das Modell in den nutzbaren VRAM passt, "Aufgeteilt GPU+CPU", wenn VRAM plus RAM reichen, "Nur CPU" ohne nutzbare GPU, sonst "Zu groß".
- **Geschwindigkeit**: Für jeden Token werden die aktiven Gewichte einmal gelesen, Tokens/s sind also grob die Speicherbandbreite geteilt durch die pro Token gelesenen Bytes. Die GPU-Bandbreite stammt aus einer Tabelle gängiger Karten (sonst ein Herstellerstandard), für CPU-RAM werden etwa 50 GB/s angenommen. Mixture-of-Experts-Modelle (MoE) lesen nur ihre aktiven Experten (3B von 35B bei `qwen3.6:35b-a3b`); deshalb bleiben sie auf der CPU oder aufgeteilt auf GPU und RAM brauchbar, während ein dichtes 27B-Modell kriecht. Das sind Schätzungen zum Vergleichen von Modellen, keine Benchmarks.
- **Reihenfolge**: zuerst Modelle, die passen, dann die mit genug Speicherplatz, dann die, die das Geschwindigkeitsziel erreichen (standardmäßig 15 Tokens/s, änderbar mit `--speed N`, 0 nur für Qualität), dann nach Qualität. Auf CPUs ohne AVX2 zählen hybride Architekturen (Qwen 3.5) als doppelt so langsam, wie gemessen. Ohne Filter ist die Hauptempfehlung ein allgemeines Chat-Modell.
- **num_ctx**: die größte Standardgröße (4K, 8K, 16K, 32K ...), die noch in den übrigen Speicher passt, begrenzt auf 32K auf der GPU, 16K bei Aufteilung und 8K auf der CPU, und nie über dem Maximum des Modells.
- **num_gpu**: Bei einem aufgeteilten Modell die Zahl der Layer, die nach KV-Cache und Rechenpuffern in den VRAM passen. Passt das Modell ganz hinein, entscheidet Ollama.

Das abgestimmte Modell wird über `POST /api/create` angelegt:

```text
FROM gpt-oss:latest
PARAMETER num_ctx 16384
PARAMETER num_gpu 16
```

## Modellkatalog

Zuletzt aktualisiert am **2026-12-08**. Die Größen sind die Standard-Downloads (Q4), wie sie auf [ollama.com/library](https://ollama.com/library) stehen. Die Daten liegen in [`local_ai_setup/catalog.json`](local_ai_setup/catalog.json).

| Modell | Ollama-Tag | Download | Kontext | Typ | Einsatz |
|---|---|---|---|---|---|
| Qwen 3.8 27B | `qwen3.8:latest` | 18 GB | 256K | dense | Chat, Code, Reasoning, Vision |
| Qwen 3.6 27B | `qwen3.6:27b` | 18 GB | 256K | dense | Chat, Code, Reasoning, Vision |
| Qwen 3.6 27B Coding | `qwen3.6:27b-coding` | 18 GB | 256K | dense | Code |
| Qwen 3.6 35B-A3B | `qwen3.6:35b-a3b` | 23 GB | 256K | MoE, 3B aktiv | Chat, Code, Reasoning, Vision |
| Qwen 3.6 35B-A3B Coding | `qwen3.6:35b-a3b-coding` | 23 GB | 256K | MoE, 3B aktiv | Code |
| Qwen 3.5 0.8B | `qwen3.5:0.8b` | 1,2 GB | 256K | dense | Chat, Vision, klein |
| Qwen 3.5 2B | `qwen3.5:2b` | 2,7 GB | 256K | dense | Chat, Vision, klein |
| Qwen 3.5 4B | `qwen3.5:4b` | 3,3 GB | 256K | dense | Chat, Reasoning, Vision, klein |
| Qwen 3.5 9B | `qwen3.5:latest` | 6,6 GB | 256K | dense | Chat, Code, Reasoning, Vision |
| Qwen 3.5 27B | `qwen3.5:27b` | 17 GB | 256K | dense | Chat, Code, Reasoning, Vision |
| Qwen 3.5 35B-A3B | `qwen3.5:35b-a3b` | 22 GB | 256K | MoE, 3B aktiv | Chat, Reasoning, Vision |
| Qwen 3.5 122B-A10B | `qwen3.5:122b-a10b` | 81 GB | 256K | MoE, 10B aktiv | Chat, Code, Reasoning, Vision |
| Gemma 4 E2B | `gemma4:e2b` | 4,6 GB | 128K | dense | Chat, Vision, klein |
| Gemma 4 E4B | `gemma4:latest` | 6,6 GB | 128K | dense | Chat, Vision |
| Gemma 4 12B | `gemma4:12b` | 7,7 GB | 256K | dense | Chat, Reasoning, Vision |
| Gemma 4 26B-A4B | `gemma4:26b-a4b` | 16 GB | 256K | MoE, 3,8B aktiv | Chat, Code, Reasoning, Vision |
| Gemma 4 31B | `gemma4:31b` | 19 GB | 256K | dense | Chat, Code, Reasoning, Vision |
| gpt-oss 20B | `gpt-oss:latest` | 14 GB | 128K | MoE, 3,6B aktiv | Chat, Code, Reasoning |
| gpt-oss 120B | `gpt-oss:120b` | 65 GB | 128K | MoE, 5,1B aktiv | Chat, Code, Reasoning |
| Qwen 3 8B | `qwen3:8b` | 5,2 GB | 40K | dense | Chat, Code, Reasoning |
| Qwen 3 1.7B | `qwen3:1.7b` | 1,4 GB | 40K | dense | Chat, Reasoning, klein |
| Qwen 3 0.6B | `qwen3:0.6b` | 0,5 GB | 40K | dense | Chat, klein |
| Qwen3 4B | `qwen3:4b` | 2,5 GB | 256K | dense | Chat, Reasoning, klein |
| Qwen3 30B-A3B | `qwen3:30b-a3b` | 19 GB | 256K | MoE, 3,3B aktiv | Chat, Reasoning |
| Qwen3-Coder 30B-A3B | `qwen3-coder:latest` | 19 GB | 256K | MoE, 3,3B aktiv | Code |
| DeepSeek-R1 7B | `deepseek-r1:7b` | 4,7 GB | 128K | dense | Reasoning |
| DeepSeek-R1 14B | `deepseek-r1:14b` | 9 GB | 128K | dense | Reasoning |
| Phi-4 mini 3.8B | `phi4-mini:latest` | 2,5 GB | 128K | dense | Chat, Reasoning, klein |
| LFM3 1.7B | `lfm3:latest` | 1,1 GB | 256K | dense | Chat, klein |
| Llama 3.2 3B | `llama3.2:latest` | 2 GB | 128K | dense | Chat, klein |
| Llama 3.2 1B | `llama3.2:1b` | 1,3 GB | 128K | dense | Chat, klein |
| Gemma 3 1B | `gemma3:1b` | 0,8 GB | 32K | dense | Chat, klein |
| Gemma 3 270M | `gemma3:270m` | 0,3 GB | 32K | dense | Chat, klein |
| Qwen3 Embedding 0.6B | `qwen3-embedding:0.6b` | 0,6 GB | 32K | dense | Embeddings |
| nomic-embed-text | `nomic-embed-text:latest` | 0,3 GB | 2K | dense | Embeddings |

## FAQ

**Nicht genug VRAM für das gewünschte Modell?**
Wählen Sie es trotzdem, wenn "Aufgeteilt GPU+CPU" angezeigt wird: Ollama hält so viele Layer auf der GPU, wie hineinpassen (`num_gpu`), und führt den Rest im RAM aus. Das funktioniert, ist nur langsamer. Mixture-of-Experts-Modelle (mit MoE markiert) kommen damit viel besser zurecht als dichte Modelle gleicher Größe; ein 35B-MoE, aufgeteilt auf eine 12-GB-GPU und RAM, ist daher oft schneller als ein dichtes 27B in derselben Lage.

**Gar keine GPU?**
Kein Problem. Kleine Modelle (2-4B) antworten auf einer aktuellen CPU in Lesegeschwindigkeit, und ab 32 GB RAM sind die MoE-Modelle (`qwen3.6:35b-a3b`, `gpt-oss:latest`, `gemma4:26b-a4b`) eine gute Wahl. CPUs ohne AVX2 sind deutlich langsamer und werden markiert.

**Wird meine AMD- oder Intel-GPU unterstützt?**
AMD-Karten nutzen ROCm unter Linux und sonst Vulkan; Intel Arc nutzt das Vulkan-Backend von Ollama. Die Erkennung funktioniert für beide; ob die GPU tatsächlich genutzt wird, hängt von Ihrer Ollama-Version und den Treibern ab.

**Mac mit Apple Silicon?**
Ollama nutzt Metal und Unified Memory. Das Tool rechnet etwa 70-75 % Ihres RAM als für die GPU nutzbar. Größere Modelle werden als aufgeteilt oder zu groß markiert.

**Installiert es etwas, ohne zu fragen?**
Nein. Vor der Installation von Ollama wird immer gefragt. Unter Linux läuft das offizielle Skript (`curl -fsSL https://ollama.com/install.sh | sh`), das im Terminal nach Ihrem sudo-Passwort fragt. Unter macOS und Windows wird der offizielle Installer von ollama.com heruntergeladen und geöffnet; Sie klicken sich selbst durch. Modelle werden nur heruntergeladen, wenn Sie auf Install klicken.

**Wird irgendetwas irgendwohin gesendet?**
Keine Telemetrie. Die Weboberfläche lauscht nur auf 127.0.0.1, lehnt Anfragen mit einem anderen Host-Header ab und verlangt für jede Aktion ein Token, das bei jedem Start neu erzeugt wird. Downloads laufen über Ollama selbst von ollama.com.

**Ollama läuft auf einem anderen Port oder Rechner?**
Setzen Sie `OLLAMA_HOST` wie für Ollama, zum Beispiel `OLLAMA_HOST=127.0.0.1:11435 python3 local_ai_setup.py`.

**Die Werte passen nicht zu meinem Rechner.**
Führen Sie `python3 local_ai_setup.py --detect` aus und eröffnen Sie ein Issue mit der Ausgabe und dem, was Sie erwartet haben.

## Entwicklung

```bash
python3 -m unittest            # 80+ tests, standard library only
```

Die Tests decken das Parsen der Ausgaben von `nvidia-smi`, `rocm-smi`, `system_profiler`, PowerShell und Registry ab (Fixtures in `tests/fixtures`), die Reihenfolge für mehrere Rechner (8-GB-Laptop ohne GPU, 16 GB + RTX 3060, 32 GB + RTX 4090, M3 Pro 18 GB, 64 GB nur CPU), `num_ctx` / `num_gpu` und den Webserver von Anfang bis Ende gegen ein simuliertes Ollama (`tests/fake_ollama.py`).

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

## Mitwirken

Der Katalog ändert sich alle paar Wochen, und Pull Requests, die ihn aktuell halten, sind der nützlichste Beitrag.

1. `local_ai_setup/catalog.json` bearbeiten: Tag, Downloadgröße von der Tags-Seite auf ollama.com, `usage_gb`, falls die Seite einen Speicherbereich angibt, Parameter (`params_b`, `active_b`, `moe`), Zahl der Layer, maximaler Kontext, Einsatzzwecke und eine einzeilige Notiz in den 7 Sprachen (en, fr, de, es, it, pt, ru; Englisch ist Pflicht).
2. `last_updated` aktualisieren.
3. `python3 -m unittest` ausführen (der Katalog wird von den Tests geprüft).

Fehlerberichte mit der Ausgabe von `--detect` sind willkommen, besonders für GPUs, die wir nicht testen konnten. Übersetzungen: den Block `en` in `local_ai_setup/static/i18n.js` kopieren.

## Lizenz

MIT, siehe [LICENSE](LICENSE). Copyright ACLClouds.

## Rund um die Uhr auf einem Server

Ein Desktop-PC ist ideal, um Modelle auszuprobieren. Soll ein Modell rund um die Uhr für ein Team, einen Bot oder eine App antworten, können Sie dasselbe Ollama-Setup auf einem Server betreiben. Die [VPS für LLMs von ACLClouds](https://aclclouds.com/de/vps/llm?utm_source=github&utm_campaign=local-ai-setup) sind dafür ausgelegt.
