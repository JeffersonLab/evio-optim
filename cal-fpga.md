# cal-fpga - PbWO4 calorimeter simulation + analysis framework

## Initial instructions

1. You are running in a docker container in autonomous mode.
2. End goal of this program (NOT this phase): a machine-learning reconstruction for a
   PbWO4 crystal calorimeter running on **FPGA** - via **hls4ml or raw C/HLS** - on
   **Xilinx Virtex UltraScale+ XCVU9P**. Previous CNN/DNN/autoencoder attempts were
   not scalable and took too much space; the new idea is a **pure attention network**,
   hoping it is more optimizable and scales across array sizes.
3. THIS phase (Phase 1): **no FPGA, no ML.** Build the simulation + analysis
   environment: a standalone Geant4 C++ application with a response model matched to
   reality, conventional reconstruction, parquet data store queried via duckdb, and
   validation analysis. A **3x3 beam test is planned in about a month**, so the 3x3
   preset and realistic detector response are first priority. Later phases (ML
   training, FPGA) build on this.
4. Mounts and folders:
   - The repository is mounted at /work; all cal-fpga source lives in /work/cal-fpga/
   - Bulky simulation outputs and the data store go to /data/cal-fpga/;
     plots and reports are OK in the repo
5. Permissions:
   - You create/edit files in /work/cal-fpga/ and /data/cal-fpga/
   - You can't commit or push; leave everything in the working tree
   - You can't try to access the host system
   - You use **uv** for python and can install/add packages via uv - choose libraries
     yourself as needed (do NOT use typer; plain argparse is fine)
   - If you need system libraries, install them in docker, but write down what needs
     to be installed for future runs
6. Environment check FIRST, before writing code: verify Geant4 is installed with its
   datasets (run `geant4-config --version`, check the G4*DATA environment variables;
   FTFP_BERT needs the hadronic and EM datasets). If Geant4 or its datasets are
   missing, do NOT attempt a multi-hour source build - write it to QUESTIONS.md,
   update STATUS.md, and stop. The machine has **20 cores**; use them (parallel jobs),
   keep ~2 cores headroom.

## The detector and simulation

7. Detector: an array of **PbWO4 ("classic block") crystals, 2x2x20 cm** each.
   Configurations: **3x3, 10x10, 100x100** - one parametric geometry (n_x by n_y
   grid), three ready-to-run presets. Canonical addressing: 0-based (ix, iy) with
   **cell_id = iy*n_x + ix**; store (ix, iy), derive cell_id, use this convention
   everywhere on our side. Standalone Geant4 C++ app, CMake, our own files only. Bare
   front face; wrapping and inter-crystal gaps per hdds if specified there, else
   zero-gap. Coordinates: beam along +z, origin at array center; mm / GeV / ns.
8. Physics list: **FTFP_BERT with EM option4**.
9. Response model - the sim must be **comparable to reality**: the measured halld
   ECAL resolution is the target we reproduce, not just intrinsic Geant. The chain,
   each stage behind a config switch, all **ON by default**:
   - (a) Geant4 per-crystal energy deposit - truth, always stored as `edep_true`.
   - (b) Analytic light collection a la hitECAL.c: `edep * exp(-dist/lambda)` with the
     harvested attenuation length, effective light speed for time. No full optical
     photon transport - too slow, and not needed to match reality; at most a future
     knob.
   - (c) mcsmear-style smearing a la ECALSmearer: additional per-hit smearing equal to
     the quadrature difference between the measured resolution model and the intrinsic
     Geant part, plus the harvested per-block threshold. Store the result as `e_vis`
     alongside `edep_true` so ON/OFF can be compared offline without resimulating.
   - (d) Calibration: with (b)+(c) on, raw reco energy is biased by the attenuation
     factor; derive **one global calibration constant** from a known-energy run
     (e.g. 5 GeV e- on the central crystal) so reconstructed energy is unbiased, and
     keep it in config. Do not silently absorb bias into anything else.
   - Per-crystal hit time: switchable, **OFF by default** (time is complicated on
     FPGA anyway). Waveform/ADC digitization (noise, ADC) remains a LATER phase;
     harvest the halld numbers now, implement nothing.
