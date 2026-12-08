"""Hardware detection for Windows, macOS and Linux.

Every probe is wrapped: a missing tool, a permission error or an odd output
gives "unknown" (None) for that field, never an exception. The ``parse_*``
functions are pure and take the raw text of a command so they can be tested
with fixtures.
"""

import json
import os
import platform
import re
import shutil
import subprocess
import sys

GB = 1024 ** 3
MB = 1024 ** 2

# Intel Arc cards: VRAM is not exposed in a portable way on Linux, so use the spec sheet.
INTEL_ARC_VRAM_GB = {
    "b580": 12, "b570": 10, "a770": 16, "a750": 8, "a580": 8, "a380": 6, "a310": 4,
    "a770m": 16, "a730m": 12, "a550m": 8, "a370m": 4, "a350m": 4,
}

# Windows display adapter class key (registry).
_DISPLAY_CLASS_KEY = r"SYSTEM\CurrentControlSet\Control\Class\{4d36e968-e325-11ce-bfc1-08002be10318}"


# ---------------------------------------------------------------- helpers

def run(cmd, timeout=8):
    """Run a command, return stdout text or None. Never raises."""
    try:
        exe = shutil.which(cmd[0])
        if not exe:
            return None
        kwargs = {}
        if os.name == "nt":
            kwargs["creationflags"] = 0x08000000  # CREATE_NO_WINDOW
        out = subprocess.run(
            [exe] + list(cmd[1:]),
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            stdin=subprocess.DEVNULL,
            timeout=timeout,
            **kwargs
        )
        if out.returncode != 0:
            return None
        return out.stdout.decode("utf-8", "replace")
    except Exception:
        return None


def _safe(fn, default=None):
    try:
        return fn()
    except Exception:
        return default


def _read(path):
    with open(path, "r", encoding="utf-8", errors="replace") as fh:
        return fh.read()


def _round(x, nd=1):
    return None if x is None else round(float(x), nd)


def _num(text):
    """Parse a number out of a string like '12288', '12288 MiB', '[N/A]'."""
    if text is None:
        return None
    m = re.search(r"-?\d+(?:\.\d+)?", str(text).replace(",", ""))
    return float(m.group(0)) if m else None


# ---------------------------------------------------------------- parsers

def parse_nvidia_smi(text):
    """Parse ``nvidia-smi --query-gpu=name,memory.total,memory.used,driver_version
    --format=csv,noheader,nounits``. Memory is in MiB."""
    gpus = []
    for line in (text or "").splitlines():
        parts = [p.strip() for p in line.split(",")]
        if len(parts) < 2 or not parts[0]:
            continue
        total = _num(parts[1])
        used = _num(parts[2]) if len(parts) > 2 else None
        gpus.append({
            "vendor": "nvidia",
            "name": parts[0],
            "vram_gb": _round(total * MB / GB, 1) if total else None,
            "vram_used_gb": _round(used * MB / GB, 1) if used is not None else None,
            "driver": parts[3] if len(parts) > 3 and parts[3] not in ("", "[N/A]") else None,
            "unified": False,
            "backend": "cuda",
        })
    return gpus


def parse_rocm_smi(text):
    """Parse ``rocm-smi --showproductname --showmeminfo vram --json``."""
    try:
        data = json.loads(text or "")
    except ValueError:
        return []
    gpus = []
    if not isinstance(data, dict):
        return gpus
    for key in sorted(data):
        card = data[key]
        if not key.lower().startswith("card") or not isinstance(card, dict):
            continue
        name = None
        for k in ("Card Series", "Card series", "Card SKU", "Card Model", "Device Name"):
            v = card.get(k)
            if v and str(v).strip() and str(v).strip().upper() != "N/A":
                name = str(v).strip()
                break
        total = used = None
        for k, v in card.items():
            kl = k.lower()
            if "vram total memory" in kl and "used" not in kl:
                total = _num(v)
            elif "vram total used memory" in kl:
                used = _num(v)
        gpus.append({
            "vendor": "amd",
            "name": name or "AMD GPU",
            "vram_gb": _round(total / GB, 1) if total else None,
            "vram_used_gb": _round(used / GB, 1) if used is not None else None,
            "driver": None,
            "unified": False,
            "backend": "rocm",
        })
    return gpus


