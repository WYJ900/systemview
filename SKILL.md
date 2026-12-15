---
name: systemview
description: Create, inspect and validate SystemView 5.0 build 046 .svu communication simulation projects on Windows. Use for SystemView 仿真工程生成、读取元件和连线、正弦平方、AM 调制与同步检波、DSB-SC、运行仿真和波形验收. Supports NRZ/RZ, AMI, multiplier recipes, native FFT/CSV exports, GUI captures and optional local MCP.
---

# SystemView 5.0

Use [scripts/svu.py](scripts/svu.py) to serialize new binary projects or inspect existing ones. Python 3.10+ standard library only. The generator constructs the documents directly. It does not need a seed project, the user's previous files, or mouse control. Running a simulation requires the actual SystemView application.

## Integrated entry point

Read [engines.md](references/engines.md) for native recipes, CSV and spectrum exports, GUI runs, parameter profiles, screenshots, portable setup or MCP. Use scripts/systemview.cmd after running install.ps1. Desktop Duo is optional. It accepts config, sine, am, dsb, inspect, check, build, verify, run, shot, profiles, doctor and mcp. The backend is selected by the command. No need to start a separate service.

## Choose the workflow

1. For an existing project run `inspect` first. Preserve the original. Check the graph, rate and duration against the requested experiment.
2. For one of the supported experiments, generate a new file with the requested parameters. Choose a short ASCII name in a writable ASCII path for the legacy application. The script uses exclusive creation and refuses existing files. It also checks timing, connections and readback.
3. For NRZ/RZ, AMI, multiplication or a circuit supported by the native adapter, use check and build with a recipe, then verify. For other topologies combine confirmed native library choices or use desktop-duo for the unsupported parts. Never silently substitute a different circuit.
4. For plotting a saved file use run on a fresh copy. For an existing window use shot. Prefer native exports for numerical work. Keep generation, structural checks and actual execution distinct in reports.

## Commands

In PowerShell, set the working directory to the intended output folder first. Use an installed Python 3 or the Desktop Duo interpreter. If this skill is installed elsewhere, adjust the script path.

```powershell
$tool = "$HOME\.codex\skills\systemview\scripts\svu.py"
$python = "$HOME\.local\share\desktop-duo\venv\Scripts\python.exe"
if (!(Test-Path $python)) { $python = "$HOME\.local\share\systemview\venv\Scripts\python.exe" }
if (!(Test-Path $python)) { $python = 'python.exe' }
& $python -B $tool sine Sine6.svu --amp 2 --hz 6 --rate 600 --samples 601
& $python -B $tool am AM075.svu --fm 200 --fc 1000 --mu 0.75 --samples 1441
& $python -B $tool dsb DSB300.svu --fm 300 --fc 1500 --samples 1441
& $python -B $tool inspect AM075.svu
```

- `sine` creates four tokens and three wires. Source 0 feeds Sink 3 and power token 1, whose output feeds Sink 2. Require sample rate greater than twice the source frequency. The two plots show x and x squared. A 2 V, 6 Hz input over 1 s gives six cycles and twelve nonnegative peaks reaching 4. A coarse sample grid can miss exact peaks.
- `am` and `dsb` create twelve tokens and twelve wires. The time grid uses 48 kHz. The modulating tone and carrier each have unit peak. AM bias is 1/mu. Use a positive mu, for example 0.5, 1 or 2. DSB-SC sets bias to zero. Both use a phase-coherent carrier and a narrow 961-tap Blackman FIR receiver tuned to fm. This receiver is for **single tones**. Do not present it as a broadband audio demodulator.
- For AM/DSB, use 200–2500 Hz for fm, 2*fm+200 through 10000 Hz for fc and at least 1201 samples. The observation interval is (N-1)/Fs, so 1441 samples span 30 ms. For FFT bins use Fs/N. Delay through the filter is 480 samples or 10 ms. Judge settled amplitude after about 20 ms and account for delay in phase checks.
- `inspect` reports the time grid, token count, outgoing targets, coordinates and nonzero indexed parameter values. The token kind index is a class, not a complete component name. The parser targets observed 5.0/046 layouts. It can reject unusual files and cannot certify execution or all downstream metadata. Do not rewrite an unsupported layout by guessing offsets.

## Canvas signature

The sine, am and dsb generators put one editable SystemView NotePad reading `Created by WYJ` beside the title. Keep it clear of plots and wiring. Respect requests to move, edit or remove it. For new projects created by other methods, add the same native NotePad on a working copy when supported, then reopen and check it. The upstream recipe builder does not insert it automatically. Never stamp existing files or draw the signature over screenshots.

## Choose a readable waveform

Before generating a project or capturing a plot, decide which feature the reader needs to see. Treat these examples as starting points. Adapt the view to the signal, the figure size and the user's preferences.

- Start with a few complete cycles of a simple periodic signal. Check the fastest visible component too (squaring doubles a sine's frequency). When timing is unconstrained, use enough samples to keep curves round, then choose a time span that separates peaks. Pass the corresponding rate and sample count explicitly. Do not reuse the example timing for every frequency.
- Show enough carrier cycles to make a modulation envelope clear. Keep its maxima, minima and any genuine overmodulation visible. For digital codes, show a meaningful pattern of symbols with distinct transitions. For other signals choose the span by the feature being demonstrated, such as settling, pulses or nearby spectral peaks.
- Prefer a legible scale with modest headroom, readable axes and unclipped extrema. Separate overlapping traces or use aligned panels when comparison matters. Check the actual plot at delivery size. If one view cannot show both context and detail, keep the overview and add a focused view only when useful.
- Respect specified frequencies, sample rate, duration, bit rate and experimental conditions. Adjust display bounds first. Keep long runs for FFT resolution and receiver settling. If fixed sampling makes a sine look angular, explain the limitation and offer a clearly labeled higher-rate copy where appropriate. Never smooth away aliasing, clipping or other genuine behavior.
- When delivering an experiment, include the editable .svu with its figures and preserve original files. Keep useful display settings in the project when supported. If a zoom is temporary, give the observation range for reproducing it. User choices override the defaults.

## Run and verify

Announce foreground interaction and release. Use the launcher for verified GUI runs, with desktop-duo when available. Locate the licensed executable on this PC and use the config command to record its path. For manual operation follow these steps. Open the absolute quoted path as an argument, with the application directory as its working directory. Wait until the title includes the project name. Select by process ID, project title and nonzero window size. The application also creates a zero-size window. Use F5, then confirm simulation completion, expected component count and plotted signals. Shift+F5 opens the analysis view. Restore an internal minimized graph using its own control.

If Windows console encoding breaks a Desktop Duo window listing, call its runner with `& $python -I -X utf8 -B "$HOME\.codex\skills\desktop-duo\scripts\duo.py" list SystemView` and UTF-8 output encoding. Target only the relevant window.

AM/DSB scopes from top to bottom are Sink 7 baseband, 8 biased input, 9 modulated signal, 10 recovered tone, 11 carrier. Confirm the expected modulation by comparing bias and peaks and checking the recovered signal. With zero bias, 7 and 8 agree. With the AM example the bias is 1.3333 V and the settled recovered tone is about ±1 V. For the DSB example the baseband has nine cycles in 30 ms. These are time-domain checks. Measure a spectrum separately if required.

For unfamiliar projects, prefer a copy. Keep the user's unsaved work and close only your own test windows. Do not reuse coordinates across PCs. Report which checks passed, what was left unverified, and any parameter assumptions.