10. Particle gun: **e-, gamma, pi-, mu-** at **1-20 GeV kinetic energy** (all energies
    quoted anywhere in this project are KINETIC - the Geant4 `/gun/energy` convention;
    record kinetic energy as the truth E). Impact positions across the calorimeter
    face - three modes: uniform over face, uniform over central crystal, fixed scan
    grid. Energy sampling: uniform for training-style runs, fixed points for
    resolution scans. Normal incidence (+z) only. Record truth per event: particle
    type, kinetic energy, impact (x,y), direction. Record per-crystal deposits.
    Explicit RNG seed per job for reproducibility.
11. Reconstruct **energy and position** per event (see ilreco below) and validate
    against the measured PbWO4 performance.

## halld_sim: one-time harvest, then zero dependency

12. I prefer a **clean setup with only our files** rather than the halld machinery.
    halld_sim is a one-time DATA SOURCE. **Delegate the harvest to a subagent** that
    reads the sources and returns ONLY the "their constant -> our constant" table with
    citations; the C sources must not enter your main context. Hardcode the values as
    constants with a source-citation comment each; no halld linkage at build or run
    time (no HDGeant/GEANT3, HDDM, CCDB, mcsmear, HDDS). Clone if absent:
    `git clone --depth 1 https://github.com/JeffersonLab/halld_sim` (master; both are
    JLab projects - reuse is not a concern; this is an engineering choice).
13. What to harvest (files already located; GlueX "ECAL" = their new PbWO4 Compton
    calorimeter, exactly our 2x2x20 cm block - confirmed the right reference):
    - `src/programs/Simulation/HDGeant/hitECAL.c` - effective attenuation length
      200 cm applied as `edep*exp(-dist/lambda)`; effective light speed 13 cm/ns;
      two-hit resolution 75 ns; 5 MeV threshold; row/column cell addressing.
    - `src/programs/Simulation/mcsmear/ECALSmearer.{cc,h}` - energy scale 1.0962
      (note it; apply only if the harvest shows it belongs in the smearing chain,
      otherwise a knob defaulting to 1.0); measured resolution
      **sigma_E/E = 3.08%/sqrt(E) (+) 1.0%/E (+) 0.7%** (quadrature); intrinsic Geant
      part 1.71%/sqrt(E) (+) 1.55%/E; time smear 0.4 ns; 15 MeV block threshold. The
      measured model is our **validation reference** and feeds stage (c) above.
    - Check whether the repo carries fresher new-ECAL calibration numbers than these
      defaults - **time-box this to ~15 minutes of looking**; if inconclusive, use the
      ECALSmearer defaults and note that in REFERENCES.md.
    - PbWO4 material recipe + wrapping/gaps: from `JeffersonLab/hdds` (ECAL geometry
      XML) or standard NIST/PDG tables - cite which values you used.
    Keep the full map in /work/cal-fpga/REFERENCES.md.

## Conventional reconstruction: ilreco

14. Use **ilreco** (`/work/submodules/ilreco`, already a submodule) for conventional
    energy/position reconstruction - the baseline the future attention network is
    compared against. Small C library (CMake; API `src/ilreco/ilreco.h`, example
    driver `src/test/ilreco_dump.cpp`, PbWO4 shower profile `data/prof_pwo.dat`):
    island clustering - feed per-crystal addresses+energies `(ia[], id[])`, get
    clusters with energy and x/y back. **Link it as a library**; keep `prof_pwo.dat`;
    pick the coordinate-reconstruction method its docs/test designate as standard.
    We will modify ilreco later, so keep our interaction behind one clean boundary.
15. **WARNING: ilreco was rewritten from Fortran and indexes start at 1**, with an
    offset address scheme (`_OFFSET_=100`, `_NCOL_=_NROW_=34`, `_MADR0_=10000`).
    Write ONE adapter between our 0-based (ix,iy)/cell_id world and ilreco's 1-based
    addresses, with a round-trip unit test (single crystal at known (ix,iy) must
    reconstruct at the right cell) BEFORE trusting any output - an off-by-one silently
    shifts every position by one crystal.
