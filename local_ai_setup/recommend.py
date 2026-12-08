"""Rank catalogue models for a given machine.

The maths is deliberately simple and documented in the README:

* memory needed = model weights in memory + KV cache for the context + overhead
* "fits" is checked against usable GPU memory (VRAM, or ~70-75 % of unified
  memory on Apple Silicon) and usable system RAM (total minus a reserve for the OS)
* speed is estimated from memory bandwidth / bytes read per token. MoE models
  only read their active experts, which is why they stay fast on CPU.
"""

import math
import re

from . import catalog
from .detect import apple_usable_fraction

FIT_GPU = "gpu"
FIT_SPLIT = "split"
FIT_CPU = "cpu"
FIT_TOO_BIG = "too_big"

BASE_CTX = 4096            # context at which catalogue usage_gb is measured
MIN_CTX = 2048
CTX_STEPS = (2048, 4096, 8192, 16384, 32768, 65536, 131072, 262144)
CTX_CAP = {FIT_GPU: 32768, FIT_SPLIT: 16384, FIT_CPU: 8192}
OVERHEAD = 1.10            # runtime buffers on top of the weights when usage is unknown
GPU_RESERVE_GB = 0.6       # desktop / driver use of VRAM
CPU_BANDWIDTH_GBS = 50.0   # typical dual-channel DDR4/DDR5 desktop or laptop
EFFICIENCY = 0.55          # share of theoretical bandwidth reached in practice
SPLIT_PENALTY = 0.8        # GPU/CPU hand-offs cost something on every token
MAX_TOKS = 150.0           # never promise more than this, whatever the bandwidth maths says
TARGET_TOKS = 15.0         # default speed target: below this a chat starts to feel slow

# Approximate memory bandwidth (GB/s). Unknown cards fall back to the vendor default.
GPU_BANDWIDTH = [
    (r"rtx\s*5090", 1792), (r"rtx\s*5080", 960), (r"rtx\s*5070\s*ti", 896), (r"rtx\s*5070", 672),
    (r"rtx\s*5060\s*ti", 448), (r"rtx\s*5060", 448),
    (r"rtx\s*4090", 1008), (r"rtx\s*4080", 717), (r"rtx\s*4070\s*ti", 504), (r"rtx\s*4070", 504),
    (r"rtx\s*4060\s*ti", 288), (r"rtx\s*4060", 272),
    (r"rtx\s*3090", 936), (r"rtx\s*3080", 760), (r"rtx\s*3070", 448), (r"rtx\s*3060\s*ti", 448),
    (r"rtx\s*3060", 360), (r"rtx\s*2080", 448), (r"rtx\s*2070", 448), (r"rtx\s*2060", 336),
    (r"gtx\s*1080", 320), (r"gtx\s*1070", 256), (r"gtx\s*1660", 192), (r"gtx\s*1650", 128),
    (r"a100", 1555), (r"h100", 2000), (r"l40", 864), (r"a6000", 768), (r"a4000", 448),
    (r"rx\s*9070", 640), (r"rx\s*7900\s*xtx", 960), (r"rx\s*7900", 800), (r"rx\s*7800", 624),
    (r"rx\s*7700", 432), (r"rx\s*7600", 288), (r"rx\s*6900", 512), (r"rx\s*6800", 512),
    (r"rx\s*6700", 384), (r"rx\s*6600", 224),
    (r"arc.*b580", 456), (r"arc.*b570", 380), (r"arc.*a770", 560), (r"arc.*a750", 512), (r"arc.*a380", 186),
]
VENDOR_BANDWIDTH = {"nvidia": 400, "amd": 400, "intel": 300}
APPLE_BANDWIDTH = {
    "M1": 68, "M1 Pro": 200, "M1 Max": 400, "M1 Ultra": 800,
    "M2": 100, "M2 Pro": 200, "M2 Max": 400, "M2 Ultra": 800,
    "M3": 100, "M3 Pro": 150, "M3 Max": 400, "M3 Ultra": 819,
    "M4": 120, "M4 Pro": 273, "M4 Max": 546,
    "M5": 153,
}


# ---------------------------------------------------------------- machine budget

def gpu_bandwidth(gpu):
    name = (gpu.get("name") or "").lower()
    for pattern, bw in GPU_BANDWIDTH:
        if re.search(pattern, name):
            return float(bw)
    return float(VENDOR_BANDWIDTH.get(gpu.get("vendor"), 300))


