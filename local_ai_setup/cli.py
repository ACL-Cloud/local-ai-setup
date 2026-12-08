"""Command line entry point."""

import argparse
import json
import sys
import time

from . import HOSTING_URL, __version__, actions, catalog, detect, ollama, recommend

FIT_LABEL = {
    recommend.FIT_GPU: "runs fully on GPU",
    recommend.FIT_SPLIT: "GPU+CPU split",
    recommend.FIT_CPU: "CPU only",
    recommend.FIT_TOO_BIG: "too big",
}


def build_parser():
    p = argparse.ArgumentParser(
        prog="local_ai_setup.py",
        description="Detect your hardware, pick a local LLM that fits, install it with Ollama. "
                    "With no option, starts the web interface on 127.0.0.1.",
        epilog="Need it 24/7? Host it on an ACLClouds VPS: " + HOSTING_URL,
    )
    p.add_argument("--detect", action="store_true", help="print the detected hardware as JSON and exit")
    p.add_argument("--recommend", action="store_true", help="print the ranked model table and exit")
    p.add_argument("--use", choices=("all",) + catalog.USES, default="chat",
                   help="use-case filter for --recommend (default: chat)")
    p.add_argument("--hardware", metavar="FILE",
                   help="use a JSON file saved with --detect instead of probing this machine "
                        "(plan for another PC, or test)")
    p.add_argument("--json", action="store_true", help="with --recommend, print JSON instead of a table")
    p.add_argument("--install", metavar="MODEL", help="install Ollama if needed, pull MODEL and configure it")
    p.add_argument("--speed", type=float, default=recommend.TARGET_TOKS, metavar="N",
                   help="speed target in tokens/s for the pick (default %(default)s, 0 = best quality that fits)")
    p.add_argument("--max-ctx", type=int, metavar="N", help="upper bound for num_ctx (default depends on fit)")
    p.add_argument("--yes", "-y", action="store_true", help="answer yes to confirmations (installing Ollama)")
    p.add_argument("--no-browser", action="store_true", help="do not open the browser")
    p.add_argument("--port", type=int, default=None, help="web UI port (default 7861, next free one if busy)")
    p.add_argument("--version", action="version", version="local-ai-setup " + __version__)
    return p


def _gb(x):
    if x is None:
        return "?"
    return "%.1f GB" % x if x < 10 else "%.0f GB" % x


def describe_hardware(hw, out=print):
    cpu, mem, disk = hw["cpu"], hw["memory"], hw["disk"]
    flags = []
    if cpu.get("avx512"):
        flags.append("AVX-512")
    elif cpu.get("avx2"):
        flags.append("AVX2")
    elif cpu.get("avx2") is False:
        flags.append("no AVX2")
    out("OS      %s %s" % (hw["os"]["name"], hw["os"].get("version") or ""))
    out("CPU     %s (%s cores%s)" % (cpu.get("model") or "unknown", cpu.get("physical_cores") or cpu.get("logical_cores") or "?",
                                    ", " + ", ".join(flags) if flags else ""))
    out("RAM     %s total, %s available" % (_gb(mem.get("total_gb")), _gb(mem.get("available_gb"))))
    if hw.get("apple_chip"):
        out("GPU     Apple %s, unified memory" % hw["apple_chip"])
    for g in hw["gpus"]:
        if g["vendor"] == "apple":
            continue
        out("GPU     %s, %s VRAM%s" % (g["name"], _gb(g.get("vram_gb")), "" if g.get("discrete") else " (not used for AI)"))
    if not hw["gpus"] and not hw.get("apple_chip"):
        out("GPU     none usable detected")
    out("Disk    %s free for models (%s)" % (_gb(disk.get("free_gb")), disk.get("path")))


def print_table(result, out=print):
    rows = [("Model", "Tag", "Fit", "Memory", "Download", "Speed", "num_ctx", "num_gpu")]
    for r in result["results"]:
        rows.append((
            r["name"] + (" (MoE)" if r["moe"] else ""),
            r["tag"],
            FIT_LABEL[r["fit"]],
            _gb(r["memory_gb"]),
            _gb(r["download_gb"]),
            "-" if r["fit"] == recommend.FIT_TOO_BIG else "%s ~%d tok/s" % (r["speed"], r["tokens_per_s"]),
            "-" if r["fit"] == recommend.FIT_TOO_BIG else str(r["num_ctx"]),
            "-" if r["fit"] == recommend.FIT_TOO_BIG else ("all" if r["num_gpu"] is None else str(r["num_gpu"])),
        ))
    widths = [max(len(row[i]) for row in rows) for i in range(len(rows[0]))]
    for i, row in enumerate(rows):
        out("  ".join(cell.ljust(widths[j]) for j, cell in enumerate(row)).rstrip())
        if i == 0:
            out("  ".join("-" * w for w in widths))
    b = result["budget"]
    out("")
    out("Usable memory: GPU %s, RAM %s. Speeds are rough estimates. Catalogue updated %s."
        % (_gb(b["gpu_gb"]), _gb(b["ram_gb"]), result["catalog_updated"]))
    if result["best"]:
        out("Best pick: %s  ->  local_ai_setup.py --install %s" % (result["best"]["tag"], result["best"]["tag"]))
    else:
        out("Nothing in this category fits this machine.")


