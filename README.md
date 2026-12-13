# Kareİz

Offline game performance reports for Windows 11. Compare frame pacing before and after a slowdown or reconnect, without sharing your game logs. [Türkçe kılavuz](TURKCE.md)

## Quick start

Use 64-bit Python 3.12 on Windows. No pip packages required. Double-click **Baslat.cmd** and choose 1 for a synthetic demo, or run these commands from the project directory.

~~~powershell
python kareiz.py --demo --lang en
python kareiz.py --seconds 60 --lang en
python kareiz.py --csv "capture.csv" --lang en
python -m unittest -v
~~~

Open the printed report.html path in a browser. Hover over a bar to see its time range and FPS. Each run gets a fresh folder under runs/. The demo and CSV import do not require admin access or a GPU.

## Timed game capture

1. Download the x64 console executable from [Intel PresentMon releases](https://github.com/GameTechDev/PresentMon/releases). Only version 2.6.1 with the SHA-256 in kareiz.py is supported. Place it at tools/PresentMon-2.6.1-x64.exe. The executable is not distributed here.
2. Start the game and look up its PID in Task Manager → Details. Replace 1234 below. Run from a regular terminal before playing.
3. Approve the Windows prompt for PresentMon only. Capture uses a separate timed ETW session. There is no persistent service. The timer stops the capture after the requested duration. Closing the console early may leave PresentMon running until timeout or game exit.

~~~powershell
python kareiz.py --seconds 120 --pid 1234 --lang en
~~~

While the terminal is focused press D for a drop or R for a reconnect. No global keyboard hook. Each event shows the available intervals in the preceding and following 30 seconds. Partial windows are included. Switching focus can affect the result.

## Interpreting results

- One PID and swap chain with the most rows is selected. Use --pid with --csv for multi-process logs. Input needs ProcessID, SwapChainAddress, TimeInSeconds and MsBetweenPresents. Live mode uses CPUStartQPCTimeInMs for alignment.
- Presented FPS = 1000 / mean positive finite interval in ms. This measures submissions, not displayed frames. 1% low uses the mean of the slowest 1% rounded up, minimum 100 samples. P99 uses nearest rank. Menus and loading screens count.
- Windows PDH samples CPU, System CPU, DPC, ISR, available memory and commit once per second. NVIDIA NVML device 0 supplies optional GPU utilization, temperature, VRAM and PCIe width. Missing metrics are omitted. Sensors alone cannot diagnose a cause.
- Raw CSVs may identify the process and PID. Keep runs/ private. Reports contain numeric measurements and fixed labels. No telemetry, network requests or game modifications. Do not post local logs in issues.
- Version 0.1.0 is experimental. CSV analysis and system counters have been tested separately. An end-to-end game capture needs validation on the target machine.

## Contributing

Run the tests and include a minimal synthetic CSV for parser changes. Submit no personal data, binaries or private game assets. See [MIT license](LICENSE).
