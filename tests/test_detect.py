import os
import unittest
from unittest import mock

from local_ai_setup import detect

FIX = os.path.join(os.path.dirname(__file__), "fixtures")


def fixture(name):
    with open(os.path.join(FIX, name), encoding="utf-8") as fh:
        return fh.read()


class NvidiaTest(unittest.TestCase):
    def test_single_gpu(self):
        gpus = detect.parse_nvidia_smi(fixture("nvidia_smi_rtx3060.txt"))
        self.assertEqual(len(gpus), 1)
        g = gpus[0]
        self.assertEqual(g["vendor"], "nvidia")
        self.assertEqual(g["name"], "NVIDIA GeForce RTX 3060")
        self.assertEqual(g["vram_gb"], 12.0)
        self.assertEqual(g["vram_used_gb"], 0.7)
        self.assertEqual(g["driver"], "560.94")

    def test_two_gpus(self):
        gpus = detect.parse_nvidia_smi(fixture("nvidia_smi_dual_4090.txt"))
        self.assertEqual([g["vram_gb"] for g in gpus], [24.0, 24.0])

    def test_not_available_values(self):
        g = detect.parse_nvidia_smi(fixture("nvidia_smi_na.txt"))[0]
        self.assertIsNone(g["vram_gb"])
        self.assertIsNone(g["driver"])

    def test_garbage(self):
        self.assertEqual(detect.parse_nvidia_smi(""), [])
        self.assertEqual(detect.parse_nvidia_smi(None), [])
        self.assertEqual(detect.parse_nvidia_smi("NVIDIA-SMI has failed"), [])


class RocmTest(unittest.TestCase):
    def test_rocm_json(self):
        g = detect.parse_rocm_smi(fixture("rocm_smi.json"))[0]
        self.assertEqual(g["vendor"], "amd")
        self.assertEqual(g["name"], "Radeon RX 7900 XTX")
        self.assertEqual(g["vram_gb"], 24.0)
        self.assertEqual(g["vram_used_gb"], 1.2)

    def test_bad_json(self):
        self.assertEqual(detect.parse_rocm_smi("not json"), [])
        self.assertEqual(detect.parse_rocm_smi("[]"), [])


class MacTest(unittest.TestCase):
    def test_apple_silicon(self):
        gpus = detect.classify_gpus(detect.parse_system_profiler(fixture("system_profiler_m3pro.json")))
        self.assertEqual(len(gpus), 1)
        g = gpus[0]
        self.assertEqual(g["vendor"], "apple")
        self.assertTrue(g["unified"])
        self.assertEqual(g["gpu_cores"], 18)
        self.assertIsNone(g["vram_gb"])

    def test_intel_mac_with_radeon(self):
        gpus = detect.classify_gpus(detect.parse_system_profiler(fixture("system_profiler_intel_mac.json")))
        by_vendor = {g["vendor"]: g for g in gpus}
        self.assertEqual(by_vendor["amd"]["vram_gb"], 8.0)
        self.assertTrue(by_vendor["amd"]["discrete"])
        self.assertFalse(by_vendor["intel"]["discrete"])
        self.assertEqual(by_vendor["intel"]["vram_gb"], 1.5)

    def test_vm_stat(self):
        avail = detect.parse_vm_stat(fixture("vm_stat.txt"))
        self.assertEqual(avail, (12345 + 300000 + 5000 + 10000) * 16384)
        self.assertIsNone(detect.parse_vm_stat(""))

    def test_apple_fraction(self):
        self.assertEqual(detect.apple_usable_fraction(18), 0.7)
        self.assertEqual(detect.apple_usable_fraction(64), 0.75)


class WindowsTest(unittest.TestCase):
    def test_nvidia_and_igpu(self):
        gpus = detect.classify_gpus(detect.parse_win_video_controllers(fixture("win_video_nvidia_intel.json")))
        names = [g["name"] for g in gpus]
        self.assertNotIn("Microsoft Basic Display Adapter", names)
        nv = [g for g in gpus if g["vendor"] == "nvidia"][0]
        self.assertIsNone(nv["vram_gb"], "saturated 32-bit AdapterRAM must not be trusted")
        self.assertTrue(nv["discrete"])
        intel = [g for g in gpus if g["vendor"] == "intel"][0]
        self.assertFalse(intel["discrete"])

    def test_registry_fixes_vram_over_4gb(self):
        gpus = detect.parse_win_video_controllers(fixture("win_video_amd.json"))
        self.assertEqual(len(gpus), 1, "a single object (not a list) must also parse")
        self.assertIsNone(gpus[0]["vram_gb"])
        detect.merge_win_registry_vram(gpus, [("AMD Radeon RX 7800 XT", 17163091968), ("Other", 1)])
        self.assertEqual(gpus[0]["vram_gb"], 16.0)

    def test_intel_arc_uses_spec_vram(self):
        gpus = detect.classify_gpus(detect.parse_win_video_controllers(fixture("win_video_arc.json")))
        self.assertEqual(gpus[0]["vram_gb"], 16)
        self.assertTrue(gpus[0]["discrete"])
        self.assertEqual(gpus[0]["backend"], "vulkan")

    def test_bad_json(self):
        self.assertEqual(detect.parse_win_video_controllers(""), [])


class LinuxTest(unittest.TestCase):
    def test_meminfo(self):
        mem = detect.parse_meminfo(fixture("meminfo.txt"))
        self.assertEqual(mem, {"total_gb": 15.5, "available_gb": 9.4})

    def test_cpuinfo(self):
        cpu = detect.parse_cpuinfo(fixture("cpuinfo_ryzen.txt"))
        self.assertEqual(cpu["model"], "AMD Ryzen 7 7700X 8-Core Processor")
        self.assertEqual(cpu["physical_cores"], 2)
        self.assertTrue(cpu["avx2"])
        self.assertTrue(cpu["avx512"])

    def test_cpuinfo_empty(self):
        cpu = detect.parse_cpuinfo("")
        self.assertIsNone(cpu["avx2"])
        self.assertIsNone(cpu["model"])

    def test_lspci_arc(self):
        gpus = detect.classify_gpus(detect.parse_lspci(fixture("lspci.txt")))
        self.assertEqual(len(gpus), 2)
        arc = [g for g in gpus if g["discrete"]]
        self.assertEqual(len(arc), 1)
        self.assertEqual(arc[0]["vram_gb"], 16)


class RobustnessTest(unittest.TestCase):
    def test_run_missing_tool(self):
        self.assertIsNone(detect.run(["definitely-not-a-real-tool-xyz"]))

    def test_detect_never_raises_when_tools_fail(self):
        with mock.patch.object(detect, "run", side_effect=RuntimeError("boom")), \
                mock.patch("builtins.open", side_effect=OSError("denied")):
            hw = detect.detect()
        self.assertIn("cpu", hw)
        self.assertIsInstance(hw["gpus"], list)

    def test_detect_shape(self):
        hw = detect.detect()
        for key in ("os", "cpu", "memory", "disk", "gpus", "apple_chip"):
            self.assertIn(key, hw)


if __name__ == "__main__":
    unittest.main()