def parse_system_profiler(text):
    """Parse ``system_profiler SPDisplaysDataType -json`` (macOS)."""
    try:
        data = json.loads(text or "")
    except ValueError:
        return []
    gpus = []
    for item in (data or {}).get("SPDisplaysDataType", []) or []:
        name = item.get("sppci_model") or item.get("_name") or "GPU"
        vendor_raw = (item.get("spdisplays_vendor") or "").lower()
        bus = (item.get("sppci_bus") or "").lower()
        apple = "apple" in vendor_raw or "apple" in name.lower() or bus == "spdisplays_builtin" and name.lower().startswith("apple")
        vram = None
        for k in ("spdisplays_vram", "spdisplays_vram_shared", "_spdisplays_vram"):
            if item.get(k):
                val = _num(item[k])
                if val is not None:
                    vram = val if "gb" in str(item[k]).lower() else val / 1024.0
                    break
        cores = _safe(lambda: int(_num(item.get("sppci_cores"))))
        if apple:
            vendor = "apple"
        elif "nvidia" in vendor_raw or "nvidia" in name.lower():
            vendor = "nvidia"
        elif re.search(r"(^|_)(amd|ati)$", vendor_raw) or "radeon" in name.lower():
            vendor = "amd"
        elif "intel" in vendor_raw or "intel" in name.lower():
            vendor = "intel"
        else:
            vendor = "other"
        gpus.append({
            "vendor": vendor,
            "name": name,
            "vram_gb": None if apple else _round(vram, 1),
            "vram_used_gb": None,
            "driver": None,
            "unified": apple,
            "backend": "metal" if apple else None,
            "gpu_cores": cores,
        })
    return gpus


def parse_win_video_controllers(text):
    """Parse ``Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM,
    DriverVersion,PNPDeviceID | ConvertTo-Json``. AdapterRAM is a 32-bit field and
    caps at 4 GB; the registry value qwMemorySize fixes that (see merge_win_registry_vram)."""
    try:
        data = json.loads(text or "")
    except ValueError:
        return []
    if isinstance(data, dict):
        data = [data]
    gpus = []
    for item in data or []:
        if not isinstance(item, dict):
            continue
        name = (item.get("Name") or "").strip()
        if not name:
            continue
        low = name.lower()
        if "microsoft basic" in low or "remote display" in low or "virtual" in low or "parsec" in low:
            continue
        pnp = (item.get("PNPDeviceID") or "").upper()
        if "VEN_10DE" in pnp or "nvidia" in low:
            vendor = "nvidia"
        elif "VEN_1002" in pnp or "amd" in low or "radeon" in low:
            vendor = "amd"
        elif "VEN_8086" in pnp or "intel" in low:
            vendor = "intel"
        else:
            vendor = "other"
        ram = item.get("AdapterRAM")
        vram = None
        if isinstance(ram, (int, float)) and ram > 0:
            vram = ram / GB
            if ram >= 0xFFF00000:  # saturated 32-bit value, real size unknown here
                vram = None
        gpus.append({
            "vendor": vendor,
            "name": name,
            "vram_gb": _round(vram, 1),
            "vram_used_gb": None,
            "driver": item.get("DriverVersion"),
            "unified": False,
            "backend": None,
        })
    return gpus


def merge_win_registry_vram(gpus, registry):
    """``registry`` is a list of (DriverDesc, qwMemorySize bytes). Fill in real VRAM."""
    for g in gpus:
        for desc, size in registry or []:
            if desc and size and desc.strip().lower() == g["name"].strip().lower():
                g["vram_gb"] = _round(size / GB, 1)
    return gpus


def parse_lspci(text):
    """Parse ``lspci -mm`` lines for display controllers (Linux fallback)."""
    gpus = []
    for line in (text or "").splitlines():
        parts = re.findall(r'"([^"]*)"', line)
        if len(parts) < 3:
            continue
        cls, vendor_name, device = parts[0], parts[1], parts[2]
        if not re.search(r"VGA|3D|Display", cls, re.I):
            continue
        vl = vendor_name.lower()
        if "nvidia" in vl:
            vendor = "nvidia"
        elif re.search(r"\b(amd|ati)\b|advanced micro", vl):
            vendor = "amd"
        elif "intel" in vl:
            vendor = "intel"
        else:
            vendor = "other"
        gpus.append({"vendor": vendor, "name": device.strip(), "vram_gb": None,
                     "vram_used_gb": None, "driver": None, "unified": False, "backend": None})
    return gpus