def machine_budget(hw):
    """Return usable memory and bandwidth for inference.

    {"gpu_gb", "ram_gb", "gpu_bw", "cpu_bw", "unified", "gpu_label", "notes": [...]}
    """
    mem = (hw or {}).get("memory") or {}
    cpu = (hw or {}).get("cpu") or {}
    total = mem.get("total_gb") or 0.0
    notes = []
    if not total:
        notes.append("ram_unknown")
        total = 8.0  # conservative guess so we still say something useful
    reserve = max(2.0, total * 0.2)
    ram_gb = max(0.0, total - reserve)

    cpu_bw = CPU_BANDWIDTH_GBS
    if cpu.get("arch") == "x86_64" and cpu.get("avx2") is False:
        # Measured on a Xeon E5-2690 (no AVX2, DDR3): about 15 GB/s effective.
        cpu_bw *= 0.5
        notes.append("no_avx2")

    chip = hw.get("apple_chip")
    if chip or cpu.get("apple_silicon"):
        frac = apple_usable_fraction(total)
        bw = None
        for name in sorted(APPLE_BANDWIDTH, key=len, reverse=True):
            if chip and chip.startswith(name):
                bw = APPLE_BANDWIDTH[name]
                break
        return {"gpu_gb": round(total * frac, 1), "ram_gb": round(ram_gb, 1),
                "gpu_bw": float(bw or 100), "cpu_bw": float(bw or 100) * 0.5,
                "unified": True, "gpu_label": "Apple %s" % (chip or "Silicon"), "gpu_count": 1,
                "notes": notes}

    usable = [g for g in hw.get("gpus") or [] if g.get("discrete") and g.get("vram_gb")]
    if not usable:
        return {"gpu_gb": 0.0, "ram_gb": round(ram_gb, 1), "gpu_bw": 0.0, "cpu_bw": cpu_bw,
                "unified": False, "gpu_label": None, "gpu_count": 0, "notes": notes}
    # Ollama splits a model across GPUs of one vendor. Use the vendor with most VRAM.
    by_vendor = {}
    for g in usable:
        by_vendor.setdefault(g["vendor"], []).append(g)
    vendor, group = max(by_vendor.items(), key=lambda kv: sum(g["vram_gb"] for g in kv[1]))
    vram = sum(g["vram_gb"] for g in group)
    gpu_gb = max(0.0, vram * 0.95 - GPU_RESERVE_GB * len(group))
    bw = min(gpu_bandwidth(g) for g in group)
    if vendor == "intel":
        notes.append("intel_vulkan")
    if vendor == "amd" and group[0].get("backend") == "vulkan":
        notes.append("amd_vulkan")
    label = group[0]["name"] if len(group) == 1 else "%d x %s" % (len(group), group[0]["name"])
    return {"gpu_gb": round(gpu_gb, 1), "ram_gb": round(ram_gb, 1), "gpu_bw": bw, "cpu_bw": cpu_bw,
            "unified": False, "gpu_label": label, "gpu_count": len(group), "notes": notes}


# ---------------------------------------------------------------- per-model maths

def base_memory_gb(model):
    """Memory at BASE_CTX: catalogue usage if known, else weights + overhead + KV."""
    if model.get("usage_gb"):
        return float(model["usage_gb"])
    return model["download_gb"] * OVERHEAD + kv_gb(model, BASE_CTX)


def kv_gb(model, ctx):
    return model["kv_gb_per_1k"] * ctx / 1024.0


def memory_needed_gb(model, ctx):
    """Total memory for ``ctx`` tokens of context."""
    return base_memory_gb(model) + kv_gb(model, max(0, ctx - BASE_CTX))


def _step_down(ctx):
    best = MIN_CTX
    for s in CTX_STEPS:
        if s <= ctx:
            best = s
    return best


def classify(model, budget):
    need = memory_needed_gb(model, BASE_CTX)
    gpu, ram = budget["gpu_gb"], budget["ram_gb"]
    if gpu > 0 and need <= gpu:
        return FIT_GPU
    if budget["unified"]:
        # The GPU can only see part of unified memory; the rest runs on the CPU cores.
        return FIT_SPLIT if need <= ram else FIT_TOO_BIG
    if gpu > 0 and need <= gpu + ram:
        return FIT_SPLIT
    if gpu <= 0 and need <= ram:
        return FIT_CPU
    return FIT_TOO_BIG


def choose_num_ctx(model, budget, fit, cap=None):
    """Largest standard context that still fits in the memory left over."""
    if fit == FIT_TOO_BIG:
        return MIN_CTX
    cap = cap or CTX_CAP[fit]
    if "embeddings" in model["uses"]:
        cap = model["max_ctx"]
    if fit == FIT_GPU:
        room = budget["gpu_gb"]
    elif budget["unified"]:
        room = budget["ram_gb"]
    else:
        room = budget["gpu_gb"] + budget["ram_gb"]
    spare = room - memory_needed_gb(model, BASE_CTX)
    extra_tokens = spare / model["kv_gb_per_1k"] * 1024 if model["kv_gb_per_1k"] > 0 else 10 ** 9
    ctx = BASE_CTX + max(0.0, extra_tokens)
    if spare < 0:
        ctx = MIN_CTX
    return int(min(_step_down(ctx), cap, model["max_ctx"]))