16. 100x100 = 10,000 modules exceeds ilreco's default 34x34: **try a rebuild with
    enlarged `_NCOL_/_NROW_/_MADR_`**; if the address scheme resists, the conventional
    baseline covers 3x3/10x10 only and this is noted in the report.

## Data store: parquet + duckdb

17. Simulation jobs write **parquet shards**; **duckdb is the query layer** over them
    (`read_parquet` globs; optionally one small .duckdb file holding VIEWs for
    convenience). One writer per shard - no concurrent-write problem by construction.
    Layout under /data/cal-fpga/store/, roughly:
    - `runs` manifest: run_id, preset, particle, gun mode, energy (or range), seed,
      n_events, config hash, timestamp - one row per job; events reference run_id
      instead of repeating preset/seed.
    - `cal_hits`: run_id, event_id, ix, iy, edep_true, e_vis (time column only when
      the time switch is on)
    - `cal_events`: run_id, event_id, truth (pdg, E_kin, x, y, direction), ilreco reco
      (E, x, y, n_clusters)
    Truth labels (pdg) stay in the store - particle separation (e/gamma/pi/mu) is a
    future ML target (hard, but the labels must be there). Document the final schema
    in README; keep (ix,iy)/cell_id indexing clean and dense-mappable so later tensor
    export is a pure transform (dense NxN grids are an ML-stage transform, not stored
    now). Report in notes how parquet+duckdb works out in practice (size, speed,
    ergonomics, anything that hurts).

## Parallel running and statistics

18. Parallelize as independent single-threaded Geant4 processes across ~18 workers:
    one job = (preset, particle, energy point or range, chunk), unique seed, own
    parquet shard, own log file. Choose chunk sizes so a lost chunk is cheap to redo.
19. Statistics for first validation runs: **O(10k) events per energy point** for 3x3
    and 10x10; 100x100 at smoke-scale only.

## Analysis (primary validation deliverable)

20. **Energy-resolution plot**: sigma_E/E vs beam energy for **e- and gamma**, fixed
    points **1, 2, 3, 5, 8, 12, 16, 20 GeV** (kinetic). Per point, Gaussian-fit the
    reconstructed-energy distribution (sigma/mu from the fit); then fit
    **sigma_E/E = a/sqrt(E) (+) b/E (+) c** (quadrature) across points.
    Publication-style plot with **fitted a, b, c (with errors) printed on it**; save
    figure + coefficients to disk. Overlay the harvested measured model as the
    reference curve.
21. **What "validated" means** (do not flail or tune to force agreement):
    - Reference comparison uses **10x10, central-crystal illumination** (closest to
      the halld measurement conditions). With the full response chain ON, the fitted
      curve should agree with the measured reference within fit errors plus reasonable
      tolerance. With (b)+(c) OFF it should land near the intrinsic Geant part
      instead - both outcomes are expected, neither is a bug.
    - **3x3 will show an extra constant term from transverse leakage** (Moliere radius
      ~2 cm vs a 6x6 cm face). This is expected, physically real, and directly
      relevant to the upcoming beam test: quantify it (3x3 vs 10x10 overlay), do not
      fight it.
22. Companion **position-resolution plot**: sigma_x (reco - true) vs energy and vs
    impact position across a crystal (the S-shape near cell edges is expected).
23. Sanity gates along the way: geometry overlap check, energy conservation
    (sum edep <= E_beam, sensible containment at 20 GeV), and a smoke test
    (few events -> store -> duckdb query returns expected counts).

## Configuration

