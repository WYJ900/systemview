# SystemView on Windows · local integration

## Selecting the operation

Use `$sv = "$HOME\.codex\skills\systemview\scripts\systemview.cmd"`. Run in a writable folder. Prefer ASCII paths for this VB6 application. Commands do not need a registered MCP server.

| Need | PowerShell | What to check |
|---|---|---|
| Test runtime without running a simulation | `& $sv doctor` | Matched application, helper integrity, GUI packages and optional Desktop Duo |
| Inspect a saved file offline | `& $sv inspect .\model.svu` | Timing, nodes, outgoing edges, parameter table |
| Check an editable recipe | `& $sv check ami` or `& $sv check .\custom.json` | Structure only, no simulation |
| Build a fresh model, simulate and export | `& $sv build ami --out .\ami-run-01` | Check exit code, verification.json, CSVs and model-with-results.svu |
| Recheck exported data | `& $sv verify .\ami-run-01` | Require result.passed and check scope of numerical tests |
| Run on a disposable copy and capture the canvas | `& $sv run .\Sine6.svu --out .\view-01 --settle 1.5` | View the PNG and status text. Long simulations may need more time |
| Expand a specific Analysis sink | `& $sv run .\model.svu --out .\view-02 --view analysis --sink 4` | Use the actual sink token number, not the plot window index |
| Screenshot an existing visible window | `& $sv shot .\plot.png --view analysis --pid 1234` | Substitute its current PID. This temporarily raises the window |

Use a new output directory for each build/run and a new PNG for each shot. Keep unrelated sessions intact. The builder and run command refuse an already running SystemView. Use shot or inspect when appropriate. On failure, inspect the current session and diagnostic files. Do not answer unrelated save prompts.

### Native builder

The pinned native adapter starts a dedicated verified SystemView instance, uses its own native helpers in that instance, saves the graph, loads it in another process and uses the actual application to simulate and export. Windows desktop session required. It may move focus. Never bypass executable or helper checks. No admin setup, persistent service or global MCP registration is needed.

Recipes under `~/.local/share/systemview/native-885b49d81abc/recipes/` include `nrz-rz`, `ami`, and `multiply`. Copy a recipe to a work folder before editing. Consult the sibling `docs/INTERFACE.md`. Supported kinds are source, adder, operator, function, multiplier, sink and logic. Use exact library choices and named ports. Node-specific parameter IDs are not interchangeable. For example, to request a product power spectrum, add `"spectra":["product"]` in the multiplier recipe. Match the requested signal name to a key in outputs. Keep timing, verification and signal names consistent. A custom circuit without known acceptance checks may only receive a time-grid check. Validate its physics independently.

A native AMI run returns 5001 samples with the sample recipe. Look for output.csv, output-spectrum.csv (one-sided dBm), ami-fft-example-full.csv (two-sided linear magnitude) and ami-fft-example.png. Check FFT symmetry, frequency bins, power and the expected AMI startup symbol. Plot colors follow the user's preferences.

### Window tools and profiles

Run launches a separate copy named Session.svu and leaves it open for review. It never silently discards edits. Close only a confirmed test copy after verification if cleanup is requested. Design uses F5 or the Run System Simulation menu action. Analysis uses Shift+F5 or Run System and Auto Plot and recognizes the specific three-button replot prompt. It expands the requested Sink or the lowest available number if all plots are minimized. Use actual Analysis sinks, not just in-canvas scopes. Examine screenshots before reporting results. A screenshot alone does not prove numerical correctness.

For parameter changes first read `& $sv profiles`. The FM profile is a reference for a particular layout. Use a verified per-project copy with matched labels and screen coordinates. Only then use `--profile .\calibrated.json --set carrier=1500 --set mod_gain=60` on the run command. These changes affect the working session. They are not automatically saved to the original or the copy. Check the values in the UI. There is no general FM generator. For troubleshooting read the installed ui-dc09d96d8b10/references/params.md and pitfalls.md.

### Optional MCP transport

The command `& $sv mcp` starts the local stdio server only for the lifetime of the client. In an MCP client use the Python executable under `~/.local/share/systemview/venv/Scripts` or the installed Desktop Duo environment with arguments `-I -B -X utf8 <absolute path to svtool.py> mcp`. Tools are systemview_inspect (optional file), systemview_run (file and fresh out folder, optional kind, sink, profile, set, settle), and systemview_screenshot (new PNG out, optional kind and pid). The adapter retains the upstream transport and replaces handlers with scoped copy, binary inspection and window capture. CLI and MCP use the same run and capture logic. Running the CLI requires no MCP configuration.

## Recovery and credits

Clone this repository into the Codex skills directory. Run install.ps1 with -SystemViewExe pointing to the local licensed SysVu_32.exe. This fetches the pinned upstream revisions, verifies their files and runs doctor. The path is stored under `~/.local/share/systemview/state/config.json`. Override it for one session with SV5_EXE. With a sibling desktop-duo skill and its Python installed, the launcher reuses that environment. Otherwise the installer uses uv to create its own Python environment. Use trusted local projects and profiles only. Do not publish generated sessions, source projects, screenshots or exported files without permission.

- [6535c/systemview5-automation](https://github.com/6535c/systemview5-automation/tree/885b49d81abc234da15e166dd6060b2bab82109c), MIT, © 2026 SystemView5 Automation contributors. LICENSE and NOTICE retained under native-885b49d81abc.
- [xiazhuo123456789/systemview-automation](https://github.com/xiazhuo123456789/systemview-automation/tree/dc09d96d8b108401f62fce7a2380f3b83cd311a9), MIT, © 2026 夏卓. LICENSE retained under ui-dc09d96d8b10.
- Engines live under `~/.local/share/systemview`. SystemView itself is not included.
