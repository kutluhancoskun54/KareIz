"""System-wide Windows counters only. No process enumeration."""
import ctypes as c
import os
from pathlib import Path

U = c.c_uint32
P = c.c_void_p
ref = c.byref


class Value(c.Structure):
    _fields_ = [('status', U), ('value', c.c_double)]


COUNTERS = {
    'cpu_pct': r'\Processor Information(_Total)\% Processor Time',
    'system_pct': r'\Process(System)\% Processor Time',
    'dpc_pct': r'\Processor Information(_Total)\% DPC Time',
    'isr_pct': r'\Processor Information(_Total)\% Interrupt Time',
    'free_MiB': r'\Memory\Available MBytes',
    'commit_pct': r'\Memory\% Committed Bytes In Use',
}
GPU = {
    'gpu_pct': ('UtilizationRates', (), U * 2),
    'gpu_C': ('Temperature', (0,), U),
    'vram_MiB': ('MemoryInfo', (), c.c_uint64 * 3),
    'pcie_width': ('CurrPcieLinkWidth', (), U),
}


class Sensors:
    def __init__(self):
        system = Path(os.environ['SystemRoot']) / 'System32'
        self.api = c.WinDLL(str(system / 'pdh.dll'))
        self.query = P()
        if self.api.PdhOpenQueryW(None, 0, ref(self.query)):
            raise OSError('PDH unavailable')
        self.ids = {}
        for key, path in COUNTERS.items():
            handle = P()
            if not self.api.PdhAddEnglishCounterW(self.query, path, 0, ref(handle)):
                self.ids[key] = handle
        self.api.PdhCollectQueryData(self.query)
        self.device = P()
        self.ready = False
        try:
            self.nv = c.WinDLL(str(system / 'nvml.dll'))
            if self.nv.nvmlInit_v2() == 0:
                self.ready = True
                if self.nv.nvmlDeviceGetHandleByIndex_v2(0, ref(self.device)):
                    self.device = P()
        except (OSError, AttributeError):
            pass

    def sample(self):
        row = {}
        if not self.api.PdhCollectQueryData(self.query):
            for name, handle in self.ids.items():
                v = Value()
                result = self.api.PdhGetFormattedCounterValue(handle, 0x8200, None, ref(v))
                if not result and v.status < 2:
                    scale = (os.cpu_count() or 1) if name == 'system_pct' else 1
                    row[name] = round(v.value / scale, 2)
        if self.device.value:
            for name, (suffix, args, kind) in GPU.items():
                read = getattr(self.nv, 'nvmlDeviceGet' + suffix, None)
                v = kind()
                if read and read(self.device, *args, ref(v)) == 0:
                    if name == 'gpu_pct':
                        row[name] = v[0]
                    elif name == 'vram_MiB':
                        row[name] = round(v[2] / 1048576, 1)
                    else:
                        row[name] = v.value
        return row

    def close(self):
        self.api.PdhCloseQuery(self.query)
        if self.ready:
            self.nv.nvmlShutdown()