def parse_meminfo(text):
    vals = {}
    for line in (text or "").splitlines():
        m = re.match(r"(\w+):\s+(\d+)\s*kB", line)
        if m:
            vals[m.group(1)] = int(m.group(2)) * 1024
    total = vals.get("MemTotal")
    avail = vals.get("MemAvailable")
    if avail is None and total is not None:
        avail = vals.get("MemFree", 0) + vals.get("Cached", 0) + vals.get("Buffers", 0)
    return {"total_gb": _round(total / GB, 1) if total else None,
            "available_gb": _round(avail / GB, 1) if avail is not None else None}


def parse_cpuinfo(text):
    model = None
    flags = set()
    cores = set()
    phys = "0"
    for line in (text or "").splitlines():
        if ":" not in line:
            continue
        k, v = [s.strip() for s in line.split(":", 1)]
        if k in ("model name", "Model", "Hardware") and not model:
            model = v
        elif k in ("flags", "Features") and not flags:
            flags = set(v.split())
        elif k == "physical id":
            phys = v
        elif k == "core id":
            cores.add((phys, v))
    return {
        "model": model,
        "physical_cores": len(cores) or None,
        "avx2": "avx2" in flags if flags else None,
        "avx512": "avx512f" in flags if flags else None,
    }


def parse_vm_stat(text):
    """Return available bytes from macOS ``vm_stat`` output."""
    page = 4096
    m = re.search(r"page size of (\d+) bytes", text or "")
    if m:
        page = int(m.group(1))
    pages = 0
    found = False
    for key in ("Pages free", "Pages inactive", "Pages speculative", "Pages purgeable"):
        m = re.search(re.escape(key) + r":\s+(\d+)", text or "")
        if m:
            pages += int(m.group(1))
            found = True
    return pages * page if found else None


def apple_usable_fraction(total_gb):
    """Share of unified memory macOS lets the GPU use (Metal working set)."""
    if not total_gb:
        return 0.7
    return 0.75 if total_gb >= 36 else 0.7


# ---------------------------------------------------------------- probes

def _cpu_linux():
    info = parse_cpuinfo(_safe(lambda: _read("/proc/cpuinfo"), ""))
    if not info["model"]:
        out = run(["lscpu"])
        m = re.search(r"Model name:\s*(.+)", out or "")
        if m:
            info["model"] = m.group(1).strip()
    return info


def _cpu_macos():
    brand = (run(["sysctl", "-n", "machdep.cpu.brand_string"]) or "").strip() or None
    phys = _safe(lambda: int((run(["sysctl", "-n", "hw.physicalcpu"]) or "").strip()))
    feats = ((run(["sysctl", "-n", "machdep.cpu.leaf7_features"]) or "") + " " +
             (run(["sysctl", "-n", "machdep.cpu.features"]) or "")).upper()
    arm = platform.machine().lower() in ("arm64", "aarch64") or (run(["sysctl", "-n", "hw.optional.arm64"]) or "").strip() == "1"
    return {
        "model": brand,
        "physical_cores": phys,
        "avx2": None if arm else ("AVX2" in feats if feats.strip() else None),
        "avx512": None if arm else ("AVX512F" in feats if feats.strip() else None),
    }


def _cpu_windows():
    info = {"model": None, "physical_cores": None, "avx2": None, "avx512": None}
    try:
        import winreg  # noqa: WPS433
        key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
        info["model"] = winreg.QueryValueEx(key, "ProcessorNameString")[0].strip()
    except Exception:
        pass
    try:
        import ctypes
        k32 = ctypes.windll.kernel32
        if platform.machine().lower() in ("amd64", "x86_64", "x86"):
            info["avx2"] = bool(k32.IsProcessorFeaturePresent(40))     # PF_AVX2_INSTRUCTIONS_AVAILABLE
            info["avx512"] = bool(k32.IsProcessorFeaturePresent(41))   # PF_AVX512F_INSTRUCTIONS_AVAILABLE
    except Exception:
        pass
    out = run(["powershell", "-NoProfile", "-Command",
               "(Get-CimInstance Win32_Processor | Measure-Object -Property NumberOfCores -Sum).Sum"])
    info["physical_cores"] = _safe(lambda: int(_num(out)))
    return info


