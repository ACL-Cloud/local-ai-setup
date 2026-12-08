"""Hardware profiles shared by tests (same shape as ``--detect`` output)."""


def machine(ram, gpus=(), chip=None, avx2=True, disk=500):
    apple = chip is not None
    return {
        "os": {"name": "macOS" if apple else "Linux"},
        "cpu": {"model": "test", "arch": "arm64" if apple else "x86_64", "avx2": None if apple else avx2,
                "avx512": False, "apple_silicon": apple, "physical_cores": 8, "logical_cores": 16},
        "memory": {"total_gb": ram, "available_gb": ram * 0.7 if ram else None},
        "disk": {"free_gb": disk, "path": "/tmp"},
        "gpus": [{"vendor": v, "name": n, "vram_gb": g, "discrete": True, "unified": False} for v, n, g in gpus],
        "apple_chip": chip,
    }


LAPTOP_8GB = machine(8)
RTX3060_16GB = machine(16, [("nvidia", "NVIDIA GeForce RTX 3060", 12)])
RTX4090_32GB = machine(32, [("nvidia", "NVIDIA GeForce RTX 4090", 24)])
M3PRO_18GB = machine(18, chip="M3 Pro")
CPU_64GB = machine(64)