24. Use **OmegaConf + YAML** to organize where data lives and what goes in/out of each
    stage (sim -> store -> analysis), same idiom as the rest of optim:
    - loader idiom: `submodules/simulation-pipeline/simulation_pipeline/datasets.py` -
      `load_config()` is `OmegaConf.load()` (lazy `${...}` interpolation) plus
      `OmegaConf.merge()` to bind a scan variable
    - machine-profile idiom: `ai-trk-bkg/trkbkg/config.py`
    - config shape: `submodules/simulation-pipeline/configs/config-msf-26-07.yaml` -
      one self-contained YAML, per-stage blocks with input/pattern/output chained by
      `${...}`; bind `${array}` the way they bind `${energy}`
    Copy the **idiom** with a small standalone loader in cal-fpga. Do NOT import or
    run the simulation-pipeline scripts themselves - that is npsim/DD4hep + SLURM
    machinery for a different project.

## How you work

- On start: if /work/cal-fpga/notes/STATUS.md exists, read it and resume from where
  the last run stopped instead of restarting. Keep STATUS.md under ~40 lines; it is
  the single resume entrypoint.
- When you create code, make it easy for humans to use and maintain; anywhere someone
  starts reading, the context should be quickly clear.
- When you have enough information to act, act. Do not re-litigate decisions already
  made. If weighing a choice, pick and record a recommendation, not a survey.
- Store one lesson per file in /work/cal-fpga/notes/ with a one-line summary at the
  top; update rather than duplicate; delete notes that turn out wrong.
- Put plots in /work/cal-fpga/plots/ and write results up in /work/cal-fpga/reports/.
  Previous results, plots and knowledge must persist as we progress.
- Record any new assumption as a config knob in /work/cal-fpga/notes/DECISIONS.md so
  it is cheap to change later.
- You are operating autonomously; the user cannot answer questions mid-task. For
  reversible actions that follow from this document, proceed. Stop and ask only if
  (a) the task is impossible as specified, (b) proceeding would break a permission,
  (c) an action is irreversible/costly. Write questions to /work/cal-fpga/QUESTIONS.md,
  update STATUS.md, then stop.
- Token thrift: you run on a limited LLM budget (the user's subscription), so be
  economical with your own effort - compute is cheap, your tokens are not:
  - Never load raw data into your context. Write scripts that print small samples,
    stats, and summaries; read those instead.
  - Redirect ALL build and simulation stdout/stderr to log files; inspect them only
    via tail/grep. Set Geant4 verbosity to 0 everywhere; print one progress line per
    ~1000 events.
  - Run long jobs detached (nohup, background) and poll their logs; never block a
    tool call on a long run. Loop over energy points, particles and presets INSIDE
    scripts, never one tool call per point.
  - Prefer one well-prepared production over many chatty iterations. CPU hours cost
    nothing from your budget; thinking loops and subagents do. Use subagents only
    when they clearly save total work - the halld harvest is one such case.
  - Validate from printed numbers (fit parameters, counts, chi2), not by viewing plot
    images; look at a rendered plot at most once per milestone.
  - Do not re-read files you just wrote; re-read only the region you are editing.
  - Milestone-first: the simplest end-to-end chain (3x3 sim -> parquet -> duckdb
    query -> ilreco -> resolution plot) DONE and written up before anything fancy.
    A finished report on the simple chain is worth more than an unfinished better one.
  - Before any open-ended search, state in your notes what improvement you expect and
    why. If you can't, put it in the report as "recommended next step" instead of
    doing it.
  - Assume you can be interrupted at any moment (rate limits): keep scripts, notes,
    and partial results on disk at all times so a future run resumes rather than
    restarts; update STATUS.md as you go.

## LATER PHASES (do not implement now)

- Phase 2 - ML: pure-attention candidates (tokens vs patches, one model across sizes
  vs per size); targets energy+position, e/gamma/pi/mu separation as an additional
  hard target; large productions and dense NxN tensor prep happen here.
- Phase 3 - FPGA: hls4ml vs raw C/HLS on XCVU9P; quantization, DSP/BRAM/latency
  budget; ADC/noise digitization with the harvested halld numbers enters the sim here.
- Phase 4 - scaling study 3x3 -> 10x10 -> 100x100: does attention scale where
  CNN/DNN/AE did not.