def detect_cpu(system=None):
    system = system or platform.system()
    probe = {"Linux": _cpu_linux, "Darwin": _cpu_macos, "Windows": _cpu_windows}.get(system)
    info = _safe(probe, None) if probe else None
    info = info or {"model": None, "physical_cores": None, "avx2": None, "avx512": None}
    arch = platform.machine().lower()
    info["arch"] = {"amd64": "x86_64", "aarch64": "arm64"}.get(arch, arch) or None
    info["logical_cores"] = os.cpu_count()
    info["apple_silicon"] = system == "Darwin" and info["arch"] == "arm64"
    if not info.get("model"):
        info["model"] = platform.processor() or None
    return info


def detect_memory(system=None):
    system = system or platform.system()
    if system == "Linux":
        return parse_meminfo(_safe(lambda: _read("/proc/meminfo"), ""))
    if system == "Darwin":
        total = _safe(lambda: int((run(["sysctl", "-n", "hw.memsize"]) or "").strip()))
        avail = parse_vm_stat(run(["vm_stat"]))
        return {"total_gb": _round(total / GB, 1) if total else None,
                "available_gb": _round(avail / GB, 1) if avail else None}
    if system == "Windows":
        def win():
            import ctypes

            class MEMORYSTATUSEX(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("sullAvailExtendedVirtual", ctypes.c_ulonglong)]
            st = MEMORYSTATUSEX()
            st.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
            return {"total_gb": _round(st.ullTotalPhys / GB, 1), "available_gb": _round(st.ullAvailPhys / GB, 1)}
        return _safe(win, {"total_gb": None, "available_gb": None})
    return {"total_gb": None, "available_gb": None}


def ollama_models_dir():
    env = os.environ.get("OLLAMA_MODELS")
    if env:
        return env
    if platform.system() == "Linux" and os.path.isdir("/usr/share/ollama/.ollama/models"):
        return "/usr/share/ollama/.ollama/models"
    return os.path.join(os.path.expanduser("~"), ".ollama", "models")


def detect_disk():
    path = ollama_models_dir()
    probe = path
    while probe and not os.path.exists(probe):
        parent = os.path.dirname(probe)
        if parent == probe:
            break
        probe = parent
    usage = _safe(lambda: shutil.disk_usage(probe or os.path.expanduser("~")))
    return {"path": path, "free_gb": _round(usage.free / GB, 1) if usage else None}


def _win_registry_vram():
    out = []
    try:
        import winreg
        root = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, _DISPLAY_CLASS_KEY)
        i = 0
        while True:
            try:
                sub = winreg.EnumKey(root, i)
            except OSError:
                break
            i += 1
            if not re.match(r"^\d{4}$", sub):
                continue
            try:
                k = winreg.OpenKey(root, sub)
                desc = winreg.QueryValueEx(k, "DriverDesc")[0]
                size = None
                for name in ("HardwareInformation.qwMemorySize", "HardwareInformation.MemorySize"):
                    try:
                        val = winreg.QueryValueEx(k, name)[0]
                        if isinstance(val, bytes):
                            val = int.from_bytes(val[:8], "little")
                        size = int(val)
                        break
                    except OSError:
                        continue
                if size:
                    out.append((desc, size))
            except OSError:
                continue
    except Exception:
        pass
    return out


def _linux_sysfs_amd():
    """amdgpu exposes VRAM in sysfs; works without rocm-smi."""
    gpus = []
    base = "/sys/class/drm"
    for card in sorted(_safe(lambda: os.listdir(base), []) or []):
        if not re.match(r"^card\d+$", card):
            continue
        dev = os.path.join(base, card, "device")
        vendor = _safe(lambda: _read(os.path.join(dev, "vendor")).strip())
        if vendor != "0x1002":
            continue
        total = _safe(lambda: int(_read(os.path.join(dev, "mem_info_vram_total")).strip()))
        used = _safe(lambda: int(_read(os.path.join(dev, "mem_info_vram_used")).strip()))
        if not total:
            continue
        gpus.append({"vendor": "amd", "name": "AMD GPU (%s)" % card, "vram_gb": _round(total / GB, 1),
                     "vram_used_gb": _round(used / GB, 1) if used is not None else None,
                     "driver": "amdgpu", "unified": False, "backend": "rocm"})
    return gpus


def intel_arc_vram(name):
    low = (name or "").lower()
    if "arc" not in low:
        return None
    for model, gb in sorted(INTEL_ARC_VRAM_GB.items(), key=lambda kv: -len(kv[0])):
        if re.search(r"\b" + model + r"\b", low):
            return gb
    return None


