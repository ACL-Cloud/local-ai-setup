/* UI strings. To add a language, copy the "en" block and translate the values. */
(function () {
  "use strict";

  var STRINGS = {
    en: {
      "skip": "Skip to content",
      "nav": "Sections",
      "nav.machine": "Machine",
      "nav.models": "Models",
      "nav.chat": "Test",
      "nav.next": "Next steps",
      "title": "Run a local AI model that fits this computer",
      "lead": "Detects your CPU, memory and GPU, ranks models by how well they fit, then installs the one you pick with Ollama. Everything stays on this machine.",
      "loading": "Loading…",
      "unknown": "unknown",
      "gb": "GB",
      "copy": "Copy",
      "copied": "Copied",
      "cancel": "Cancel",
      "continue": "Continue",
      "error": "Something went wrong",
      "loadFailed": "Could not load the hardware report: {error}",

      "machine.title": "This machine",
      "machine.refresh": "Detect again",
      "hw.cpu": "Processor",
      "hw.cores": "{n} cores, {threads} threads",
      "hw.appleSilicon": "Apple Silicon",
      "hw.noAvx2": "no AVX2 (slower on CPU)",
      "hw.memory": "Memory",
      "hw.available": "{gb} available now",
      "hw.gpu": "Graphics",
      "hw.unified": "Unified memory, about {gb} usable by the GPU",
      "hw.vram": "{gb} VRAM",
      "hw.vramUnknown": "VRAM size unknown",
      "hw.vulkan": "Uses Ollama's Vulkan backend",
      "hw.notUsed": "not used for AI",
      "hw.noGpu": "No usable GPU",
      "hw.noGpuHint": "Models will run on the CPU. Mixture-of-Experts models stay fast.",
      "hw.disk": "Free disk",
      "hw.diskFree": "where Ollama stores models",

      "ollama.running": "Ollama {v} is running",
      "ollama.stopped": "Ollama is installed but not running",
      "ollama.missing": "Ollama is not installed",
      "ollama.models": "{n} model(s) installed: {list}",
      "ollama.noModels": "No model installed yet. Pick one below.",
      "ollama.stoppedText": "Start it to download and test models.",
      "ollama.start": "Start Ollama",
      "ollama.check": "Check again",
      "ollama.orRun": "Or run this in a terminal:",
      "ollama.missingText": "Ollama runs the models. It is free, open source and installs in a minute.",
      "ollama.install": "Install Ollama",
      "ollama.linuxHint": "This runs the official install script. sudo may ask for your password in the terminal where you started local-ai-setup.",
      "ollama.linuxManual": "Run the official install script in a terminal, then click Check again:",
      "ollama.manual": "You can also install it yourself from",
      "ollama.confirmTitle": "Install Ollama?",
      "ollama.confirmLinux": "This runs the official Ollama install script:",
      "ollama.confirmSudo": "It installs to /usr/local and sets up a service, so sudo will ask for your password in the terminal window. Nothing is elevated without you.",
      "ollama.confirmInstaller": "This downloads the official installer from {url} and opens it. You then click through it yourself.",
      "ollama.confirmSaved": "Saved to {file}",

      "models.title": "Recommended models",
      "models.filter": "Use case",
      "models.updated": "Catalogue updated {date}",
      "models.best": "Best fit for this machine",
      "models.none": "Nothing in this category fits this machine. Try the Small and fast filter.",
      "models.others": "Other models that fit ({n})",
      "models.tooBig": "Too big for this machine ({n})",
      "models.more": "Show {n} more that fit",
      "models.how": "How is this calculated?",
      "models.howText": "<p><strong>Memory needed</strong> = model weights + context memory (KV cache) + about 10% runtime overhead.</p><p><strong>Runs fully on GPU</strong>: fits in VRAM, fastest. <strong>GPU+CPU split</strong>: some layers on the GPU, the rest in system RAM (set with <code>num_gpu</code>). <strong>CPU only</strong>: no usable GPU, runs from RAM. On Apple Silicon about 70-75% of memory is usable by the GPU.</p><p><strong>Speed</strong> is a rough estimate from memory bandwidth divided by the bytes read per token. Mixture-of-Experts (MoE) models only read their active experts, so they stay fast even on CPU.</p><p>The context size (<code>num_ctx</code>) is the largest that fits in the memory left over, capped at 32K on GPU, 16K when split and 8K on CPU.</p>",
      "use.chat": "Chat",
      "use.coding": "Coding",
      "use.reasoning": "Reasoning",
      "use.vision": "Vision",
      "use.small": "Small and fast",
      "use.embeddings": "Embeddings",
      "use.all": "All",
      "budget.gpu": "Usable memory: {gpu} on the GPU, {ram} of system RAM.",
      "budget.unified": "Usable memory: about {gpu} for the GPU out of {ram} for models.",
      "budget.cpu": "Usable memory: {ram} of system RAM, no GPU.",
      "fit.gpu": "Runs fully on GPU",
      "fit.split": "GPU+CPU split",
      "fit.cpu": "CPU only",
      "fit.too_big": "Too big",
      "moeTitle": "Mixture-of-Experts: only part of the model works on each token",
      "diskLow": "Not enough disk",
      "installed": "Installed",
      "col.memory": "Memory",
      "col.download": "Download",
      "col.speed": "Speed",
      "col.context": "Context",
      "speed.fast": "Fast",
      "speed.good": "Good",
      "speed.usable": "Usable",
      "speed.slow": "Slow",
      "toks": "tokens/s",
      "pick": "Install",
      "pick.again": "Reinstall",
      "pick.title": "Install {name}?",
      "pick.text": "Ollama will download {size} ({tag}).",
      "pick.config": "Then it creates {name} with {params} for this machine.",
      "pick.tooBig": "This model is larger than this machine's memory. It will probably fail to load or be very slow.",
      "pick.disk": "There may not be enough free disk space.",
      "pick.download": "Download",
      "pick.needOllamaTitle": "Ollama is needed first",
      "pick.needInstall": "Install Ollama in the Machine section, then pick a model.",
      "pick.needStart": "Start Ollama in the Machine section, then pick a model.",
      "pick.goOllama": "Show me",

      "install.title": "Install",
      "install.log": "Details",
      "progress.installOllama": "Installing Ollama",
      "progress.installerOpened": "The installer is open. When it is done, click Check again above.",
      "progress.pull": "Downloading {tag}",
      "progress.starting": "Starting…",
      "progress.bytes": "{done} of {total} ({pct}%)",
      "progress.configuring": "Configuring for this machine…",
      "progress.ready": "{model} is ready.",
      "progress.modelfile": "Settings used (Modelfile):",
      "progress.runIt": "Use it from a terminal:",
      "progress.done": "Done.",
      "progress.failed": "Failed: {error}",
      "progress.lost": "Lost the connection to local-ai-setup. Is it still running?",

      "chat.title": "Test the model",
      "chat.model": "Model",
      "chat.clear": "Clear",
      "chat.prompt": "Message",
      "chat.placeholder": "Ask something…",
      "chat.send": "Send",
      "chat.you": "You",
      "chat.thinking": "Reasoning",
      "chat.noModels": "No model installed",
      "chat.noOllama": "Ollama is not running",
      "chat.empty": "Send a message to check that the model answers. Replies stream as they are generated.",
      "chat.emptyNoModel": "Install a model above, then test it here.",
      "chat.emptyNoOllama": "The test chat needs Ollama. Install or start it in the Machine section.",
      "chat.error": "Error: {error}",

      "next.title": "Next steps",
      "next.terminal": "Terminal",
      "next.terminalText": "Chat with the model from any terminal.",
      "next.webui": "Open WebUI",
      "next.webuiText": "A full chat interface with history, documents and users. Needs Docker, then open http://localhost:3000.",
      "next.vscode": "VS Code",
      "next.vscodeText": "Use it for code with the Continue extension. In GitHub Copilot Chat you can also pick Ollama under Manage Models.",
      "next.api": "API",
      "next.apiText": "Ollama speaks the OpenAI API, so most tools and SDKs work with base URL /v1.",

      "foot.privacy": "Runs on 127.0.0.1 only. No telemetry.",
      "foot.source": "Source code",
      "foot.hosting": "Need it 24/7? Host it on an ACLClouds VPS"
    },
    fr: {
      "skip": "Aller au contenu",
      "nav": "Sections",
      "nav.machine": "Machine",
      "nav.models": "Modèles",
      "nav.chat": "Test",
      "nav.next": "Ensuite",
      "title": "Faites tourner une IA locale adaptée à cet ordinateur",
      "lead": "Détecte le processeur, la mémoire et le GPU, classe les modèles selon ce que la machine peut faire tourner, puis installe celui que vous choisissez avec Ollama. Tout reste sur cette machine.",
      "loading": "Chargement…",
      "unknown": "inconnu",
      "gb": "Go",
      "copy": "Copier",
      "copied": "Copié",
      "cancel": "Annuler",
      "continue": "Continuer",
      "error": "Un problème est survenu",
      "loadFailed": "Impossible de charger le rapport matériel : {error}",

      "machine.title": "Cette machine",
      "machine.refresh": "Détecter à nouveau",
      "hw.cpu": "Processeur",
      "hw.cores": "{n} cœurs, {threads} threads",
      "hw.appleSilicon": "Apple Silicon",
      "hw.noAvx2": "sans AVX2 (plus lent sur CPU)",
      "hw.memory": "Mémoire",
      "hw.available": "{gb} disponibles",
      "hw.gpu": "Carte graphique",
      "hw.unified": "Mémoire unifiée, environ {gb} utilisables par le GPU",
      "hw.vram": "{gb} de VRAM",
      "hw.vramUnknown": "Taille de VRAM inconnue",
      "hw.vulkan": "Utilise le backend Vulkan d'Ollama",
      "hw.notUsed": "non utilisé pour l'IA",
      "hw.noGpu": "Aucun GPU utilisable",
      "hw.noGpuHint": "Les modèles tourneront sur le CPU. Les modèles Mixture-of-Experts restent rapides.",
      "hw.disk": "Disque libre",
      "hw.diskFree": "là où Ollama range les modèles",

      "ollama.running": "Ollama {v} est démarré",
      "ollama.stopped": "Ollama est installé mais arrêté",
      "ollama.missing": "Ollama n'est pas installé",
      "ollama.models": "{n} modèle(s) installé(s) : {list}",
      "ollama.noModels": "Aucun modèle installé. Choisissez-en un plus bas.",
      "ollama.stoppedText": "Démarrez-le pour télécharger et tester des modèles.",
      "ollama.start": "Démarrer Ollama",
      "ollama.check": "Vérifier à nouveau",
      "ollama.orRun": "Ou lancez ceci dans un terminal :",
      "ollama.missingText": "Ollama fait tourner les modèles. Il est gratuit, open source et s'installe en une minute.",
      "ollama.install": "Installer Ollama",
      "ollama.linuxHint": "Lance le script d'installation officiel. sudo peut demander votre mot de passe dans le terminal où local-ai-setup a été lancé.",
      "ollama.linuxManual": "Lancez le script d'installation officiel dans un terminal, puis cliquez sur Vérifier à nouveau :",
      "ollama.manual": "Vous pouvez aussi l'installer vous-même depuis",
      "ollama.confirmTitle": "Installer Ollama ?",
      "ollama.confirmLinux": "Ceci lance le script d'installation officiel d'Ollama :",
      "ollama.confirmSudo": "Il s'installe dans /usr/local et crée un service, donc sudo demandera votre mot de passe dans le terminal. Rien n'est élevé sans vous.",
      "ollama.confirmInstaller": "Ceci télécharge l'installateur officiel depuis {url} et l'ouvre. Vous le suivez ensuite vous-même.",
      "ollama.confirmSaved": "Enregistré dans {file}",

      "models.title": "Modèles recommandés",
      "models.filter": "Usage",
      "models.updated": "Catalogue mis à jour le {date}",
      "models.best": "Le plus adapté à cette machine",
      "models.none": "Rien dans cette catégorie ne tient sur cette machine. Essayez le filtre Petits et rapides.",
      "models.others": "Autres modèles qui tiennent ({n})",
      "models.tooBig": "Trop gros pour cette machine ({n})",
      "models.more": "Afficher {n} autres modèles qui tiennent",
      "models.how": "Comment est-ce calculé ?",
      "models.howText": "<p><strong>Mémoire nécessaire</strong> = poids du modèle + mémoire du contexte (cache KV) + environ 10 % pour le moteur.</p><p><strong>Entièrement sur GPU</strong> : tient dans la VRAM, le plus rapide. <strong>Partagé GPU+CPU</strong> : une partie des couches sur le GPU, le reste en RAM (réglé par <code>num_gpu</code>). <strong>CPU seul</strong> : pas de GPU utilisable, tout en RAM. Sur Apple Silicon, environ 70 à 75 % de la mémoire est utilisable par le GPU.</p><p>La <strong>vitesse</strong> est une estimation : bande passante mémoire divisée par les octets lus par token. Les modèles Mixture-of-Experts (MoE) ne lisent que leurs experts actifs, ils restent donc rapides même sur CPU.</p><p>La taille de contexte (<code>num_ctx</code>) est la plus grande qui tient dans la mémoire restante, plafonnée à 32K sur GPU, 16K en partagé et 8K sur CPU.</p>",
      "use.chat": "Discussion",
      "use.coding": "Code",
      "use.reasoning": "Raisonnement",
      "use.vision": "Vision",
      "use.small": "Petits et rapides",
      "use.embeddings": "Embeddings",
      "use.all": "Tous",
      "budget.gpu": "Mémoire utilisable : {gpu} sur le GPU, {ram} de RAM.",
      "budget.unified": "Mémoire utilisable : environ {gpu} pour le GPU, sur {ram} pour les modèles.",
      "budget.cpu": "Mémoire utilisable : {ram} de RAM, pas de GPU.",
      "fit.gpu": "Entièrement sur GPU",
      "fit.split": "Partagé GPU+CPU",
      "fit.cpu": "CPU seul",
      "fit.too_big": "Trop gros",
      "moeTitle": "Mixture-of-Experts : seule une partie du modèle travaille pour chaque token",
      "diskLow": "Disque insuffisant",
      "installed": "Installé",
      "col.memory": "Mémoire",
      "col.download": "Téléchargement",
      "col.speed": "Vitesse",
      "col.context": "Contexte",
      "speed.fast": "Rapide",
      "speed.good": "Bonne",
      "speed.usable": "Correcte",
      "speed.slow": "Lente",
      "toks": "tokens/s",
      "pick": "Installer",
      "pick.again": "Réinstaller",
      "pick.title": "Installer {name} ?",
      "pick.text": "Ollama va télécharger {size} ({tag}).",
      "pick.config": "Il crée ensuite {name} avec {params} pour cette machine.",
      "pick.tooBig": "Ce modèle dépasse la mémoire de cette machine. Il risque de ne pas se charger ou d'être très lent.",
      "pick.disk": "L'espace disque libre risque d'être insuffisant.",
      "pick.download": "Télécharger",
      "pick.needOllamaTitle": "Ollama est nécessaire d'abord",
      "pick.needInstall": "Installez Ollama dans la section Machine, puis choisissez un modèle.",
      "pick.needStart": "Démarrez Ollama dans la section Machine, puis choisissez un modèle.",
      "pick.goOllama": "Y aller",

      "install.title": "Installation",
      "install.log": "Détails",
      "progress.installOllama": "Installation d'Ollama",
      "progress.installerOpened": "L'installateur est ouvert. Une fois terminé, cliquez sur Vérifier à nouveau plus haut.",
      "progress.pull": "Téléchargement de {tag}",
      "progress.starting": "Démarrage…",
      "progress.bytes": "{done} sur {total} ({pct} %)",
      "progress.configuring": "Réglage pour cette machine…",
      "progress.ready": "{model} est prêt.",
      "progress.modelfile": "Réglages utilisés (Modelfile) :",
      "progress.runIt": "Utilisez-le depuis un terminal :",
      "progress.done": "Terminé.",
      "progress.failed": "Échec : {error}",
      "progress.lost": "Connexion perdue avec local-ai-setup. Tourne-t-il toujours ?",

      "chat.title": "Tester le modèle",
      "chat.model": "Modèle",
      "chat.clear": "Effacer",
      "chat.prompt": "Message",
      "chat.placeholder": "Posez une question…",
      "chat.send": "Envoyer",
      "chat.you": "Vous",
      "chat.thinking": "Raisonnement",
      "chat.noModels": "Aucun modèle installé",
      "chat.noOllama": "Ollama n'est pas démarré",
      "chat.empty": "Envoyez un message pour vérifier que le modèle répond. La réponse s'affiche au fil de l'eau.",
      "chat.emptyNoModel": "Installez un modèle plus haut, puis testez-le ici.",
      "chat.emptyNoOllama": "Le chat de test a besoin d'Ollama. Installez-le ou démarrez-le dans la section Machine.",
      "chat.error": "Erreur : {error}",

      "next.title": "Et ensuite",
      "next.terminal": "Terminal",
      "next.terminalText": "Discutez avec le modèle depuis n'importe quel terminal.",
      "next.webui": "Open WebUI",
      "next.webuiText": "Une interface de chat complète avec historique, documents et comptes. Nécessite Docker, puis ouvrez http://localhost:3000.",
      "next.vscode": "VS Code",
      "next.vscodeText": "Utilisez-le pour coder avec l'extension Continue. Dans GitHub Copilot Chat, vous pouvez aussi choisir Ollama dans Manage Models.",
      "next.api": "API",
      "next.apiText": "Ollama parle l'API OpenAI : la plupart des outils et SDK marchent avec l'URL de base /v1.",

      "foot.privacy": "Tourne uniquement sur 127.0.0.1. Aucune télémétrie.",
      "foot.source": "Code source",
      "foot.hosting": "Besoin qu'il tourne 24 h/24 ? Hébergez-le sur un VPS ACLClouds"
    }
  };

  var KEY = "local-ai-setup.lang";
  var listeners = [];

  function detectLang() {
    try {
      var saved = window.localStorage.getItem(KEY);
      if (saved && STRINGS[saved]) return saved;
    } catch (e) { /* storage blocked */ }
    var langs = navigator.languages || [navigator.language || "en"];
    for (var i = 0; i < langs.length; i++) {
      var code = String(langs[i]).slice(0, 2).toLowerCase();
      if (STRINGS[code]) return code;
    }
    return "en";
  }

  var I18N = {
    lang: "en",
    t: function (key, vars) {
      var s = (STRINGS[I18N.lang] && STRINGS[I18N.lang][key]) || STRINGS.en[key] || key;
      if (vars) s = s.replace(/\{(\w+)\}/g, function (m, k) { return vars[k] !== undefined ? vars[k] : m; });
      return s;
    },
    apply: function (root) {
      document.documentElement.lang = I18N.lang;
      Array.prototype.forEach.call(root.querySelectorAll("[data-i18n]"), function (n) { n.textContent = I18N.t(n.getAttribute("data-i18n")); });
      Array.prototype.forEach.call(root.querySelectorAll("[data-i18n-html]"), function (n) { n.innerHTML = I18N.t(n.getAttribute("data-i18n-html")); });
      Array.prototype.forEach.call(root.querySelectorAll("[data-i18n-aria]"), function (n) { n.setAttribute("aria-label", I18N.t(n.getAttribute("data-i18n-aria"))); });
      Array.prototype.forEach.call(root.querySelectorAll("[data-i18n-placeholder]"), function (n) { n.setAttribute("placeholder", I18N.t(n.getAttribute("data-i18n-placeholder"))); });
      Array.prototype.forEach.call(root.querySelectorAll("[data-lang]"), function (b) { b.setAttribute("aria-pressed", String(b.getAttribute("data-lang") === I18N.lang)); });
    },
    set: function (lang) {
      if (!STRINGS[lang]) return;
      I18N.lang = lang;
      try { window.localStorage.setItem(KEY, lang); } catch (e) { /* ignore */ }
      listeners.forEach(function (fn) { fn(); });
    },
    init: function (onChange) {
      I18N.lang = detectLang();
      if (onChange) listeners.push(onChange);
      Array.prototype.forEach.call(document.querySelectorAll("[data-lang]"), function (b) {
        b.addEventListener("click", function () { I18N.set(b.getAttribute("data-lang")); });
      });
      I18N.apply(document);
    },
    strings: STRINGS
  };

  window.I18N = I18N;
})();
