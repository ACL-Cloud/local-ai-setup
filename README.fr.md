# local-ai-setup

Découvrez quel LLM local votre ordinateur peut vraiment faire tourner, puis installez-le en un clic.

`local-ai-setup` détecte le processeur, la RAM, le GPU et sa VRAM, classe un catalogue de modèles ouverts récents selon ce que la machine peut faire tourner, installe [Ollama](https://ollama.com) si besoin, télécharge le modèle choisi et le règle (taille de contexte, couches sur le GPU) pour la mémoire disponible. Un petit chat intégré permet de vérifier que tout marche.

- Windows, macOS et Linux. NVIDIA, AMD, Intel Arc et Apple Silicon.
- Python 3.9+ et sa bibliothèque standard uniquement. Rien à installer avec `pip`.
- Interface web sur `127.0.0.1` et mode ligne de commande.
- Aucune télémétrie, aucun compte. L'outil parle à votre Ollama local et à ollama.com pour les téléchargements, rien d'autre.

![Interface web de local-ai-setup : matériel détecté, état d'Ollama et modèles classés](docs/screenshot.png)

[English](README.md) · [Français](README.fr.md) · [Deutsch](README.de.md) · [Español](README.es.md) · [Italiano](README.it.md) · [Português](README.pt.md) · [Русский](README.ru.md)

## Démarrage rapide

Il faut Python 3.9 ou plus récent. Ollama est installé pour vous s'il manque (après confirmation).

**Linux et macOS**

```bash
curl -L https://github.com/ACLClouds/local-ai-setup/archive/refs/heads/main.tar.gz | tar xz && python3 local-ai-setup-main/local_ai_setup.py
```

**Windows (PowerShell)**

```powershell
irm https://github.com/ACLClouds/local-ai-setup/archive/refs/heads/main.zip -OutFile las.zip; Expand-Archive las.zip . -Force; py local-ai-setup-main\local_ai_setup.py
```

Pas de Python sous Windows ? `winget install Python.Python.3.12`, puis ouvrez un nouveau terminal. Sous macOS, `python3` est fourni avec les outils en ligne de commande Xcode (`xcode-select --install`) ou Homebrew.

**Avec git**

```bash
git clone https://github.com/ACLClouds/local-ai-setup.git
cd local-ai-setup
python3 local_ai_setup.py
```

Le navigateur s'ouvre sur `http://127.0.0.1:7861` (ou le port libre suivant si 7861 est pris).

## Ce que fait l'interface web

1. **Cette machine** : processeur, mémoire, GPU et espace disque libre, plus l'état d'Ollama (non installé, installé mais arrêté, démarré).
2. **Modèles recommandés** : le plus adapté en tête, puis tous les autres modèles qui tiennent, avec des filtres discussion, code, raisonnement, vision, petits et rapides, embeddings. Chaque modèle indique comment il tourne (« Entièrement sur GPU », « Partagé GPU+CPU », « CPU seul » ou « Trop gros »), la mémoire nécessaire, la taille du téléchargement et une vitesse approximative.
3. **Installation** : un clic télécharge le modèle via l'API d'Ollama avec la progression en direct, puis crée une copie réglée nommée `<modèle>-local:<tag>` avec le bon `num_ctx` et, si le modèle ne tient pas entièrement en VRAM, `num_gpu`. Le Modelfile équivalent est affiché.
4. **Tester le modèle** : un chat minimal en streaming, pour vérifier que ça marche avant de le brancher ailleurs.
5. **Et ensuite** : commandes prêtes à copier pour le terminal, Open WebUI, VS Code (Continue) et l'API compatible OpenAI.

L'interface existe en anglais, français, allemand, espagnol, italien, portugais et russe (choisie selon la langue du navigateur, modifiable avec le menu des langues en haut), marche sur mobile et suit le thème clair ou sombre du système.

## Ligne de commande

```text
python3 local_ai_setup.py                       lance l'interface web
python3 local_ai_setup.py --detect              affiche le matériel détecté en JSON
python3 local_ai_setup.py --recommend           affiche le tableau des modèles classés
python3 local_ai_setup.py --recommend --use coding
python3 local_ai_setup.py --install qwen3.5:4b --yes
python3 local_ai_setup.py --no-browser --port 8080
```

| Option | Effet |
|---|---|
| `--detect` | Affiche le rapport matériel en JSON. |
| `--recommend` | Affiche le classement. Ajoutez `--json` pour une sortie exploitable par un programme. |
| `--use` | Filtre : `chat` (défaut), `coding`, `reasoning`, `vision`, `small`, `embeddings`, `all`. |
| `--install MODELE` | Installe Ollama si besoin, télécharge `MODELE` et crée la copie réglée `-local`. |
| `--yes` | Répond oui aux confirmations (installation d'Ollama). |
| `--speed N` | Vitesse visée en tokens/s pour le choix (défaut 15, 0 = la meilleure qualité qui tient). |
| `--max-ctx N` | Plafond pour `num_ctx`. |
| `--hardware FICHIER` | Utilise un rapport JSON enregistré avec `--detect` au lieu de cette machine : préparer un autre PC, ou tester. |
| `--no-browser`, `--port` | Options de l'interface web. |

Exemple sur un PC avec une RTX 4070 (12 Go) et 32 Go de RAM :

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

La ligne de commande est en anglais ; l'interface web est traduite.

## Comment marche la détection

Chaque sonde est protégée : un outil absent ou une sortie inattendue donne « inconnu », jamais un plantage.

| | Linux | macOS | Windows |
|---|---|---|---|
| Modèle de CPU, cœurs | `/proc/cpuinfo`, `lscpu` | `sysctl machdep.cpu.brand_string`, `hw.physicalcpu` | registre `ProcessorNameString`, `Win32_Processor` |
| AVX2 / AVX-512 | flags de cpuinfo | `sysctl machdep.cpu.leaf7_features` | `IsProcessorFeaturePresent` |
| RAM totale / libre | `/proc/meminfo` | `sysctl hw.memsize`, `vm_stat` | `GlobalMemoryStatusEx` |
| NVIDIA | `nvidia-smi --query-gpu` | | `nvidia-smi --query-gpu` |
| AMD | `rocm-smi --json`, puis `/sys/class/drm/*/mem_info_vram_total` | `system_profiler SPDisplaysDataType` | `Win32_VideoController` + registre `HardwareInformation.qwMemorySize` (AdapterRAM plafonne à 4 Go) |
| Intel Arc | `lspci` + VRAM connue par modèle | | `Win32_VideoController` + VRAM connue par modèle |
| Apple Silicon | | nom de la puce via `sysctl`, mémoire unifiée | |
| Disque libre | là où Ollama range les modèles (`OLLAMA_MODELS` ou `~/.ollama/models`) | idem | idem |

Les GPU intégrés (Intel UHD/Iris, petites réserves des APU AMD) sont affichés mais pas comptés pour l'inférence.

## Comment marche la recommandation

- **Mémoire nécessaire** = poids du modèle en mémoire + cache KV pour le contexte choisi + environ 10 % pour le moteur. Quand ollama.com publie la mémoire utilisée par un tag, ce chiffre sert de base.
- **Mémoire utilisable** : la VRAM moins une petite réserve pour le bureau ; la RAM moins 20 % (au moins 2 Go) pour le système. Sur Apple Silicon, le GPU peut utiliser environ 70 % de la mémoire unifiée (75 % à partir de 36 Go), la limite fixée par défaut par macOS. Plusieurs GPU d'un même constructeur s'additionnent.
- **Placement** : « entièrement sur GPU » s'il tient dans la VRAM utilisable, « partagé GPU+CPU » si VRAM + RAM suffisent, « CPU seul » sans GPU utilisable, sinon « trop gros ».
- **Vitesse** : générer un token revient à lire une fois les poids actifs, donc les tokens/s valent à peu près la bande passante mémoire divisée par les octets lus par token. La bande passante des GPU vient d'une table de cartes courantes (valeur par constructeur sinon), la RAM est comptée à environ 50 Go/s. Les modèles Mixture-of-Experts (MoE) ne lisent que leurs experts actifs (3B sur 35B pour `qwen3.6:35b-a3b`) : ils restent utilisables sur CPU ou partagés entre GPU et RAM, là où un modèle dense de 27B rame. Ce sont des estimations pour comparer, pas des benchmarks.
- **Classement** : d'abord les modèles qui tiennent, puis ceux pour lesquels le disque suffit, puis ceux qui atteignent l'objectif de vitesse (15 tokens/s par défaut, `--speed N` pour le changer, 0 pour ne garder que la qualité), puis par qualité. Sur un CPU sans AVX2, les architectures hybrides (Qwen 3.5) sont comptées deux fois plus lentes, comme mesuré. Sans filtre, le premier choix est un modèle de discussion généraliste.
- **num_ctx** : la plus grande taille standard (4K, 8K, 16K, 32K...) qui tient dans la mémoire restante, plafonnée à 32K sur GPU, 16K en partagé et 8K sur CPU, et jamais au-delà du maximum du modèle.
- **num_gpu** : quand le modèle est partagé, le nombre de couches qui tiennent en VRAM après le cache KV et les tampons de calcul. Quand il tient entièrement, Ollama décide.

Le modèle réglé est créé via `POST /api/create` :

```text
FROM gpt-oss:latest
PARAMETER num_ctx 16384
PARAMETER num_gpu 16
```

## Catalogue des modèles

Mis à jour le **2026-12-08**. Les tailles sont celles des téléchargements par défaut (Q4) sur [ollama.com/library](https://ollama.com/library). Les données sont dans [`local_ai_setup/catalog.json`](local_ai_setup/catalog.json).

| Modèle | Tag Ollama | Téléchargement | Contexte | Type | Usages |
|---|---|---|---|---|---|
| Qwen 3.8 27B | `qwen3.8:latest` | 18 Go | 256K | dense | discussion, code, raisonnement, vision |
| Qwen 3.6 27B | `qwen3.6:27b` | 18 Go | 256K | dense | discussion, code, raisonnement, vision |
| Qwen 3.6 27B Coding | `qwen3.6:27b-coding` | 18 Go | 256K | dense | code |
| Qwen 3.6 35B-A3B | `qwen3.6:35b-a3b` | 23 Go | 256K | MoE, 3B actifs | discussion, code, raisonnement, vision |
| Qwen 3.6 35B-A3B Coding | `qwen3.6:35b-a3b-coding` | 23 Go | 256K | MoE, 3B actifs | code |
| Qwen 3.5 0.8B | `qwen3.5:0.8b` | 1,2 Go | 256K | dense | discussion, vision, petit |
| Qwen 3.5 2B | `qwen3.5:2b` | 2,7 Go | 256K | dense | discussion, vision, petit |
| Qwen 3.5 4B | `qwen3.5:4b` | 3,3 Go | 256K | dense | discussion, raisonnement, vision, petit |
| Qwen 3.5 9B | `qwen3.5:latest` | 6,6 Go | 256K | dense | discussion, code, raisonnement, vision |
| Qwen 3.5 27B | `qwen3.5:27b` | 17 Go | 256K | dense | discussion, code, raisonnement, vision |
| Qwen 3.5 35B-A3B | `qwen3.5:35b-a3b` | 22 Go | 256K | MoE, 3B actifs | discussion, raisonnement, vision |
| Qwen 3.5 122B-A10B | `qwen3.5:122b-a10b` | 81 Go | 256K | MoE, 10B actifs | discussion, code, raisonnement, vision |
| Gemma 4 E2B | `gemma4:e2b` | 4,6 Go | 128K | dense | discussion, vision, petit |
| Gemma 4 E4B | `gemma4:latest` | 6,6 Go | 128K | dense | discussion, vision |
| Gemma 4 12B | `gemma4:12b` | 7,7 Go | 256K | dense | discussion, raisonnement, vision |
| Gemma 4 26B-A4B | `gemma4:26b-a4b` | 16 Go | 256K | MoE, 3,8B actifs | discussion, code, raisonnement, vision |
| Gemma 4 31B | `gemma4:31b` | 19 Go | 256K | dense | discussion, code, raisonnement, vision |
| gpt-oss 20B | `gpt-oss:latest` | 14 Go | 128K | MoE, 3,6B actifs | discussion, code, raisonnement |
| gpt-oss 120B | `gpt-oss:120b` | 65 Go | 128K | MoE, 5,1B actifs | discussion, code, raisonnement |
| Qwen 3 8B | `qwen3:8b` | 5,2 Go | 40K | dense | discussion, code, raisonnement |
| Qwen 3 1.7B | `qwen3:1.7b` | 1,4 Go | 40K | dense | discussion, raisonnement, petit |
| Qwen 3 0.6B | `qwen3:0.6b` | 0,5 Go | 40K | dense | discussion, petit |
| Qwen3 4B | `qwen3:4b` | 2,5 Go | 256K | dense | discussion, raisonnement, petit |
| Qwen3 30B-A3B | `qwen3:30b-a3b` | 19 Go | 256K | MoE, 3,3B actifs | discussion, raisonnement |
| Qwen3-Coder 30B-A3B | `qwen3-coder:latest` | 19 Go | 256K | MoE, 3,3B actifs | code |
| DeepSeek-R1 7B | `deepseek-r1:7b` | 4,7 Go | 128K | dense | raisonnement |
| DeepSeek-R1 14B | `deepseek-r1:14b` | 9 Go | 128K | dense | raisonnement |
| Phi-4 mini 3.8B | `phi4-mini:latest` | 2,5 Go | 128K | dense | discussion, raisonnement, petit |
| LFM3 1.7B | `lfm3:latest` | 1,1 Go | 256K | dense | discussion, petit |
| Llama 3.2 3B | `llama3.2:latest` | 2 Go | 128K | dense | discussion, petit |
| Llama 3.2 1B | `llama3.2:1b` | 1,3 Go | 128K | dense | discussion, petit |
| Gemma 3 1B | `gemma3:1b` | 0,8 Go | 32K | dense | discussion, petit |
| Gemma 3 270M | `gemma3:270m` | 0,3 Go | 32K | dense | discussion, petit |
| Qwen3 Embedding 0.6B | `qwen3-embedding:0.6b` | 0,6 Go | 32K | dense | embeddings |
| nomic-embed-text | `nomic-embed-text:latest` | 0,3 Go | 2K | dense | embeddings |

## FAQ

**Pas assez de VRAM pour le modèle voulu ?**
Choisissez-le quand même s'il affiche « Partagé GPU+CPU » : Ollama garde sur le GPU autant de couches que possible (`num_gpu`) et fait tourner le reste depuis la RAM. Ça marche, c'est juste plus lent. Les modèles Mixture-of-Experts (marqués MoE) s'en sortent bien mieux que les modèles denses de même taille : un MoE de 35B partagé entre un GPU de 12 Go et la RAM est souvent plus rapide qu'un 27B dense dans la même situation.

**Aucun GPU ?**
Pas de problème. Les petits modèles (2 à 4B) répondent à vitesse de lecture sur un CPU récent, et avec 32 Go de RAM ou plus, les modèles MoE (`qwen3.6:35b-a3b`, `gpt-oss:latest`, `gemma4:26b-a4b`) sont de bons choix. Les CPU sans AVX2 sont bien plus lents et sont signalés.

**Mon GPU AMD ou Intel est-il pris en charge ?**
Les cartes AMD passent par ROCm sous Linux et Vulkan ailleurs ; Intel Arc utilise le backend Vulkan d'Ollama. La détection marche pour les deux ; l'usage réel du GPU dépend de la version d'Ollama et des pilotes.

**Mac Apple Silicon ?**
Ollama utilise Metal et la mémoire unifiée. L'outil compte environ 70 à 75 % de la RAM comme utilisable par le GPU. Les modèles plus gros sont marqués partagés ou trop gros.

**Installe-t-il quelque chose sans demander ?**
Non. L'installation d'Ollama demande toujours une confirmation. Sous Linux, elle lance le script officiel (`curl -fsSL https://ollama.com/install.sh | sh`), qui demande le mot de passe sudo dans le terminal. Sous macOS et Windows, elle télécharge l'installateur officiel depuis ollama.com et l'ouvre ; vous le suivez vous-même. Les modèles ne sont téléchargés que si vous cliquez sur Installer.

**Des données partent-elles quelque part ?**
Aucune télémétrie. L'interface web n'écoute que sur 127.0.0.1, refuse les requêtes avec un autre en-tête Host et exige un jeton propre à chaque lancement pour toute action. Les téléchargements passent par Ollama vers ollama.com.

**Ollama tourne sur un autre port ou une autre machine ?**
Définissez `OLLAMA_HOST` comme pour Ollama, par exemple `OLLAMA_HOST=127.0.0.1:11435 python3 local_ai_setup.py`.

**Les chiffres semblent faux pour ma machine.**
Lancez `python3 local_ai_setup.py --detect` et ouvrez une issue avec la sortie et ce que vous attendiez.

## Développement

```bash
python3 -m unittest            # plus de 80 tests, bibliothèque standard uniquement
```

Les tests couvrent l'analyse des sorties de `nvidia-smi`, `rocm-smi`, `system_profiler`, PowerShell et du registre (fixtures dans `tests/fixtures`), le classement pour plusieurs machines (portable 8 Go sans GPU, 16 Go + RTX 3060, 32 Go + RTX 4090, M3 Pro 18 Go, 64 Go CPU seul), `num_ctx` / `num_gpu`, et le serveur web de bout en bout face à un faux Ollama (`tests/fake_ollama.py`).

## Contribuer

Le catalogue évolue toutes les quelques semaines : les pull requests qui le tiennent à jour sont la contribution la plus utile.

1. Modifiez `local_ai_setup/catalog.json` : tag, taille de téléchargement depuis la page des tags sur ollama.com, `usage_gb` si la page indique une fourchette de mémoire, paramètres (`params_b`, `active_b`, `moe`), nombre de couches, contexte maximal, usages et une note d'une ligne dans les 7 langues (en, fr, de, es, it, pt, ru ; l'anglais est obligatoire).
2. Mettez à jour `last_updated`.
3. Lancez `python3 -m unittest` (les tests valident le catalogue).

Les rapports de bug avec la sortie de `--detect` sont bienvenus, surtout pour les GPU que nous n'avons pas pu tester. Traductions : copiez le bloc `en` de `local_ai_setup/static/i18n.js`.

## Licence

MIT, voir [LICENSE](LICENSE). Copyright ACLClouds.

## Le faire tourner 24 h/24 sur un serveur

Un PC suffit pour essayer des modèles. Pour un modèle qui répond jour et nuit à une équipe, un bot ou une application, la même installation Ollama tourne sur un serveur. Les [VPS ACLClouds pour LLM](https://aclclouds.com/fr/vps/llm?utm_source=github&utm_campaign=local-ai-setup) sont dimensionnés pour ça.