def _progress_printer(stream):
    state = {"last": 0.0, "status": None, "bar": False}

    def emit(event):
        phase = event.get("phase")
        total = event.get("total") or 0
        done = event.get("completed") or 0
        now = time.time()
        if phase in ("pull", "download") and total:
            if now - state["last"] < 0.2 and done < total:
                return
            state["last"] = now
            pct = 100.0 * done / total
            bar = "#" * int(pct / 4)
            stream.write("\r  %-26s %5.1f%%  %s / %s   " % (bar, pct, _gb(done / 1e9), _gb(total / 1e9)))
            stream.flush()
            state["bar"] = True
            return
        status = event.get("status")
        if phase in ("pull", "download") and not status:
            return
        if state["bar"] and phase not in ("pull", "download"):
            stream.write("\n")
            state["bar"] = False
        if status and status != state["status"] and not (state["bar"] and phase == "pull"):
            state["status"] = status
            stream.write("  %s\n" % status)
            stream.flush()

    return emit


def ask(question, assume_yes, inp=input, out=print):
    if assume_yes:
        out(question + " yes (--yes)")
        return True
    try:
        return inp(question + " [y/N] ").strip().lower() in ("y", "yes", "o", "oui")
    except EOFError:
        return False


def cmd_install(args, out=print, inp=input):
    tag = catalog.normalize_tag(args.install)
    model = catalog.get(tag)
    if not model:
        out("Unknown model %s. Run --recommend --use all to see the catalogue." % tag)
        return 2
    client = ollama.Client()
    st = ollama.status(client)
    if not st["installed"]:
        plan = actions.install_plan()
        how = plan.get("command") or "the official installer from %s" % plan["url"]
        out("Ollama is not installed. It will be installed with %s." % how)
        if not ask("Install Ollama now?", args.yes, inp, out):
            out("Cancelled. Install Ollama from https://ollama.com/download and run this again.")
            return 1
        res = actions.install_ollama(_progress_printer(sys.stdout))
        if not res["done"]:
            out("Finish the installer that just opened, then run this command again.")
            return 0
        st = ollama.status(client)
    if not st["running"]:
        out("Starting Ollama...")
        try:
            ollama.start_server()
        except (ollama.OllamaError, OSError) as exc:
            out("Could not start Ollama: %s" % exc)
            return 1
        for _ in range(120):
            if client.is_running():
                break
            time.sleep(0.25)
        else:
            out("Ollama did not answer at %s. Start it yourself (ollama serve) and retry." % client.url)
            return 1
    hw = detect.detect()
    rec = recommend.evaluate(model, hw, max_ctx=args.max_ctx)
    out("%s: %s, ~%s needed, num_ctx=%d%s" % (
        tag, FIT_LABEL[rec["fit"]], _gb(rec["memory_gb"]), rec["num_ctx"],
        "" if rec["num_gpu"] is None else ", num_gpu=%d" % rec["num_gpu"]))
    if rec["fit"] == recommend.FIT_TOO_BIG:
        out("Warning: this model is larger than the memory of this machine. It will probably fail to load.")
        if not ask("Continue anyway?", args.yes, inp, out):
            return 1
    try:
        name = actions.pull_and_configure(rec, _progress_printer(sys.stdout), client)
    except ollama.OllamaError as exc:
        out("Error: %s" % exc)
        return 1
    out("")
    out("Done. Try it:  ollama run %s" % name)
    out("API:           %s/api/chat  (model \"%s\")" % (client.url, name))
    return 0


def load_hardware(path):
    with open(path, "r", encoding="utf-8") as fh:
        hw = json.load(fh)
    for key in ("cpu", "memory", "disk"):
        hw.setdefault(key, {})
    hw.setdefault("gpus", [])
    hw.setdefault("apple_chip", None)
    hw.setdefault("os", {"name": "unknown"})
    return hw


def main(argv=None):
    args = build_parser().parse_args(argv)
    hw_override = None
    if args.hardware:
        try:
            hw_override = load_hardware(args.hardware)
        except (OSError, ValueError) as exc:
            print("Cannot read %s: %s" % (args.hardware, exc))
            return 2
    if args.detect:
        print(json.dumps(hw_override or detect.detect(), indent=2))
        return 0
    if args.recommend:
        hw = hw_override or detect.detect()
        result = recommend.recommend(hw, use=args.use, max_ctx=args.max_ctx, min_tps=args.speed)
        if args.json:
            print(json.dumps(result, indent=2, ensure_ascii=False))
        else:
            describe_hardware(hw)
            print("")
            print_table(result)
        return 0
    if args.install:
        try:
            return cmd_install(args)
        except KeyboardInterrupt:
            print("\nInterrupted.")
            return 130
    from .server import serve
    return serve(port=args.port, open_browser=not args.no_browser, hardware=hw_override)


if __name__ == "__main__":
    sys.exit(main())