def classify_gpus(gpus):
    """Mark which GPUs are useful for inference and fill Intel Arc VRAM."""
    for g in gpus:
        low = g["name"].lower()
        if g["vendor"] == "intel":
            if "arc" in low and not re.search(r"arc\(tm\) graphics$|arc graphics$", low):
                spec = intel_arc_vram(g["name"])
                if spec and (g.get("vram_gb") or 0) < spec:
                    g["vram_gb"] = spec  # AdapterRAM under-reports; trust the spec sheet
                g["backend"] = "vulkan"
                g["discrete"] = True
            else:
                g["discrete"] = False
        elif g["vendor"] == "apple":
            g["discrete"] = False
        elif g["vendor"] == "amd" and g.get("vram_gb") is not None and g["vram_gb"] < 2:
            g["discrete"] = False  # APU with a small carve-out
        else:
            g["discrete"] = g["vendor"] in ("nvidia", "amd")
        if g["vendor"] == "amd" and not g.get("backend"):
            g["backend"] = "rocm" if platform.system() == "Linux" else "vulkan"
        if g["vendor"] == "nvidia":
            g["backend"] = "cuda"
    return gpus


def detect_gpus(system=None):
    system = system or platform.system()
    gpus = []
    nv = run(["nvidia-smi", "--query-gpu=name,memory.total,memory.used,driver_version",
              "--format=csv,noheader,nounits"])
    gpus.extend(_safe(lambda: parse_nvidia_smi(nv), []) or [])

    if system == "Linux":
        amd = _safe(lambda: parse_rocm_smi(run(["rocm-smi", "--showproductname", "--showmeminfo", "vram", "--json"])), [])
        if not amd:
            amd = _safe(_linux_sysfs_amd, [])
        gpus.extend(amd or [])
        pci = _safe(lambda: parse_lspci(run(["lspci", "-mm"])), []) or []
        have = {g["vendor"] for g in gpus}
        amd_names = [p for p in pci if p["vendor"] == "amd"]
        for g in gpus:  # give sysfs-detected AMD cards a real name
            if g["vendor"] == "amd" and g["name"].startswith("AMD GPU (") and amd_names:
                g["name"] = amd_names.pop(0)["name"]
        gpus.extend(p for p in pci if p["vendor"] not in have)
    elif system == "Darwin":
        prof = _safe(lambda: parse_system_profiler(run(["system_profiler", "SPDisplaysDataType", "-json"], timeout=20)), []) or []
        have_nv = any(g["vendor"] == "nvidia" for g in gpus)
        gpus.extend(g for g in prof if not (have_nv and g["vendor"] == "nvidia"))
    elif system == "Windows":
        ps = run(["powershell", "-NoProfile", "-Command",
                  "Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM,DriverVersion,PNPDeviceID | ConvertTo-Json -Compress"], timeout=20)
        win = _safe(lambda: parse_win_video_controllers(ps), []) or []
        win = merge_win_registry_vram(win, _safe(_win_registry_vram, []))
        have_nv = any(g["vendor"] == "nvidia" for g in gpus)
        gpus.extend(g for g in win if not (have_nv and g["vendor"] == "nvidia"))
    return classify_gpus(gpus)


def detect_apple_chip(cpu):
    if not cpu.get("apple_silicon"):
        return None
    m = re.search(r"Apple (M\d+(?: (?:Pro|Max|Ultra))?)", cpu.get("model") or "")
    return m.group(1) if m else (cpu.get("model") or "Apple Silicon")


def detect():
    """Return a JSON-serialisable description of this machine."""
    system = platform.system()
    cpu = _safe(lambda: detect_cpu(system), {}) or {}
    mem = _safe(lambda: detect_memory(system), {}) or {"total_gb": None, "available_gb": None}
    gpus = _safe(lambda: detect_gpus(system), []) or []
    os_name = {"Darwin": "macOS", "Windows": "Windows", "Linux": "Linux"}.get(system, system or "unknown")
    version = _safe(platform.mac_ver, ("",))[0] if system == "Darwin" else _safe(platform.release, "")
    return {
        "os": {"name": os_name, "version": version or None, "python": sys.version.split()[0]},
        "cpu": cpu,
        "memory": mem,
        "disk": _safe(detect_disk, {"path": None, "free_gb": None}),
        "gpus": gpus,
        "apple_chip": _safe(lambda: detect_apple_chip(cpu)),
    }
