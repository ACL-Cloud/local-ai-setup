# local-ai-setup

Descubre qué LLM local puede ejecutar de verdad tu ordenador y luego instálalo con un clic.

`local-ai-setup` detecta tu CPU, RAM, GPU y VRAM, ordena un catálogo de modelos abiertos actuales según lo bien que encajan en tu máquina, instala [Ollama](https://ollama.com) si hace falta, descarga el modelo que elijas y lo configura (tamaño de contexto, capas en GPU) para la memoria que tienes. Un pequeño chat integrado te permite comprobar que funciona.

- Windows, macOS y Linux. NVIDIA, AMD, Intel Arc y Apple Silicon.
- Solo Python 3.9+ y su biblioteca estándar. Nada que instalar con `pip install`.
- Interfaz web en `127.0.0.1` y modo de línea de comandos.
- Sin telemetría ni cuenta. Solo habla con tu Ollama local y con ollama.com para las descargas, con nada más.

[English](README.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Italiano](README.it.md) · [Português](README.pt.md) · [Русский](README.ru.md)

![Interfaz web de local-ai-setup: resumen del hardware, estado de Ollama y modelos ordenados](docs/screenshot.png)

## Inicio rápido

Necesitas Python 3.9 o posterior. Si falta Ollama, se instala por ti (tras confirmarlo).

**Linux y macOS**

```bash
curl -L https://github.com/ACLClouds/local-ai-setup/archive/refs/heads/main.tar.gz | tar xz && python3 local-ai-setup-main/local_ai_setup.py
```

**Windows (PowerShell)**

```powershell
irm https://github.com/ACLClouds/local-ai-setup/archive/refs/heads/main.zip -OutFile las.zip; Expand-Archive las.zip . -Force; py local-ai-setup-main\local_ai_setup.py
```

¿No tienes Python en Windows? `winget install Python.Python.3.12` y abre un terminal nuevo. En macOS, `python3` viene con las herramientas de línea de comandos de Xcode (`xcode-select --install`) o con Homebrew.

**Con git**

```bash
git clone https://github.com/ACLClouds/local-ai-setup.git
cd local-ai-setup
python3 local_ai_setup.py
```

El navegador se abre en `http://127.0.0.1:7861` (o en el siguiente puerto libre si el 7861 está ocupado).

## Qué hace la interfaz web

1. **Este equipo**: procesador, memoria, GPU y espacio libre en disco, además del estado de Ollama (no instalado, instalado pero parado, en marcha).
2. **Modelos recomendados**: el que mejor encaja con tu máquina arriba y luego todos los demás que caben, con filtros para chat, programación, razonamiento, visión, pequeños y rápidos, y embeddings. Cada modelo indica cómo se ejecuta ("Todo en la GPU", "Repartido GPU+CPU", "Solo CPU" o "Demasiado grande"), la memoria que necesita, el tamaño de la descarga y una velocidad aproximada.
3. **Instalar**: un clic descarga el modelo mediante la API de Ollama con el progreso en directo y luego crea una copia ajustada llamada `<model>-local:<tag>` con el `num_ctx` adecuado y, si el modelo no cabe entero en la VRAM, `num_gpu`. Se muestra el Modelfile equivalente.
4. **Probar el modelo**: un chat mínimo en streaming, para saber que funciona antes de conectarlo a otras herramientas.
5. **Siguientes pasos**: comandos listos para copiar para el terminal, Open WebUI, VS Code (Continue) y la API compatible con OpenAI.

La interfaz está en inglés, francés, alemán, español, italiano, portugués y ruso (según el idioma del navegador, se cambia con el menú de idiomas de arriba), funciona en el móvil y sigue el tema claro u oscuro del sistema.

## Línea de comandos

```text
python3 local_ai_setup.py                       start the web interface
python3 local_ai_setup.py --detect              print the detected hardware as JSON
python3 local_ai_setup.py --recommend           print the ranked model table
python3 local_ai_setup.py --recommend --use coding
python3 local_ai_setup.py --install qwen3.5:4b --yes
python3 local_ai_setup.py --no-browser --port 8080
```

| Opción | Significado |
|---|---|
| `--detect` | Muestra el informe de hardware en JSON y sale. |
| `--recommend` | Muestra la tabla ordenada. Añade `--json` para una salida legible por máquinas. |
| `--use` | Filtro: `chat` (por defecto), `coding`, `reasoning`, `vision`, `small`, `embeddings`, `all`. |
| `--install MODEL` | Instala Ollama si hace falta, descarga `MODEL` y crea la copia ajustada `-local`. |
| `--yes` | Responde sí a las confirmaciones (instalación de Ollama). |
| `--speed N` | Velocidad objetivo en tokens/s para la elección (por defecto 15, 0 = la mejor calidad que quepa). |
| `--max-ctx N` | Límite superior de `num_ctx`. |
| `--hardware FILE` | Usa un informe JSON guardado con `--detect` en lugar de esta máquina: para planificar otro PC o para pruebas. |
| `--no-browser`, `--port` | Opciones de la interfaz web. |

Ejemplo en un sobremesa con una RTX 4070 (12 GB) y 32 GB de RAM:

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

## Cómo funciona la detección

Cada comprobación está protegida: una herramienta que falta o una salida rara significa "desconocido", nunca un fallo.

| | Linux | macOS | Windows |
|---|---|---|---|
| Modelo de CPU, núcleos | `/proc/cpuinfo`, `lscpu` | `sysctl machdep.cpu.brand_string`, `hw.physicalcpu` | registro `ProcessorNameString`, `Win32_Processor` |
| AVX2 / AVX-512 | flags de cpuinfo | `sysctl machdep.cpu.leaf7_features` | `IsProcessorFeaturePresent` |
| RAM total / libre | `/proc/meminfo` | `sysctl hw.memsize`, `vm_stat` | `GlobalMemoryStatusEx` |
| NVIDIA | `nvidia-smi --query-gpu` | | `nvidia-smi --query-gpu` |
| AMD | `rocm-smi --json`, luego `/sys/class/drm/*/mem_info_vram_total` | `system_profiler SPDisplaysDataType` | `Win32_VideoController` + registro `HardwareInformation.qwMemorySize` (AdapterRAM se queda en 4 GB) |
| Intel Arc | `lspci` + VRAM conocida por modelo | | `Win32_VideoController` + VRAM conocida por modelo |
| Apple Silicon | | nombre del chip vía `sysctl`, memoria unificada | |
| Disco libre | donde Ollama guarda los modelos (`OLLAMA_MODELS` o `~/.ollama/models`) | igual | igual |

Las GPU integradas (Intel UHD/Iris, pequeñas reservas de las APU de AMD) se muestran pero no cuentan para la inferencia.

## Cómo funciona la recomendación

- **Memoria necesaria** = pesos del modelo en memoria + caché KV para el contexto elegido + aproximadamente un 10 % de sobrecarga del runtime. Cuando ollama.com publica el uso de memoria de un tag, se toma ese valor como base.
- **Memoria utilizable**: la VRAM menos una pequeña reserva para el escritorio; la RAM del sistema menos un 20 % (al menos 2 GB) para el sistema operativo. En Apple Silicon la GPU puede usar alrededor del 70 % de la memoria unificada (75 % a partir de 36 GB), que es el límite que fija macOS por defecto. Varias GPU del mismo fabricante se suman.
- **Encaje**: "Todo en la GPU" si cabe en la VRAM utilizable, "Repartido GPU+CPU" si basta con VRAM más RAM, "Solo CPU" si no hay GPU utilizable, y si no, "Demasiado grande".
- **Velocidad**: generar un token implica leer una vez los pesos activos, así que los tokens/s son aproximadamente el ancho de banda de memoria dividido entre los bytes leídos por token. El ancho de banda de la GPU sale de una tabla de tarjetas habituales (si no, un valor por defecto del fabricante); para la RAM de la CPU se toman unos 50 GB/s. Los modelos Mixture-of-Experts (MoE) solo leen sus expertos activos (3B de 35B en `qwen3.6:35b-a3b`), por eso siguen siendo usables en CPU o repartidos entre GPU y RAM, mientras que un modelo denso de 27B se arrastra. Son estimaciones para comparar modelos, no benchmarks.
- **Orden**: primero los modelos que caben, luego los que tienen espacio suficiente en disco, luego los que alcanzan la velocidad objetivo (15 tokens/s por defecto, `--speed N` para cambiarla, 0 para mirar solo la calidad) y por último por calidad. En CPU sin AVX2, las arquitecturas híbridas (Qwen 3.5) cuentan como el doble de lentas, según lo medido. Sin filtro, la recomendación principal es un modelo de chat general.
- **num_ctx**: el mayor tamaño estándar (4K, 8K, 16K, 32K...) que aún cabe en la memoria restante, con un máximo de 32K en GPU, 16K si se reparte y 8K en CPU, y nunca por encima del máximo del modelo.
- **num_gpu**: cuando un modelo se reparte, el número de capas que caben en la VRAM después de la caché KV y los búferes de cálculo. Si cabe entero, se deja en manos de Ollama.

El modelo ajustado se crea con `POST /api/create`:

```text
FROM gpt-oss:latest
PARAMETER num_ctx 16384
PARAMETER num_gpu 16
```

## Catálogo de modelos

Última actualización: **2026-12-08**. Los tamaños son las descargas por defecto (Q4) que figuran en [ollama.com/library](https://ollama.com/library). Los datos están en [`local_ai_setup/catalog.json`](local_ai_setup/catalog.json).

| Modelo | Tag de Ollama | Descarga | Contexto | Tipo | Usos |
|---|---|---|---|---|---|
| Qwen 3.8 27B | `qwen3.8:latest` | 18 GB | 256K | densa | chat, código, razonamiento, visión |
| Qwen 3.6 27B | `qwen3.6:27b` | 18 GB | 256K | densa | chat, código, razonamiento, visión |
| Qwen 3.6 27B Coding | `qwen3.6:27b-coding` | 18 GB | 256K | densa | código |
| Qwen 3.6 35B-A3B | `qwen3.6:35b-a3b` | 23 GB | 256K | MoE, 3B activos | chat, código, razonamiento, visión |
| Qwen 3.6 35B-A3B Coding | `qwen3.6:35b-a3b-coding` | 23 GB | 256K | MoE, 3B activos | código |
| Qwen 3.5 0.8B | `qwen3.5:0.8b` | 1,2 GB | 256K | densa | chat, visión, pequeño |
| Qwen 3.5 2B | `qwen3.5:2b` | 2,7 GB | 256K | densa | chat, visión, pequeño |
| Qwen 3.5 4B | `qwen3.5:4b` | 3,3 GB | 256K | densa | chat, razonamiento, visión, pequeño |
| Qwen 3.5 9B | `qwen3.5:latest` | 6,6 GB | 256K | densa | chat, código, razonamiento, visión |
| Qwen 3.5 27B | `qwen3.5:27b` | 17 GB | 256K | densa | chat, código, razonamiento, visión |
| Qwen 3.5 35B-A3B | `qwen3.5:35b-a3b` | 22 GB | 256K | MoE, 3B activos | chat, razonamiento, visión |
| Qwen 3.5 122B-A10B | `qwen3.5:122b-a10b` | 81 GB | 256K | MoE, 10B activos | chat, código, razonamiento, visión |
| Gemma 4 E2B | `gemma4:e2b` | 4,6 GB | 128K | densa | chat, visión, pequeño |
| Gemma 4 E4B | `gemma4:latest` | 6,6 GB | 128K | densa | chat, visión |
| Gemma 4 12B | `gemma4:12b` | 7,7 GB | 256K | densa | chat, razonamiento, visión |
| Gemma 4 26B-A4B | `gemma4:26b-a4b` | 16 GB | 256K | MoE, 3,8B activos | chat, código, razonamiento, visión |
| Gemma 4 31B | `gemma4:31b` | 19 GB | 256K | densa | chat, código, razonamiento, visión |
| gpt-oss 20B | `gpt-oss:latest` | 14 GB | 128K | MoE, 3,6B activos | chat, código, razonamiento |
| gpt-oss 120B | `gpt-oss:120b` | 65 GB | 128K | MoE, 5,1B activos | chat, código, razonamiento |
| Qwen 3 8B | `qwen3:8b` | 5,2 GB | 40K | densa | chat, código, razonamiento |
| Qwen 3 1.7B | `qwen3:1.7b` | 1,4 GB | 40K | densa | chat, razonamiento, pequeño |
| Qwen 3 0.6B | `qwen3:0.6b` | 0,5 GB | 40K | densa | chat, pequeño |
| Qwen3 4B | `qwen3:4b` | 2,5 GB | 256K | densa | chat, razonamiento, pequeño |
| Qwen3 30B-A3B | `qwen3:30b-a3b` | 19 GB | 256K | MoE, 3,3B activos | chat, razonamiento |
| Qwen3-Coder 30B-A3B | `qwen3-coder:latest` | 19 GB | 256K | MoE, 3,3B activos | código |
| DeepSeek-R1 7B | `deepseek-r1:7b` | 4,7 GB | 128K | densa | razonamiento |
| DeepSeek-R1 14B | `deepseek-r1:14b` | 9 GB | 128K | densa | razonamiento |
| Phi-4 mini 3.8B | `phi4-mini:latest` | 2,5 GB | 128K | densa | chat, razonamiento, pequeño |
| LFM3 1.7B | `lfm3:latest` | 1,1 GB | 256K | densa | chat, pequeño |
| Llama 3.2 3B | `llama3.2:latest` | 2 GB | 128K | densa | chat, pequeño |
| Llama 3.2 1B | `llama3.2:1b` | 1,3 GB | 128K | densa | chat, pequeño |
| Gemma 3 1B | `gemma3:1b` | 0,8 GB | 32K | densa | chat, pequeño |
| Gemma 3 270M | `gemma3:270m` | 0,3 GB | 32K | densa | chat, pequeño |
| Qwen3 Embedding 0.6B | `qwen3-embedding:0.6b` | 0,6 GB | 32K | densa | embeddings |
| nomic-embed-text | `nomic-embed-text:latest` | 0,3 GB | 2K | densa | embeddings |

## Preguntas frecuentes

**¿No hay VRAM suficiente para el modelo que quiero?**
Elígelo igualmente si aparece "Repartido GPU+CPU": Ollama deja en la GPU tantas capas como quepan (`num_gpu`) y ejecuta el resto desde la RAM. Funciona, solo que más despacio. Los modelos Mixture-of-Experts (marcados como MoE) lo llevan mucho mejor que los modelos densos del mismo tamaño, así que un MoE de 35B repartido entre una GPU de 12 GB y la RAM suele ir más rápido que un denso de 27B en la misma situación.

**¿Sin GPU?**
No pasa nada. Los modelos pequeños (2-4B) responden a velocidad de lectura en una CPU reciente, y con 32 GB de RAM o más los modelos MoE (`qwen3.6:35b-a3b`, `gpt-oss:latest`, `gemma4:26b-a4b`) son buenas opciones. Las CPU sin AVX2 son mucho más lentas y se señalan.

**¿Es compatible mi GPU AMD o Intel?**
Las tarjetas AMD usan ROCm en Linux y Vulkan en el resto; Intel Arc usa el backend Vulkan de Ollama. La detección funciona en ambos casos; el uso real de la GPU depende de tu versión de Ollama y de los drivers.

**¿Mac con Apple Silicon?**
Ollama usa Metal y la memoria unificada. La herramienta cuenta alrededor del 70-75 % de tu RAM como utilizable por la GPU. Los modelos más grandes se marcan como repartidos o demasiado grandes.

**¿Instala algo sin preguntar?**
No. Antes de instalar Ollama siempre pregunta. En Linux ejecuta el script oficial (`curl -fsSL https://ollama.com/install.sh | sh`), que te pide la contraseña de sudo en el terminal. En macOS y Windows descarga el instalador oficial de ollama.com y lo abre; tú lo completas. Los modelos solo se descargan cuando pulsas Install.

**¿Se envía algo a algún sitio?**
Sin telemetría. La interfaz web escucha solo en 127.0.0.1, rechaza las peticiones con otra cabecera Host y exige para cada acción un token que cambia en cada ejecución. Las descargas vienen de ollama.com a través del propio Ollama.

**¿Ollama funciona en otro puerto o en otra máquina?**
Define `OLLAMA_HOST` como lo harías para Ollama, por ejemplo `OLLAMA_HOST=127.0.0.1:11435 python3 local_ai_setup.py`.

**Las cifras no cuadran con mi máquina.**
Ejecuta `python3 local_ai_setup.py --detect` y abre una issue con la salida y lo que esperabas.

## Desarrollo

```bash
python3 -m unittest            # 80+ tests, standard library only
```

Las pruebas cubren el análisis de las salidas de `nvidia-smi`, `rocm-smi`, `system_profiler`, PowerShell y el registro (fixtures en `tests/fixtures`), el orden para varias máquinas (portátil de 8 GB sin GPU, 16 GB + RTX 3060, 32 GB + RTX 4090, M3 Pro 18 GB, 64 GB solo CPU), `num_ctx` / `num_gpu` y el servidor web de principio a fin contra un Ollama simulado (`tests/fake_ollama.py`).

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

## Contribuir

El catálogo cambia cada pocas semanas, y las pull requests que lo mantienen al día son la contribución más útil.

1. Edita `local_ai_setup/catalog.json`: tag, tamaño de descarga de la página de tags de ollama.com, `usage_gb` si la página indica un rango de memoria, parámetros (`params_b`, `active_b`, `moe`), número de capas, contexto máximo, usos y una nota de una línea en los 7 idiomas (en, fr, de, es, it, pt, ru; el inglés es obligatorio).
2. Actualiza `last_updated`.
3. Ejecuta `python3 -m unittest` (las pruebas validan el catálogo).

Los informes de errores con la salida de `--detect` son bienvenidos, sobre todo para GPU que no hemos podido probar. Traducciones: copia el bloque `en` de `local_ai_setup/static/i18n.js`.

## Licencia

MIT, ver [LICENSE](LICENSE). Copyright ACLClouds.

## Ejecútalo 24/7 en un servidor

Un ordenador de sobremesa es ideal para probar modelos. Si quieres un modelo que responda a todas horas para un equipo, un bot o una aplicación, puedes ejecutar la misma configuración de Ollama en un servidor. Los [VPS para LLM de ACLClouds](https://aclclouds.com/es/vps/llm?utm_source=github&utm_campaign=local-ai-setup) están pensados para esto.