def choose_num_gpu(model, budget, fit, num_ctx):
    """Layers to offload. None = let Ollama put everything on the GPU."""
    if fit == FIT_GPU:
        return None
    if budget["gpu_gb"] <= 0 or fit == FIT_TOO_BIG:
        return 0
    layers = model["layers"] + 1  # Ollama counts the output layer too
    weights = memory_needed_gb(model, BASE_CTX) - kv_gb(model, BASE_CTX)
    per_layer = weights / layers
    kv_on_gpu = kv_gb(model, num_ctx)  # KV follows the layers; assume worst case on GPU
    free = budget["gpu_gb"] - kv_on_gpu * 0.5 - 0.5  # compute buffers
    return int(max(0, min(layers, math.floor(free / per_layer))))


def estimate_tokens_per_second(model, budget, fit, num_gpu=None):
    weights = model["download_gb"]
    active = weights * float(model["active_b"]) / float(model["params_b"])
    if model.get("slow_without_avx2") and "no_avx2" in budget.get("notes", ()) and fit != FIT_GPU:
        active *= 2.0
    if fit == FIT_GPU:
        return EFFICIENCY * budget["gpu_bw"] / active
    if fit in (FIT_CPU, FIT_TOO_BIG) or budget["gpu_gb"] <= 0:
        return EFFICIENCY * budget["cpu_bw"] / active
    layers = model["layers"] + 1
    gpu_share = budget["gpu_gb"] / memory_needed_gb(model, BASE_CTX) if budget["unified"] \
        else (num_gpu if num_gpu is not None else layers) / float(layers)
    gpu_share = max(0.0, min(1.0, gpu_share))
    seconds = active * gpu_share / budget["gpu_bw"] + active * (1 - gpu_share) / budget["cpu_bw"]
    return SPLIT_PENALTY * EFFICIENCY / seconds


def _cap(tps):
    # Small models become compute-bound well before memory bandwidth runs out.
    return min(tps, MAX_TOKS)


def speed_class(tps):
    if tps >= 30:
        return "fast"
    if tps >= 12:
        return "good"
    if tps >= 5:
        return "usable"
    return "slow"


def evaluate(model, hw, budget=None, max_ctx=None):
    budget = budget or machine_budget(hw)
    fit = classify(model, budget)
    num_ctx = choose_num_ctx(model, budget, fit, cap=max_ctx)
    num_gpu = choose_num_gpu(model, budget, fit, num_ctx)
    tps = _cap(estimate_tokens_per_second(model, budget, fit, num_gpu))
    disk = ((hw or {}).get("disk") or {}).get("free_gb")
    return {
        "tag": model["tag"],
        "name": model["name"],
        "uses": model["uses"],
        "moe": model.get("moe", False),
        "params_b": model["params_b"],
        "active_b": model["active_b"],
        "download_gb": model["download_gb"],
        "memory_gb": round(memory_needed_gb(model, num_ctx), 1),
        "fit": fit,
        "num_ctx": num_ctx,
        "num_gpu": num_gpu,
        "tokens_per_s": round(tps, 1),
        "speed": speed_class(tps),
        "disk_ok": disk is None or disk >= model["download_gb"] + 1,
        "quality": model["quality"],
        "note": model.get("note", {}),
        "max_ctx": model["max_ctx"],
    }


def _sort_key(r, min_tps=TARGET_TOKS):
    """Sorted descending: models that fit, then enough disk, then those that reach
    the speed target, then quality. Models that do not fit are listed smallest first."""
    fits = r["fit"] != FIT_TOO_BIG
    return (
        fits,
        r["disk_ok"],
        fits and r["tokens_per_s"] >= min_tps,
        r["quality"] if fits else -r["memory_gb"],
        r["tokens_per_s"],
    )


def recommend(hw, use=None, models=None, max_ctx=None, min_tps=TARGET_TOKS):
    """Return {"budget", "best", "results"} for a machine and a use-case filter.

    ``use`` is one of catalog.USES or None/"all". Embedding models only appear
    when asked for, they are not chat models.
    """
    models = models if models is not None else catalog.models()
    budget = machine_budget(hw)
    if use in (None, "", "all"):
        pool = [m for m in models if "embeddings" not in m["uses"]]
    else:
        pool = [m for m in models if use in m["uses"]]
    results = sorted((evaluate(m, hw, budget, max_ctx) for m in pool),
                     key=lambda r: _sort_key(r, min_tps), reverse=True)
    # With no filter, the headline pick is a general chat model, not a coding-only variant.
    candidates = [r for r in results if "chat" in r["uses"]] if use in (None, "", "all") else results
    best = candidates[0] if candidates and candidates[0]["fit"] != FIT_TOO_BIG else None
    return {"budget": budget, "best": best, "results": results, "use": use or "all",
            "catalog_updated": catalog.last_updated()}


def custom_model_name(tag):
    """'qwen3.5:latest' -> 'qwen3.5-local:latest'."""
    base, _, version = catalog.normalize_tag(tag).partition(":")
    base = base.split("/")[-1]
    return "%s-local:%s" % (base, version or "latest")


def model_parameters(rec):
    params = {"num_ctx": rec["num_ctx"]}
    if rec.get("num_gpu") is not None:
        params["num_gpu"] = rec["num_gpu"]
    return params
