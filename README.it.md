# local-ai-setup

Scopri quale LLM locale il tuo computer riesce davvero a far girare, poi installalo con un clic.

`local-ai-setup` rileva CPU, RAM, GPU e VRAM, ordina un catalogo di modelli aperti recenti in base a quanto si adattano alla tua macchina, installa [Ollama](https://ollama.com) se serve, scarica il modello che scegli e lo configura (dimensione del contesto, layer su GPU) per la memoria che hai. Una piccola chat integrata ti permette di verificare che funzioni.

- Windows, macOS e Linux. NVIDIA, AMD, Intel Arc e Apple Silicon.
- Solo Python 3.9+ e la sua libreria standard. Niente da installare con `pip install`.
- Interfaccia web su `127.0.0.1` e modalità a riga di comando.
- Nessuna telemetria, nessun account. Parla con il tuo Ollama locale e con ollama.com per i download, con nient'altro.

[English](README.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Italiano](README.it.md) · [Português](README.pt.md) · [Русский](README.ru.md)

![Interfaccia web di local-ai-setup: riepilogo dell'hardware, stato di Ollama e modelli ordinati](docs/screenshot.png)

## Avvio rapido

Serve Python 3.9 o successivo. Se manca Ollama, viene installato per te (dopo la tua conferma).

**Linux e macOS**

```bash
curl -L https://github.com/ACLClouds/local-ai-setup/archive/refs/heads/main.tar.gz | tar xz && python3 local-ai-setup-main/local_ai_setup.py
```

**Windows (PowerShell)**

```powershell
irm https://github.com/ACLClouds/local-ai-setup/archive/refs/heads/main.zip -OutFile las.zip; Expand-Archive las.zip . -Force; py local-ai-setup-main\local_ai_setup.py
```

Niente Python su Windows? `winget install Python.Python.3.12`, poi apri un nuovo terminale. Su macOS, `python3` arriva con gli strumenti da riga di comando di Xcode (`xcode-select --install`) o con Homebrew.

**Con git**

```bash
git clone https://github.com/ACLClouds/local-ai-setup.git
cd local-ai-setup
python3 local_ai_setup.py
```

Il browser si apre su `http://127.0.0.1:7861` (o sulla prima porta libera successiva se la 7861 è occupata).

## Cosa fa l'interfaccia web

1. **Questa macchina**: processore, memoria, GPU e spazio libero su disco, più lo stato di Ollama (non installato, installato ma fermo, in esecuzione).
2. **Modelli consigliati**: in cima quello più adatto alla tua macchina, poi tutti gli altri che ci stanno, con filtri per chat, programmazione, ragionamento, visione, piccoli e veloci, ed embedding. Per ogni modello è indicato come gira ("Tutto sulla GPU", "Diviso GPU+CPU", "Solo CPU" o "Troppo grande"), la memoria necessaria, la dimensione del download e una velocità indicativa.
3. **Installa**: un clic scarica il modello tramite l'API di Ollama con l'avanzamento in tempo reale, poi crea una copia ottimizzata chiamata `<model>-local:<tag>` con il `num_ctx` giusto e, se il modello non sta tutto in VRAM, `num_gpu`. Viene mostrato il Modelfile equivalente.
4. **Prova il modello**: una chat minima in streaming, per sapere che funziona prima di collegarlo ad altri strumenti.
5. **Passi successivi**: comandi pronti da copiare per il terminale, Open WebUI, VS Code (Continue) e l'API compatibile con OpenAI.

L'interfaccia è in inglese, francese, tedesco, spagnolo, italiano, portoghese e russo (scelta in base alla lingua del browser, modificabile dal menu delle lingue in alto), funziona sul telefono e segue il tema chiaro o scuro del sistema.

## Riga di comando

```text
python3 local_ai_setup.py                       start the web interface
python3 local_ai_setup.py --detect              print the detected hardware as JSON
python3 local_ai_setup.py --recommend           print the ranked model table
python3 local_ai_setup.py --recommend --use coding
python3 local_ai_setup.py --install qwen3.5:4b --yes
python3 local_ai_setup.py --no-browser --port 8080
```

| Opzione | Significato |
|---|---|
| `--detect` | Stampa il report dell'hardware in JSON ed esce. |
| `--recommend` | Stampa la tabella ordinata. Aggiungi `--json` per un output leggibile dalle macchine. |
| `--use` | Filtro: `chat` (predefinito), `coding`, `reasoning`, `vision`, `small`, `embeddings`, `all`. |
| `--install MODEL` | Installa Ollama se serve, scarica `MODEL` e crea la copia ottimizzata `-local`. |
| `--yes` | Risponde sì alle conferme (installazione di Ollama). |
| `--speed N` | Velocità obiettivo in token/s per la scelta (predefinito 15, 0 = la migliore qualità che ci sta). |
| `--max-ctx N` | Limite massimo per `num_ctx`. |
| `--hardware FILE` | Usa un report JSON salvato con `--detect` al posto di questa macchina: per pianificare un altro PC o per i test. |
| `--no-browser`, `--port` | Opzioni dell'interfaccia web. |

Esempio su un desktop con una RTX 4070 (12 GB) e 32 GB di RAM:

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

## Come funziona il rilevamento

Ogni controllo è protetto: uno strumento mancante o un output strano significa "sconosciuto", mai un crash.

| | Linux | macOS | Windows |
|---|---|---|---|
| Modello di CPU, core | `/proc/cpuinfo`, `lscpu` | `sysctl machdep.cpu.brand_string`, `hw.physicalcpu` | registro `ProcessorNameString`, `Win32_Processor` |
| AVX2 / AVX-512 | flag di cpuinfo | `sysctl machdep.cpu.leaf7_features` | `IsProcessorFeaturePresent` |
| RAM totale / libera | `/proc/meminfo` | `sysctl hw.memsize`, `vm_stat` | `GlobalMemoryStatusEx` |
| NVIDIA | `nvidia-smi --query-gpu` | | `nvidia-smi --query-gpu` |
| AMD | `rocm-smi --json`, poi `/sys/class/drm/*/mem_info_vram_total` | `system_profiler SPDisplaysDataType` | `Win32_VideoController` + registro `HardwareInformation.qwMemorySize` (AdapterRAM si ferma a 4 GB) |
| Intel Arc | `lspci` + VRAM nota per modello | | `Win32_VideoController` + VRAM nota per modello |
| Apple Silicon | | nome del chip da `sysctl`, memoria unificata | |
| Disco libero | dove Ollama salva i modelli (`OLLAMA_MODELS` o `~/.ollama/models`) | idem | idem |

Le GPU integrate (Intel UHD/Iris, piccole riserve delle APU AMD) vengono elencate ma non contano per l'inferenza.

## Come funziona la raccomandazione

- **Memoria necessaria** = pesi del modello in memoria + cache KV per il contesto scelto + circa il 10% di overhead del runtime. Quando ollama.com pubblica l'uso di memoria di un tag, si parte da quel valore.
- **Memoria utilizzabile**: la VRAM meno una piccola riserva per il desktop; la RAM di sistema meno il 20% (almeno 2 GB) per il sistema operativo. Su Apple Silicon la GPU può usare circa il 70% della memoria unificata (75% da 36 GB in su), cioè il limite che macOS imposta di default. Più GPU dello stesso produttore vengono sommate.
- **Adattamento**: "Tutto sulla GPU" se sta nella VRAM utilizzabile, "Diviso GPU+CPU" se bastano VRAM più RAM, "Solo CPU" senza una GPU utilizzabile, altrimenti "Troppo grande".
- **Velocità**: generare un token significa leggere una volta i pesi attivi, quindi i token/s sono circa la banda di memoria divisa per i byte letti per token. La banda della GPU viene da una tabella di schede comuni (altrimenti un valore predefinito per produttore), per la RAM della CPU si considerano circa 50 GB/s. I modelli Mixture-of-Experts (MoE) leggono solo gli esperti attivi (3B su 35B per `qwen3.6:35b-a3b`), ed è per questo che restano utilizzabili su CPU o divisi tra GPU e RAM, mentre un modello denso da 27B si trascina. Sono stime per confrontare i modelli, non benchmark.
- **Ordinamento**: prima i modelli che ci stanno, poi quelli con abbastanza spazio su disco, poi quelli che raggiungono la velocità obiettivo (15 token/s di default, `--speed N` per cambiarla, 0 per guardare solo la qualità), poi per qualità. Sulle CPU senza AVX2, le architetture ibride (Qwen 3.5) contano come due volte più lente, come misurato. Senza filtri, la scelta principale è un modello di chat generico.
- **num_ctx**: la dimensione standard più grande (4K, 8K, 16K, 32K...) che sta ancora nella memoria rimasta, con un tetto di 32K su GPU, 16K se diviso e 8K su CPU, e mai oltre il massimo del modello.
- **num_gpu**: quando un modello è diviso, il numero di layer che stanno in VRAM dopo la cache KV e i buffer di calcolo. Quando sta tutto, la scelta è lasciata a Ollama.

Il modello ottimizzato viene creato tramite `POST /api/create`:

```text
FROM gpt-oss:latest
PARAMETER num_ctx 16384
PARAMETER num_gpu 16
```

## Catalogo dei modelli

Ultimo aggiornamento: **2026-12-08**. Le dimensioni sono i download predefiniti (Q4) indicati su [ollama.com/library](https://ollama.com/library). I dati si trovano in [`local_ai_setup/catalog.json`](local_ai_setup/catalog.json).

| Modello | Tag Ollama | Download | Contesto | Tipo | Usi |
|---|---|---|---|---|---|
| Qwen 3.8 27B | `qwen3.8:latest` | 18 GB | 256K | densa | chat, codice, ragionamento, visione |
| Qwen 3.6 27B | `qwen3.6:27b` | 18 GB | 256K | densa | chat, codice, ragionamento, visione |
| Qwen 3.6 27B Coding | `qwen3.6:27b-coding` | 18 GB | 256K | densa | codice |
| Qwen 3.6 35B-A3B | `qwen3.6:35b-a3b` | 23 GB | 256K | MoE, 3B attivi | chat, codice, ragionamento, visione |
| Qwen 3.6 35B-A3B Coding | `qwen3.6:35b-a3b-coding` | 23 GB | 256K | MoE, 3B attivi | codice |
| Qwen 3.5 0.8B | `qwen3.5:0.8b` | 1,2 GB | 256K | densa | chat, visione, piccolo |
| Qwen 3.5 2B | `qwen3.5:2b` | 2,7 GB | 256K | densa | chat, visione, piccolo |
| Qwen 3.5 4B | `qwen3.5:4b` | 3,3 GB | 256K | densa | chat, ragionamento, visione, piccolo |
| Qwen 3.5 9B | `qwen3.5:latest` | 6,6 GB | 256K | densa | chat, codice, ragionamento, visione |
| Qwen 3.5 27B | `qwen3.5:27b` | 17 GB | 256K | densa | chat, codice, ragionamento, visione |
| Qwen 3.5 35B-A3B | `qwen3.5:35b-a3b` | 22 GB | 256K | MoE, 3B attivi | chat, ragionamento, visione |
| Qwen 3.5 122B-A10B | `qwen3.5:122b-a10b` | 81 GB | 256K | MoE, 10B attivi | chat, codice, ragionamento, visione |
| Gemma 4 E2B | `gemma4:e2b` | 4,6 GB | 128K | densa | chat, visione, piccolo |
| Gemma 4 E4B | `gemma4:latest` | 6,6 GB | 128K | densa | chat, visione |
| Gemma 4 12B | `gemma4:12b` | 7,7 GB | 256K | densa | chat, ragionamento, visione |
| Gemma 4 26B-A4B | `gemma4:26b-a4b` | 16 GB | 256K | MoE, 3,8B attivi | chat, codice, ragionamento, visione |
| Gemma 4 31B | `gemma4:31b` | 19 GB | 256K | densa | chat, codice, ragionamento, visione |
| gpt-oss 20B | `gpt-oss:latest` | 14 GB | 128K | MoE, 3,6B attivi | chat, codice, ragionamento |
| gpt-oss 120B | `gpt-oss:120b` | 65 GB | 128K | MoE, 5,1B attivi | chat, codice, ragionamento |
| Qwen 3 8B | `qwen3:8b` | 5,2 GB | 40K | densa | chat, codice, ragionamento |
| Qwen 3 1.7B | `qwen3:1.7b` | 1,4 GB | 40K | densa | chat, ragionamento, piccolo |
| Qwen 3 0.6B | `qwen3:0.6b` | 0,5 GB | 40K | densa | chat, piccolo |
| Qwen3 4B | `qwen3:4b` | 2,5 GB | 256K | densa | chat, ragionamento, piccolo |
| Qwen3 30B-A3B | `qwen3:30b-a3b` | 19 GB | 256K | MoE, 3,3B attivi | chat, ragionamento |
| Qwen3-Coder 30B-A3B | `qwen3-coder:latest` | 19 GB | 256K | MoE, 3,3B attivi | codice |
| DeepSeek-R1 7B | `deepseek-r1:7b` | 4,7 GB | 128K | densa | ragionamento |
| DeepSeek-R1 14B | `deepseek-r1:14b` | 9 GB | 128K | densa | ragionamento |
| Phi-4 mini 3.8B | `phi4-mini:latest` | 2,5 GB | 128K | densa | chat, ragionamento, piccolo |
| LFM3 1.7B | `lfm3:latest` | 1,1 GB | 256K | densa | chat, piccolo |
| Llama 3.2 3B | `llama3.2:latest` | 2 GB | 128K | densa | chat, piccolo |
| Llama 3.2 1B | `llama3.2:1b` | 1,3 GB | 128K | densa | chat, piccolo |
| Gemma 3 1B | `gemma3:1b` | 0,8 GB | 32K | densa | chat, piccolo |
| Gemma 3 270M | `gemma3:270m` | 0,3 GB | 32K | densa | chat, piccolo |
| Qwen3 Embedding 0.6B | `qwen3-embedding:0.6b` | 0,6 GB | 32K | densa | embedding |
| nomic-embed-text | `nomic-embed-text:latest` | 0,3 GB | 2K | densa | embedding |

## FAQ

**Non hai abbastanza VRAM per il modello che vuoi?**
Sceglilo lo stesso se compare "Diviso GPU+CPU": Ollama tiene sulla GPU tutti i layer che ci stanno (`num_gpu`) ed esegue il resto dalla RAM. Funziona, solo più lentamente. I modelli Mixture-of-Experts (indicati con MoE) lo gestiscono molto meglio dei modelli densi della stessa dimensione, quindi un MoE da 35B diviso tra una GPU da 12 GB e la RAM è spesso più veloce di un denso da 27B nella stessa situazione.

**Nessuna GPU?**
Va bene lo stesso. I modelli piccoli (2-4B) rispondono a velocità di lettura su una CPU recente, e con 32 GB di RAM o più i modelli MoE (`qwen3.6:35b-a3b`, `gpt-oss:latest`, `gemma4:26b-a4b`) sono buone scelte. Le CPU senza AVX2 sono molto più lente e vengono segnalate.

**La mia GPU AMD o Intel è supportata?**
Le schede AMD usano ROCm su Linux e Vulkan altrove; Intel Arc usa il backend Vulkan di Ollama. Il rilevamento funziona per entrambe; l'uso effettivo della GPU dipende dalla tua versione di Ollama e dai driver.

**Mac con Apple Silicon?**
Ollama usa Metal e la memoria unificata. Lo strumento considera utilizzabile dalla GPU circa il 70-75% della RAM. I modelli più grandi vengono indicati come divisi o troppo grandi.

**Installa qualcosa senza chiedere?**
No. Prima di installare Ollama chiede sempre. Su Linux esegue lo script ufficiale (`curl -fsSL https://ollama.com/install.sh | sh`), che chiede la password di sudo nel terminale. Su macOS e Windows scarica l'installer ufficiale da ollama.com e lo apre; lo completi tu. I modelli vengono scaricati solo quando premi Install.

**Viene inviato qualcosa da qualche parte?**
Nessuna telemetria. L'interfaccia web ascolta solo su 127.0.0.1, rifiuta le richieste con un altro header Host e richiede per ogni azione un token generato a ogni avvio. I download arrivano da ollama.com tramite Ollama stesso.

**Ollama gira su un'altra porta o un'altra macchina?**
Imposta `OLLAMA_HOST` come faresti per Ollama, per esempio `OLLAMA_HOST=127.0.0.1:11435 python3 local_ai_setup.py`.

**I numeri non tornano per la mia macchina.**
Esegui `python3 local_ai_setup.py --detect` e apri una issue con l'output e quello che ti aspettavi.

## Sviluppo

```bash
python3 -m unittest            # 80+ tests, standard library only
```

I test coprono il parsing degli output di `nvidia-smi`, `rocm-smi`, `system_profiler`, PowerShell e registro (fixture in `tests/fixtures`), l'ordinamento per diverse macchine (portatile da 8 GB senza GPU, 16 GB + RTX 3060, 32 GB + RTX 4090, M3 Pro 18 GB, 64 GB solo CPU), `num_ctx` / `num_gpu` e il server web da cima a fondo contro un Ollama finto (`tests/fake_ollama.py`).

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

## Contribuire

Il catalogo cambia ogni poche settimane, e le pull request che lo tengono aggiornato sono il contributo più utile.

1. Modifica `local_ai_setup/catalog.json`: tag, dimensione del download dalla pagina dei tag su ollama.com, `usage_gb` se la pagina indica un intervallo di memoria, parametri (`params_b`, `active_b`, `moe`), numero di layer, contesto massimo, usi e una nota di una riga nelle 7 lingue (en, fr, de, es, it, pt, ru; l'inglese è obbligatorio).
2. Aggiorna `last_updated`.
3. Esegui `python3 -m unittest` (il catalogo viene validato dai test).

Le segnalazioni di bug con l'output di `--detect` sono benvenute, soprattutto per GPU che non abbiamo potuto testare. Traduzioni: copia il blocco `en` in `local_ai_setup/static/i18n.js`.

## Licenza

MIT, vedi [LICENSE](LICENSE). Copyright ACLClouds.

## Farlo girare 24/7 su un server

Un desktop è perfetto per provare i modelli. Se ti serve un modello che risponda a tutte le ore per un team, un bot o un'app, puoi far girare la stessa configurazione di Ollama su un server. I [VPS per LLM di ACLClouds](https://aclclouds.com/it/vps/llm?utm_source=github&utm_campaign=local-ai-setup) sono dimensionati per questo.
