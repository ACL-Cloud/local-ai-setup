/* local-ai-setup web UI. No framework, no build step. */
(function () {
  "use strict";

  var TOKEN = document.querySelector('meta[name="token"]').content;
  var $ = function (sel, root) { return (root || document).querySelector(sel); };
  var $$ = function (sel, root) { return Array.prototype.slice.call((root || document).querySelectorAll(sel)); };

  var state = null;        // /api/state
  var recs = null;         // /api/recommend
  var use = "chat";
  var lastModel = null;    // model created in this session
  var history = [];        // chat messages
  var chatBusy = false;

  // ------------------------------------------------------------------ utils
  function t(key, vars) { return window.I18N.t(key, vars); }

  function el(tag, attrs, children) {
    var node = document.createElement(tag);
    attrs = attrs || {};
    Object.keys(attrs).forEach(function (k) {
      var v = attrs[k];
      if (v === null || v === undefined || v === false) return;
      if (k === "text") node.textContent = v;
      else if (k === "class") node.className = v;
      else if (k.slice(0, 2) === "on") node.addEventListener(k.slice(2), v);
      else node.setAttribute(k, v === true ? "" : v);
    });
    (children || []).forEach(function (c) {
      if (c === null || c === undefined || c === false) return;
      node.appendChild(typeof c === "string" ? document.createTextNode(c) : c);
    });
    return node;
  }

  function clear(node) { while (node.firstChild) node.removeChild(node.firstChild); return node; }

  function gb(x) {
    if (x === null || x === undefined) return t("unknown");
    var n = Number(x);
    var digits = n < 10 ? 1 : 0;
    return n.toLocaleString(window.I18N.lang, { maximumFractionDigits: digits, minimumFractionDigits: digits }) + " " + t("gb");
  }

  function bytesGb(b) { return gb(b / 1e9); }

  function api(path, opts) {
    opts = opts || {};
    var init = { method: opts.method || "GET", headers: {} };
    if (opts.body !== undefined) {
      init.method = "POST";
      init.headers["Content-Type"] = "application/json";
      init.headers["X-Token"] = TOKEN;
      init.body = JSON.stringify(opts.body);
    }
    return fetch(path, init).then(function (res) {
      if (opts.raw) return res;
      return res.json().catch(function () { return {}; }).then(function (data) {
        if (!res.ok) { var e = new Error(data.error || ("HTTP " + res.status)); e.status = res.status; throw e; }
        return data;
      });
    });
  }

  function codeBlock(text, label) {
    var pre = el("pre", { class: "code" }, [el("code", { text: text })]);
    var btn = el("button", { type: "button", class: "btn ghost small copy", "aria-label": t("copy") + (label ? ": " + label : ""), text: t("copy") });
    btn.addEventListener("click", function () {
      var done = function () { btn.textContent = t("copied"); setTimeout(function () { btn.textContent = t("copy"); }, 1500); };
      if (navigator.clipboard && navigator.clipboard.writeText) navigator.clipboard.writeText(text).then(done, function () {});
    });
    return el("div", { class: "code-wrap" }, [pre, btn]);
  }

  function confirmDialog(title, bodyNodes, okLabel) {
    var dlg = $("#confirm");
    $("#confirm-title").textContent = title;
    var body = clear($("#confirm-text"));
    bodyNodes.forEach(function (n) { body.appendChild(typeof n === "string" ? el("p", { text: n }) : n); });
    $("#confirm-ok").textContent = okLabel || t("continue");
    return new Promise(function (resolve) {
      var onClose = function () { dlg.removeEventListener("close", onClose); resolve(dlg.returnValue === "ok"); };
      dlg.addEventListener("close", onClose);
      dlg.returnValue = "";
      if (dlg.showModal) dlg.showModal(); else resolve(window.confirm(title));
    });
  }

  // ------------------------------------------------------------------ hardware
  function renderHardware() {
    var hw = state.hardware, cpu = hw.cpu || {}, mem = hw.memory || {}, disk = hw.disk || {};
    var grid = clear($("#hw"));

    var flags = [];
    if (cpu.apple_silicon) flags.push(t("hw.appleSilicon"));
    else if (cpu.avx512) flags.push("AVX-512");
    else if (cpu.avx2) flags.push("AVX2");
    else if (cpu.avx2 === false) flags.push(t("hw.noAvx2"));
    var cores = cpu.physical_cores || cpu.logical_cores;
    grid.appendChild(card(t("hw.cpu"), cpu.model || t("unknown"), [
      cores ? t("hw.cores", { n: cores, threads: cpu.logical_cores || cores }) : null,
      flags.join(", ") || null
    ]));

    grid.appendChild(card(t("hw.memory"), gb(mem.total_gb), [
      mem.available_gb !== null && mem.available_gb !== undefined ? t("hw.available", { gb: gb(mem.available_gb) }) : null
    ]));

    var gpuLines = [], gpuMain;
    var gpus = (hw.gpus || []).filter(function (g) { return g.vendor !== "apple"; });
    if (hw.apple_chip) {
      gpuMain = "Apple " + hw.apple_chip;
      var b = recs && recs.budget;
      gpuLines.push(t("hw.unified", { gb: b ? gb(b.gpu_gb) : "~70%" }));
    } else if (gpus.length) {
      var useful = gpus.filter(function (g) { return g.discrete; });
      gpuMain = (useful[0] || gpus[0]).name;
      gpus.forEach(function (g, i) {
        if (i === 0 && g === (useful[0] || gpus[0])) {
          gpuLines.push(g.vram_gb ? t("hw.vram", { gb: gb(g.vram_gb) }) : t("hw.vramUnknown"));
          if (g.backend === "vulkan") gpuLines.push(t("hw.vulkan"));
          if (!g.discrete) gpuLines.push(t("hw.notUsed"));
        } else {
          gpuLines.push(g.name + (g.vram_gb ? " (" + gb(g.vram_gb) + ")" : "") + (g.discrete ? "" : " - " + t("hw.notUsed")));
        }
      });
    } else {
      gpuMain = t("hw.noGpu");
      gpuLines.push(t("hw.noGpuHint"));
    }
    grid.appendChild(card(t("hw.gpu"), gpuMain, gpuLines));

    grid.appendChild(card(t("hw.disk"), gb(disk.free_gb), [t("hw.diskFree"), disk.path ? el("code", { class: "path", text: disk.path }) : null]));
  }

  function card(label, value, lines) {
    var body = [el("p", { class: "card-label", text: label }), el("p", { class: "card-value", text: value })];
    lines.forEach(function (l) { if (l) body.push(typeof l === "string" ? el("p", { class: "muted small", text: l }) : el("p", { class: "muted small" }, [l])); });
    return el("div", { class: "card" }, body);
  }

  // ------------------------------------------------------------------ ollama
  function renderOllama() {
    var o = state.ollama, plan = state.install_plan, box = clear($("#ollama"));
    box.className = "ollama card " + (o.running ? "ok" : o.installed ? "warn" : "warn");
    var head = el("div", { class: "ollama-head" }, [
      el("span", { class: "dot", "aria-hidden": "true" }),
      el("h3", { text: o.running ? t("ollama.running", { v: o.version || "" }) : o.installed ? t("ollama.stopped") : t("ollama.missing") })
    ]);
    box.appendChild(head);

    if (o.running) {
      box.appendChild(el("p", { class: "muted small", text: o.models.length ? t("ollama.models", { n: o.models.length, list: o.models.slice(0, 6).join(", ") + (o.models.length > 6 ? "…" : "") }) : t("ollama.noModels") }));
      return;
    }
    if (o.installed) {
      box.appendChild(el("p", { text: t("ollama.stoppedText") }));
      box.appendChild(el("div", { class: "actions" }, [
        el("button", { type: "button", class: "btn primary", text: t("ollama.start"), onclick: startOllama }),
        el("button", { type: "button", class: "btn ghost", text: t("ollama.check"), onclick: function () { loadState(false); } })
      ]));
      box.appendChild(el("p", { class: "muted small", text: t("ollama.orRun") }));
      box.appendChild(codeBlock("ollama serve"));
      return;
    }
    box.appendChild(el("p", { text: t("ollama.missingText") }));
    var actions = [];
    if (plan.can_run_here) actions.push(el("button", { type: "button", class: "btn primary", text: t("ollama.install"), onclick: installOllama }));
    actions.push(el("button", { type: "button", class: "btn ghost", text: t("ollama.check"), onclick: function () { loadState(false); } }));
    box.appendChild(el("div", { class: "actions" }, actions));
    if (plan.method === "script") {
      box.appendChild(el("p", { class: "muted small", text: plan.can_run_here ? t("ollama.linuxHint") : t("ollama.linuxManual") }));
      box.appendChild(codeBlock(plan.command));
    } else {
      box.appendChild(el("p", { class: "muted small" }, [t("ollama.manual") + " ", el("a", { href: "https://ollama.com/download", target: "_blank", rel: "noopener", text: "ollama.com/download" })]));
    }
  }

  function installOllama() {
    var plan = state.install_plan;
    var body = plan.method === "script"
      ? [t("ollama.confirmLinux"), codeBlock(plan.command), plan.needs_terminal ? t("ollama.confirmSudo") : null]
      : [t("ollama.confirmInstaller", { url: plan.url }), el("p", { class: "muted small", text: t("ollama.confirmSaved", { file: plan.file }) })];
    confirmDialog(t("ollama.confirmTitle"), body.filter(Boolean), t("ollama.install")).then(function (ok) {
      if (!ok) return;
      api("/api/ollama/install", { body: { confirm: true } }).then(function (res) {
        followJob(res.job, t("progress.installOllama"), function (final) {
          loadState(false);
          if (final.state === "done" && final.result && final.result.opened) setResult(t("progress.installerOpened"), "ok");
        });
      }).catch(showError);
    });
  }

  function startOllama() {
    api("/api/ollama/start", { body: {} }).then(function (res) {
      state.ollama = res.ollama;
      renderOllama(); renderRecs(); fillChatModels();
      if (!res.ollama.running) setTimeout(function () { loadState(false); }, 2000);
    }).catch(showError);
  }

  // ------------------------------------------------------------------ recommendations
  function loadRecs() {
    $$("#filters [data-use]").forEach(function (b) { b.setAttribute("aria-checked", String(b.getAttribute("data-use") === use)); });
    return api("/api/recommend?use=" + encodeURIComponent(use)).then(function (data) { recs = data; renderRecs(); renderHardware(); renderNext(); });
  }

  function installed(tag) {
    if (!state || !state.ollama.running) return false;
    var base = tag.split(":")[0], ver = tag.split(":")[1] || "latest";
    var custom = base + "-local:" + ver;
    return state.ollama.models.indexOf(tag) >= 0 || state.ollama.models.indexOf(custom) >= 0;
  }

  function fitBadge(fit) { return el("span", { class: "badge fit-" + fit, text: t("fit." + fit) }); }

  function modelRow(r, isBest) {
    var fits = r.fit !== "too_big";
    var badges = [fitBadge(r.fit)];
    if (r.moe) badges.push(el("span", { class: "badge", title: t("moeTitle"), text: "MoE" }));
    if (!r.disk_ok) badges.push(el("span", { class: "badge fit-too_big", text: t("diskLow") }));
    var note = (r.note && (r.note[window.I18N.lang] || r.note.en)) || "";
    var facts = el("dl", { class: "facts" }, [
      el("div", {}, [el("dt", { text: t("col.memory") }), el("dd", { text: gb(r.memory_gb) })]),
      el("div", {}, [el("dt", { text: t("col.download") }), el("dd", { text: gb(r.download_gb) })]),
      el("div", {}, [el("dt", { text: t("col.speed") }), el("dd", { text: fits ? t("speed." + r.speed) + " · ~" + Math.round(r.tokens_per_s) + " " + t("toks") : "-" })]),
      el("div", {}, [el("dt", { text: t("col.context") }), el("dd", { text: fits ? (r.num_ctx / 1024) + "K" + (r.fit === "split" && r.num_gpu !== null ? " · num_gpu " + r.num_gpu : "") : "-" })])
    ]);
    var have = installed(r.tag);
    var btn = el("button", {
      type: "button",
      class: "btn " + (isBest ? "primary" : "secondary"),
      text: have ? t("pick.again") : t("pick"),
      "aria-label": (have ? t("pick.again") : t("pick")) + " " + r.name,
      onclick: function () { pick(r); }
    });
    return el("article", { class: "model" + (isBest ? " best" : "") + (fits ? "" : " nofit") }, [
      el("div", { class: "model-main" }, [
        el("div", { class: "model-title" }, [
          el("h3", { text: r.name }),
          el("code", { class: "tag", text: r.tag }),
          have ? el("span", { class: "badge ok", text: t("installed") }) : null
        ]),
        el("div", { class: "badges" }, badges),
        note ? el("p", { class: "muted small note", text: note }) : null,
        facts
      ]),
      el("div", { class: "model-action" }, [btn])
    ]);
  }

  function renderRecs() {
    if (!recs) return;
    var b = recs.budget;
    $("#catalog-date").textContent = t("models.updated", { date: recs.catalog_updated });
    $("#budget").textContent = b.gpu_gb > 0
      ? t(b.unified ? "budget.unified" : "budget.gpu", { gpu: gb(b.gpu_gb), ram: gb(b.ram_gb) })
      : t("budget.cpu", { ram: gb(b.ram_gb) });

    var best = clear($("#best"));
    if (recs.best) {
      best.appendChild(el("p", { class: "best-label", text: t("models.best") }));
      best.appendChild(modelRow(recs.best, true));
    } else {
      best.appendChild(el("div", { class: "card empty" }, [el("p", { text: t("models.none") })]));
    }

    var list = clear($("#model-list"));
    var others = recs.results.filter(function (r) { return !recs.best || r.tag !== recs.best.tag; });
    var fit = others.filter(function (r) { return r.fit !== "too_big"; });
    var big = others.filter(function (r) { return r.fit === "too_big"; });
    var SHOWN = 5;
    if (fit.length) list.appendChild(el("p", { class: "list-label", text: t("models.others", { n: fit.length }) }));
    fit.slice(0, SHOWN).forEach(function (r) { list.appendChild(modelRow(r, false)); });
    if (fit.length > SHOWN) {
      var more = el("details", { class: "toobig more" }, [el("summary", { text: t("models.more", { n: fit.length - SHOWN }) })]);
      fit.slice(SHOWN).forEach(function (r) { more.appendChild(modelRow(r, false)); });
      list.appendChild(more);
    }
    if (big.length) {
      var det = el("details", { class: "toobig" }, [el("summary", { text: t("models.tooBig", { n: big.length }) })]);
      big.forEach(function (r) { det.appendChild(modelRow(r, false)); });
      list.appendChild(det);
    }
  }

  function pick(r) {
    if (!state.ollama.running) {
      confirmDialog(t("pick.needOllamaTitle"), [t(state.ollama.installed ? "pick.needStart" : "pick.needInstall")], t("pick.goOllama")).then(function (ok) {
        if (ok) $("#machine").scrollIntoView({ behavior: "smooth", block: "start" });
      });
      return;
    }
    var params = "num_ctx " + r.num_ctx + (r.num_gpu !== null ? ", num_gpu " + r.num_gpu : "");
    var body = [
      t("pick.text", { size: gb(r.download_gb), tag: r.tag }),
      t("pick.config", { name: r.tag.split(":")[0] + "-local:" + (r.tag.split(":")[1] || "latest"), params: params })
    ];
    if (r.fit === "too_big") body.push(el("p", { class: "warn-text", text: t("pick.tooBig") }));
    if (!r.disk_ok) body.push(el("p", { class: "warn-text", text: t("pick.disk") }));
    confirmDialog(t("pick.title", { name: r.name }), body, t("pick.download")).then(function (ok) {
      if (!ok) return;
      api("/api/setup", { body: { tag: r.tag } }).then(function (res) {
        followJob(res.job, t("progress.pull", { tag: r.tag }), function (final) {
          if (final.state === "done" && final.result) {
            lastModel = final.result;
            loadState(false).then(function () { $("#chat-model").value = lastModel; renderNext(); });
          }
        });
      }).catch(showError);
    });
  }

  // ------------------------------------------------------------------ jobs
  function setProgress(pct, text) {
    var bar = $("#bar");
    if (pct === null) { bar.classList.add("indeterminate"); bar.removeAttribute("aria-valuenow"); }
    else {
      bar.classList.remove("indeterminate");
      bar.setAttribute("aria-valuenow", String(Math.round(pct)));
      $("#bar-fill").style.width = pct.toFixed(1) + "%";
    }
    if (text !== undefined) $("#progress-text").textContent = text;
  }

  function setResult(message, kind, extra) {
    var box = clear($("#install-result"));
    box.appendChild(el("p", { class: "result " + (kind || ""), role: kind === "error" ? "alert" : null, text: message }));
    (extra || []).forEach(function (n) { box.appendChild(n); });
  }

  function followJob(jobId, title, onEnd) {
    var section = $("#install");
    section.hidden = false;
    $("#progress-title").textContent = title;
    clear($("#install-result"));
    clear($("#log"));
    setProgress(null, t("progress.starting"));
    section.scrollIntoView({ behavior: "smooth", block: "start" });
    var lastLog = null;
    var es = new EventSource("/api/jobs/" + jobId + "/events");
    es.onmessage = function (msg) {
      var ev = JSON.parse(msg.data);
      if (ev.status && ev.status !== lastLog && ev.phase !== "download") {
        lastLog = ev.status;
        $("#log").appendChild(document.createTextNode(ev.status + "\n"));
      }
      if ((ev.phase === "pull" || ev.phase === "download") && ev.total) {
        var pct = 100 * ev.completed / ev.total;
        setProgress(pct, t("progress.bytes", { done: bytesGb(ev.completed), total: bytesGb(ev.total), pct: Math.floor(pct) }));
      } else if (ev.phase === "pull") {
        setProgress(null, ev.status);
      } else if (ev.phase === "create") {
        setProgress(100, t("progress.configuring"));
      } else if (ev.phase === "log") {
        setProgress(null, ev.status);
      }
      if (ev.phase === "done" && ev.modelfile) {
        setResult(t("progress.ready", { model: ev.model }), "ok", [
          el("p", { class: "muted small", text: t("progress.modelfile") }),
          codeBlock(ev.modelfile, "Modelfile"),
          el("p", { class: "muted small", text: t("progress.runIt") }),
          codeBlock("ollama run " + ev.model)
        ]);
      }
    };
    es.addEventListener("end", function (msg) {
      es.close();
      var final = JSON.parse(msg.data);
      if (final.state === "error") {
        setProgress(0, "");
        setResult(t("progress.failed", { error: final.error }), "error");
      } else if (!$("#install-result").firstChild) {
        setProgress(100, t("progress.done"));
      }
      if (onEnd) onEnd(final);
    });
    es.onerror = function () {
      // The server closes the stream after "end"; anything else is a lost connection.
      if (es.readyState === EventSource.CLOSED) return;
      es.close();
      setResult(t("progress.lost"), "error");
    };
  }

  // ------------------------------------------------------------------ chat
  function fillChatModels() {
    var sel = $("#chat-model"), prev = sel.value;
    clear(sel);
    var models = state.ollama.running ? state.ollama.models.filter(function (m) { return !/embed/.test(m); }) : [];
    models.sort(function (a, b) { return (/-local:/.test(b) ? 1 : 0) - (/-local:/.test(a) ? 1 : 0); });
    models.forEach(function (m) { sel.appendChild(el("option", { value: m, text: m })); });
    if (!models.length) sel.appendChild(el("option", { value: "", text: state.ollama.running ? t("chat.noModels") : t("chat.noOllama") }));
    if (prev && models.indexOf(prev) >= 0) sel.value = prev;
    else if (lastModel && models.indexOf(lastModel) >= 0) sel.value = lastModel;
    var ready = models.length > 0;
    sel.disabled = !ready;
    $("#send").disabled = !ready || chatBusy;
    $("#prompt").disabled = !ready;
    renderMessages();
  }

  function renderMessages() {
    var box = clear($("#messages"));
    if (!history.length) {
      var hint = !state.ollama.running ? t("chat.emptyNoOllama") : $("#chat-model").value ? t("chat.empty") : t("chat.emptyNoModel");
      box.appendChild(el("p", { class: "muted empty-chat", text: hint }));
      return;
    }
    history.forEach(function (m) {
      var parts = [];
      if (m.thinking) parts.push(el("details", { class: "thinking" }, [el("summary", { text: t("chat.thinking") }), el("p", { text: m.thinking })]));
      parts.push(el("p", { class: "content", text: m.content || (m.pending ? "…" : "") }));
      if (m.error) parts.push(el("p", { class: "error-text", text: m.error }));
      box.appendChild(el("div", { class: "msg " + m.role }, [el("span", { class: "who", text: m.role === "user" ? t("chat.you") : t("chat.model") })].concat(parts)));
    });
    box.scrollTop = box.scrollHeight;
  }

  function sendChat(ev) {
    ev.preventDefault();
    var input = $("#prompt"), text = input.value.trim(), model = $("#chat-model").value;
    if (!text || !model || chatBusy) return;
    chatBusy = true;
    $("#send").disabled = true;
    input.value = "";
    history.push({ role: "user", content: text });
    var reply = { role: "assistant", content: "", thinking: "", pending: true };
    history.push(reply);
    renderMessages();
    var payload = history.filter(function (m) { return m !== reply && !m.error; }).map(function (m) { return { role: m.role, content: m.content }; });
    api("/api/chat", { body: { model: model, messages: payload }, raw: true }).then(function (res) {
      if (!res.ok) return res.json().then(function (d) { throw new Error(d.error || ("HTTP " + res.status)); });
      var reader = res.body.getReader(), decoder = new TextDecoder(), buf = "";
      function pump() {
        return reader.read().then(function (r) {
          if (r.done) return;
          buf += decoder.decode(r.value, { stream: true });
          var lines = buf.split("\n");
          buf = lines.pop();
          lines.forEach(function (line) {
            if (!line.trim()) return;
            var item; try { item = JSON.parse(line); } catch (e) { return; }
            if (item.error) reply.error = item.error;
            if (item.message) {
              reply.content += item.message.content || "";
              reply.thinking += item.message.thinking || "";
            }
          });
          renderMessages();
          return pump();
        });
      }
      return pump();
    }).catch(function (e) { reply.error = t("chat.error", { error: e.message }); }).then(function () {
      reply.pending = false;
      chatBusy = false;
      $("#send").disabled = false;
      renderMessages();
      input.focus();
    });
  }

  // ------------------------------------------------------------------ next steps
  function renderNext() {
    if (!state) return;
    var model = lastModel || $("#chat-model").value || (recs && recs.best ? recs.best.tag : "qwen3.5:4b");
    var url = state.ollama.url || "http://127.0.0.1:11434";
    var grid = clear($("#next-grid"));
    var item = function (title, text, code, link) {
      var kids = [el("h3", { text: title }), el("p", { class: "muted small", text: text })];
      if (code) kids.push(codeBlock(code, title));
      if (link) kids.push(el("p", { class: "small" }, [el("a", { href: link[1], target: "_blank", rel: "noopener", text: link[0] })]));
      grid.appendChild(el("div", { class: "card next" }, kids));
    };
    item(t("next.terminal"), t("next.terminalText"), "ollama run " + model);
    item(t("next.webui"), t("next.webuiText"),
      "docker run -d -p 3000:8080 --add-host=host.docker.internal:host-gateway \\\n  -v open-webui:/app/backend/data --name open-webui --restart always \\\n  ghcr.io/open-webui/open-webui:main",
      ["docs.openwebui.com", "https://docs.openwebui.com/"]);
    item(t("next.vscode"), t("next.vscodeText"),
      "# ~/.continue/config.yaml\nname: Local\nversion: 1.0.0\nschema: v1\nmodels:\n  - name: " + model + "\n    provider: ollama\n    model: " + model + "\n    apiBase: " + url,
      ["continue.dev", "https://docs.continue.dev/"]);
    item(t("next.api"), t("next.apiText"),
      "curl " + url + "/v1/chat/completions \\\n  -H 'Content-Type: application/json' \\\n  -d '{\"model\": \"" + model + "\", \"messages\": [{\"role\": \"user\", \"content\": \"Hello\"}]}'");
  }

  // ------------------------------------------------------------------ boot
  function showError(e) {
    var section = $("#install");
    section.hidden = false;
    $("#progress-title").textContent = t("error");
    setProgress(0, "");
    setResult(e.message || String(e), "error");
  }

  function loadState(refresh) {
    return api("/api/state" + (refresh ? "?refresh=1" : "")).then(function (s) {
      state = s;
      $("#hosting-link").href = s.hosting_url.replace("/en/", "/" + (window.I18N.lang === "fr" ? "fr" : "en") + "/");
      $("#project-link").href = s.project_url;
      renderHardware(); renderOllama(); fillChatModels();
      return loadRecs();
    }).catch(function (e) {
      clear($("#hw")).appendChild(el("div", { class: "card error" }, [el("p", { text: t("loadFailed", { error: e.message }) })]));
    });
  }

  function rerender() {
    window.I18N.apply(document);
    if (!state) return;
    $("#hosting-link").href = state.hosting_url.replace("/en/", "/" + (window.I18N.lang === "fr" ? "fr" : "en") + "/");
    renderHardware(); renderOllama(); renderRecs(); fillChatModels(); renderNext();
  }

  document.addEventListener("DOMContentLoaded", function () {
    window.I18N.init(rerender);
    $$("#filters [data-use]").forEach(function (b) {
      b.addEventListener("click", function () { use = b.getAttribute("data-use"); loadRecs(); });
    });
    $("#filters").addEventListener("keydown", function (e) {
      if (["ArrowRight", "ArrowLeft"].indexOf(e.key) < 0) return;
      var btns = $$("#filters [data-use]"), i = btns.indexOf(document.activeElement);
      if (i < 0) return;
      var next = btns[(i + (e.key === "ArrowRight" ? 1 : btns.length - 1)) % btns.length];
      next.focus(); next.click(); e.preventDefault();
    });
    $("#refresh").addEventListener("click", function () { loadState(true); });
    $("#composer").addEventListener("submit", sendChat);
    $("#prompt").addEventListener("keydown", function (e) {
      if (e.key === "Enter" && !e.shiftKey && !e.isComposing) { e.preventDefault(); $("#composer").requestSubmit ? $("#composer").requestSubmit() : sendChat(e); }
    });
    $("#chat-model").addEventListener("change", function () { renderNext(); renderMessages(); });
    $("#chat-clear").addEventListener("click", function () { history = []; renderMessages(); });
    loadState(false);
  });
})();
