# local-ai-setup

Descubra que LLM local o seu computador consegue mesmo correr e instale-o com um clique.

O `local-ai-setup` deteta a CPU, a RAM, a GPU e a VRAM, ordena um catálogo de modelos abertos atuais consoante se adaptam à sua máquina, instala o [Ollama](https://ollama.com) se for preciso, descarrega o modelo que escolher e configura-o (tamanho do contexto, camadas na GPU) para a memória que tem. Um pequeno chat incluído permite confirmar que funciona.

- Windows, macOS e Linux. NVIDIA, AMD, Intel Arc e Apple Silicon.
- Apenas Python 3.9+ e a sua biblioteca padrão. Nada para instalar com `pip install`.
- Interface web em `127.0.0.1` e modo de linha de comandos.
- Sem telemetria, sem conta. Fala com o seu Ollama local e com ollama.com para as transferências, e com mais nada.

[English](README.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Italiano](README.it.md) · [Português](README.pt.md) · [Русский](README.ru.md)

![Interface web do local-ai-setup: resumo do hardware, estado do Ollama e modelos ordenados](docs/screenshot.png)

## Início rápido

Precisa do Python 3.9 ou mais recente. Se o Ollama não estiver instalado, é instalado por si (depois de confirmar).

**Linux e macOS**

```bash
curl -L https://github.com/ACLClouds/local-ai-setup/archive/refs/heads/main.tar.gz | tar xz && python3 local-ai-setup-main/local_ai_setup.py
```

**Windows (PowerShell)**

```powershell
irm https://github.com/ACLClouds/local-ai-setup/archive/refs/heads/main.zip -OutFile las.zip; Expand-Archive las.zip . -Force; py local-ai-setup-main\local_ai_setup.py
```

Não tem Python no Windows? `winget install Python.Python.3.12` e abra um terminal novo. No macOS, o `python3` vem com as ferramentas de linha de comandos do Xcode (`xcode-select --install`) ou com o Homebrew.

**Com git**

```bash
git clone https://github.com/ACLClouds/local-ai-setup.git
cd local-ai-setup
python3 local_ai_setup.py
```

O browser abre em `http://127.0.0.1:7861` (ou na porta livre seguinte, se a 7861 estiver ocupada).

## O que faz a interface web

1. **Esta máquina**: processador, memória, GPU e espaço livre em disco, além do estado do Ollama (não instalado, instalado mas parado, em execução).
2. **Modelos recomendados**: o mais adequado à sua máquina no topo, depois todos os outros que cabem, com filtros para chat, programação, raciocínio, visão, pequenos e rápidos, e embeddings. Cada modelo indica como corre ("Tudo na GPU", "Dividido GPU+CPU", "Só CPU" ou "Demasiado grande"), a memória de que precisa, o tamanho da transferência e uma velocidade aproximada.
3. **Instalar**: um clique descarrega o modelo através da API do Ollama com o progresso em tempo real e depois cria uma cópia afinada chamada `<model>-local:<tag>` com o `num_ctx` certo e, quando o modelo não cabe todo na VRAM, `num_gpu`. O Modelfile equivalente é apresentado.
4. **Testar o modelo**: um chat mínimo em streaming, para saber que funciona antes de o ligar a outras ferramentas.
5. **Próximos passos**: comandos prontos a copiar para o terminal, o Open WebUI, o VS Code (Continue) e a API compatível com OpenAI.

A interface existe em inglês, francês, alemão, espanhol, italiano, português e russo (escolhida a partir do idioma do browser, alterável no menu de idiomas no topo), funciona no telemóvel e segue o tema claro ou escuro do sistema.

## Linha de comandos

```text
python3 local_ai_setup.py                       start the web interface
python3 local_ai_setup.py --detect              print the detected hardware as JSON
python3 local_ai_setup.py --recommend           print the ranked model table
python3 local_ai_setup.py --recommend --use coding
python3 local_ai_setup.py --install qwen3.5:4b --yes
python3 local_ai_setup.py --no-browser --port 8080
```

| Opção | Significado |
|---|---|
| `--detect` | Mostra o relatório de hardware em JSON e termina. |
| `--recommend` | Mostra a tabela ordenada. Acrescente `--json` para uma saída legível por máquinas. |
| `--use` | Filtro: `chat` (predefinido), `coding`, `reasoning`, `vision`, `small`, `embeddings`, `all`. |
| `--install MODEL` | Instala o Ollama se for preciso, descarrega `MODEL` e cria a cópia afinada `-local`. |
| `--yes` | Responde sim às confirmações (instalação do Ollama). |
| `--speed N` | Velocidade-alvo em tokens/s para a escolha (predefinição 15, 0 = a melhor qualidade que caiba). |
| `--max-ctx N` | Limite máximo para `num_ctx`. |
| `--hardware FILE` | Usa um relatório JSON guardado com `--detect` em vez desta máquina: para planear outro PC, ou para testes. |
| `--no-browser`, `--port` | Opções da interface web. |

Exemplo num computador de secretária com uma RTX 4070 (12 GB) e 32 GB de RAM:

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

## Como funciona a deteção

Cada verificação está protegida: uma ferramenta em falta ou uma saída estranha significa "desconhecido", nunca um erro fatal.

| | Linux | macOS | Windows |
|---|---|---|---|
| Modelo de CPU, núcleos | `/proc/cpuinfo`, `lscpu` | `sysctl machdep.cpu.brand_string`, `hw.physicalcpu` | registo `ProcessorNameString`, `Win32_Processor` |
| AVX2 / AVX-512 | flags do cpuinfo | `sysctl machdep.cpu.leaf7_features` | `IsProcessorFeaturePresent` |
| RAM total / livre | `/proc/meminfo` | `sysctl hw.memsize`, `vm_stat` | `GlobalMemoryStatusEx` |
| NVIDIA | `nvidia-smi --query-gpu` | | `nvidia-smi --query-gpu` |
| AMD | `rocm-smi --json`, depois `/sys/class/drm/*/mem_info_vram_total` | `system_profiler SPDisplaysDataType` | `Win32_VideoController` + registo `HardwareInformation.qwMemorySize` (o AdapterRAM fica pelos 4 GB) |
| Intel Arc | `lspci` + VRAM conhecida por modelo | | `Win32_VideoController` + VRAM conhecida por modelo |
| Apple Silicon | | nome do chip via `sysctl`, memória unificada | |
| Disco livre | onde o Ollama guarda os modelos (`OLLAMA_MODELS` ou `~/.ollama/models`) | idem | idem |

As GPUs integradas (Intel UHD/Iris, pequenas reservas das APU AMD) são listadas mas não contam para a inferência.

## Como funciona a recomendação

- **Memória necessária** = pesos do modelo em memória + cache KV para o contexto escolhido + cerca de 10% de sobrecarga do runtime. Quando ollama.com publica o uso de memória de uma tag, esse valor é usado como base.
- **Memória utilizável**: a VRAM menos uma pequena reserva para o ambiente de trabalho; a RAM do sistema menos 20% (pelo menos 2 GB) para o sistema operativo. No Apple Silicon a GPU pode usar cerca de 70% da memória unificada (75% a partir de 36 GB), que é o limite definido pelo macOS por predefinição. Várias GPUs do mesmo fabricante são somadas.
- **Adequação**: "Tudo na GPU" se couber na VRAM utilizável, "Dividido GPU+CPU" se VRAM mais RAM chegarem, "Só CPU" sem GPU utilizável, caso contrário "Demasiado grande".
- **Velocidade**: gerar um token implica ler uma vez os pesos ativos, por isso os tokens/s são aproximadamente a largura de banda da memória dividida pelos bytes lidos por token. A largura de banda da GPU vem de uma tabela de placas comuns (senão, um valor predefinido do fabricante); para a RAM da CPU consideram-se cerca de 50 GB/s. Os modelos Mixture-of-Experts (MoE) só leem os especialistas ativos (3B de 35B no `qwen3.6:35b-a3b`), e é por isso que continuam utilizáveis na CPU ou divididos entre GPU e RAM, enquanto um modelo denso de 27B se arrasta. São estimativas para comparar modelos, não benchmarks.
- **Ordenação**: primeiro os modelos que cabem, depois os que têm espaço suficiente em disco, depois os que atingem a velocidade-alvo (15 tokens/s por predefinição, `--speed N` para a alterar, 0 só para a qualidade), e por fim pela qualidade. Em CPUs sem AVX2, as arquiteturas híbridas (Qwen 3.5) contam como duas vezes mais lentas, como foi medido. Sem filtro, a recomendação principal é um modelo de chat geral.
- **num_ctx**: o maior tamanho padrão (4K, 8K, 16K, 32K...) que ainda cabe na memória que sobra, limitado a 32K na GPU, 16K quando dividido e 8K na CPU, e nunca acima do máximo do modelo.
- **num_gpu**: quando um modelo é dividido, o número de camadas que cabem na VRAM depois da cache KV e dos buffers de cálculo. Quando cabe por inteiro, fica a cargo do Ollama.

O modelo afinado é criado através de `POST /api/create`:

```text
FROM gpt-oss:latest
PARAMETER num_ctx 16384
PARAMETER num_gpu 16
```

## Catálogo de modelos

Última atualização: **2026-12-08**. Os tamanhos são as transferências predefinidas (Q4) indicadas em [ollama.com/library](https://ollama.com/library). Os dados estão em [`local_ai_setup/catalog.json`](local_ai_setup/catalog.json).

| Modelo | Tag do Ollama | Download | Contexto | Tipo | Utilizações |
|---|---|---|---|---|---|
| Qwen 3.8 27B | `qwen3.8:latest` | 18 GB | 256K | densa | chat, código, raciocínio, visão |
| Qwen 3.6 27B | `qwen3.6:27b` | 18 GB | 256K | densa | chat, código, raciocínio, visão |
| Qwen 3.6 27B Coding | `qwen3.6:27b-coding` | 18 GB | 256K | densa | código |
| Qwen 3.6 35B-A3B | `qwen3.6:35b-a3b` | 23 GB | 256K | MoE, 3B ativos | chat, código, raciocínio, visão |
| Qwen 3.6 35B-A3B Coding | `qwen3.6:35b-a3b-coding` | 23 GB | 256K | MoE, 3B ativos | código |
| Qwen 3.5 0.8B | `qwen3.5:0.8b` | 1,2 GB | 256K | densa | chat, visão, pequeno |
| Qwen 3.5 2B | `qwen3.5:2b` | 2,7 GB | 256K | densa | chat, visão, pequeno |
| Qwen 3.5 4B | `qwen3.5:4b` | 3,3 GB | 256K | densa | chat, raciocínio, visão, pequeno |
| Qwen 3.5 9B | `qwen3.5:latest` | 6,6 GB | 256K | densa | chat, código, raciocínio, visão |
| Qwen 3.5 27B | `qwen3.5:27b` | 17 GB | 256K | densa | chat, código, raciocínio, visão |
| Qwen 3.5 35B-A3B | `qwen3.5:35b-a3b` | 22 GB | 256K | MoE, 3B ativos | chat, raciocínio, visão |
| Qwen 3.5 122B-A10B | `qwen3.5:122b-a10b` | 81 GB | 256K | MoE, 10B ativos | chat, código, raciocínio, visão |
| Gemma 4 E2B | `gemma4:e2b` | 4,6 GB | 128K | densa | chat, visão, pequeno |
| Gemma 4 E4B | `gemma4:latest` | 6,6 GB | 128K | densa | chat, visão |
| Gemma 4 12B | `gemma4:12b` | 7,7 GB | 256K | densa | chat, raciocínio, visão |
| Gemma 4 26B-A4B | `gemma4:26b-a4b` | 16 GB | 256K | MoE, 3,8B ativos | chat, código, raciocínio, visão |
| Gemma 4 31B | `gemma4:31b` | 19 GB | 256K | densa | chat, código, raciocínio, visão |
| gpt-oss 20B | `gpt-oss:latest` | 14 GB | 128K | MoE, 3,6B ativos | chat, código, raciocínio |
| gpt-oss 120B | `gpt-oss:120b` | 65 GB | 128K | MoE, 5,1B ativos | chat, código, raciocínio |
| Qwen 3 8B | `qwen3:8b` | 5,2 GB | 40K | densa | chat, código, raciocínio |
| Qwen 3 1.7B | `qwen3:1.7b` | 1,4 GB | 40K | densa | chat, raciocínio, pequeno |
| Qwen 3 0.6B | `qwen3:0.6b` | 0,5 GB | 40K | densa | chat, pequeno |
| Qwen3 4B | `qwen3:4b` | 2,5 GB | 256K | densa | chat, raciocínio, pequeno |
| Qwen3 30B-A3B | `qwen3:30b-a3b` | 19 GB | 256K | MoE, 3,3B ativos | chat, raciocínio |
| Qwen3-Coder 30B-A3B | `qwen3-coder:latest` | 19 GB | 256K | MoE, 3,3B ativos | código |
| DeepSeek-R1 7B | `deepseek-r1:7b` | 4,7 GB | 128K | densa | raciocínio |
| DeepSeek-R1 14B | `deepseek-r1:14b` | 9 GB | 128K | densa | raciocínio |
| Phi-4 mini 3.8B | `phi4-mini:latest` | 2,5 GB | 128K | densa | chat, raciocínio, pequeno |
| LFM3 1.7B | `lfm3:latest` | 1,1 GB | 256K | densa | chat, pequeno |
| Llama 3.2 3B | `llama3.2:latest` | 2 GB | 128K | densa | chat, pequeno |
| Llama 3.2 1B | `llama3.2:1b` | 1,3 GB | 128K | densa | chat, pequeno |
| Gemma 3 1B | `gemma3:1b` | 0,8 GB | 32K | densa | chat, pequeno |
| Gemma 3 270M | `gemma3:270m` | 0,3 GB | 32K | densa | chat, pequeno |
| Qwen3 Embedding 0.6B | `qwen3-embedding:0.6b` | 0,6 GB | 32K | densa | embeddings |
| nomic-embed-text | `nomic-embed-text:latest` | 0,3 GB | 2K | densa | embeddings |

## Perguntas frequentes

**Não tem VRAM suficiente para o modelo que quer?**
Escolha-o na mesma se aparecer "Dividido GPU+CPU": o Ollama mantém na GPU tantas camadas quantas couberem (`num_gpu`) e corre o resto a partir da RAM. Funciona, só que mais devagar. Os modelos Mixture-of-Experts (marcados como MoE) lidam com isto muito melhor do que os modelos densos do mesmo tamanho, por isso um MoE de 35B dividido entre uma GPU de 12 GB e a RAM é muitas vezes mais rápido do que um denso de 27B na mesma situação.

**Nenhuma GPU?**
Não há problema. Os modelos pequenos (2-4B) respondem à velocidade de leitura numa CPU recente, e com 32 GB de RAM ou mais os modelos MoE (`qwen3.6:35b-a3b`, `gpt-oss:latest`, `gemma4:26b-a4b`) são boas escolhas. As CPUs sem AVX2 são muito mais lentas e são assinaladas.

**A minha GPU AMD ou Intel é suportada?**
As placas AMD usam ROCm no Linux e Vulkan nos outros sistemas; a Intel Arc usa o backend Vulkan do Ollama. A deteção funciona para ambas; o uso efetivo da GPU depende da sua versão do Ollama e dos drivers.

**Mac com Apple Silicon?**
O Ollama usa Metal e a memória unificada. A ferramenta conta cerca de 70-75% da sua RAM como utilizável pela GPU. Os modelos maiores do que isso são marcados como divididos ou demasiado grandes.

**Instala alguma coisa sem perguntar?**
Não. Antes de instalar o Ollama pergunta sempre. No Linux corre o script oficial (`curl -fsSL https://ollama.com/install.sh | sh`), que pede a sua palavra-passe de sudo no terminal. No macOS e no Windows descarrega o instalador oficial de ollama.com e abre-o; é você que o conclui. Os modelos só são descarregados quando carrega em Install.

**É enviado algo para algum lado?**
Sem telemetria. A interface web escuta apenas em 127.0.0.1, recusa pedidos com outro cabeçalho Host e exige para cada ação um token gerado em cada execução. As transferências vêm de ollama.com através do próprio Ollama.

**O Ollama corre noutra porta ou noutra máquina?**
Defina `OLLAMA_HOST` como faria para o Ollama, por exemplo `OLLAMA_HOST=127.0.0.1:11435 python3 local_ai_setup.py`.

**Os números não batem certo com a minha máquina.**
Execute `python3 local_ai_setup.py --detect` e abra uma issue com a saída e o que esperava.

## Desenvolvimento

```bash
python3 -m unittest            # 80+ tests, standard library only
```

Os testes cobrem a análise das saídas de `nvidia-smi`, `rocm-smi`, `system_profiler`, PowerShell e registo (fixtures em `tests/fixtures`), a ordenação para várias máquinas (portátil de 8 GB sem GPU, 16 GB + RTX 3060, 32 GB + RTX 4090, M3 Pro 18 GB, 64 GB só CPU), `num_ctx` / `num_gpu` e o servidor web de ponta a ponta contra um Ollama simulado (`tests/fake_ollama.py`).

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

O catálogo muda de poucas em poucas semanas, e os pull requests que o mantêm atualizado são a contribuição mais útil.

1. Edite `local_ai_setup/catalog.json`: tag, tamanho da transferência na página de tags de ollama.com, `usage_gb` se a página indicar um intervalo de memória, parâmetros (`params_b`, `active_b`, `moe`), número de camadas, contexto máximo, utilizações e uma nota de uma linha nos 7 idiomas (en, fr, de, es, it, pt, ru; o inglês é obrigatório).
2. Atualize `last_updated`.
3. Execute `python3 -m unittest` (o catálogo é validado pelos testes).

Relatórios de erros com a saída de `--detect` são bem-vindos, sobretudo para GPUs que não conseguimos testar. Traduções: copie o bloco `en` em `local_ai_setup/static/i18n.js`.

## Licença

MIT, ver [LICENSE](LICENSE). Copyright ACLClouds.

## Pô-lo a correr 24/7 num servidor

Um computador de secretária é ótimo para experimentar modelos. Se quiser um modelo que responda a qualquer hora para uma equipa, um bot ou uma aplicação, pode correr a mesma configuração do Ollama num servidor. Os [VPS para LLM da ACLClouds](https://aclclouds.com/pt/vps/llm?utm_source=github&utm_campaign=local-ai-setup) são dimensionados para isso.
