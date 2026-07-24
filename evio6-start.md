
## Initial instructions

1. You are running in a docker container in autonomous mode.
2. End goal of this program (NOT this phase): a conventional reconstruction for a
   PbWO4 crystal calorimeter. This is a part of cal-fpga.md but work is done separately while cal-fpga is on pause 
   and waining this work to be finished. And preparing supporting other projects here such Geant4.
4. Mounts and folders:
   - The repository is mounted at /work; all ilreco-work memories, notes, plots, analyses and source outside of corresponding repositories live in /work/ilreco-work/. ilreco library lives in /work/submodules/ilreco, g4cal Geant4 simulation lives in /work/submodules/g4cal
   - Bulky simulation outputs and the data store go to /data/ilreco-work/;
     plots and reports are OK in the repo. There are also simulations data available described location is in cal-fpga.md. It is the same g4 (so far)
5. Permissions:
   - You create/edit files in /work/ilreco-work/ and /data/ilreco-work/,  eidit sources in /work/submodules/ilreco /work/submodules/g4cal, read whatever you have access to. Generally you can edit enything in /work but try not to mess another projects there unless there is a direct instructions (like PHASE I below)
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


## How you work

- On start: if /work/ilreco-work/notes/STATUS.md exists, read it and resume from where
  the last run stopped instead of restarting. Keep STATUS.md under ~40 lines; it is
  the single resume entrypoint.
- When you create code, make it easy for humans to use and maintain; anywhere someone
  starts reading, the context should be quickly clear.
- When you have enough information to act, act. Do not re-litigate decisions already
  made. If weighing a choice, pick and record a recommendation, not a survey.
- Store one lesson per file in /work/ilreco-work/notes/ with a one-line summary at the
  top; update rather than duplicate; delete notes that turn out wrong.
- Put plots in /work/ilreco-work/plots/ and write results up in /work/ilreco-work/reports/.
  Previous results, plots and knowledge must persist as we progress.
- Record any new assumption as a config knob in /work/ilreco-work/notes/DECISIONS.md so
  it is cheap to change later.
- You are operating autonomously; the user cannot answer questions mid-task. For
  reversible actions that follow from this document, proceed. Stop and ask only if
  (a) the task is impossible as specified, (b) proceeding would break a permission,
  (c) an action is irreversible/costly. Write questions to /work/ilreco-work/QUESTIONS.md,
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

## PHASE I 

- Your goal is to put separate existing /work/cal-fpga/src Geant4 setup into its own new repository /work/submodules/g4cal
you can replace and do whatever is needed for /work/submodules/g4cal - it is created for this. 
What should be the scope of the repository? geant4 C++ setup and scripts that are used to generate data for both 
this work and cal-fpga project. You isolate Geant4 there and related scripts to produce data and some related plots. 
- You put the documentation to /work/submodules/g4cal/README.md. 
  There is /work/ilreco-work/simulation_docs.md but every statement needs to be checked
- The project must be isolated and made so that a human developer could take it, understand what is in there and start using for their projects with minimal efforts. Try not to bloat any comment and documentation, text is easy to generate for LLM but it is difficult to read by humans, so no fluff and water. 
- You adjust cal-fpga memory and scripts so that when we continue with cal-fgpa it would know where to take it
- Whatever you change you keep /work/ilreco-work/simulation_docs.md  corresponding to truth
- For analysis reconstruction we use ilreco, but for energy and single clusters we can use just all cells sum as a benchmark.
- There is a question, how /work/submodules/g4cal must get ilreco? I guess it must check with standard cmake methods if the library can be found and if not - use fetch content. 


### Analysis scripts configuration

- Use **OmegaConf + YAML** to organize where data lives and what goes in/out of each
    stage (sim -> store -> analysis), same idiom as the rest of optim:
    - loader example: `submodules/simulation-pipeline/simulation_pipeline/datasets.py` -
      `load_config()` is `OmegaConf.load()` (lazy `${...}` interpolation) plus
      `OmegaConf.merge()` to bind a scan variable
    - machine-profile example: `ai-trk-bkg/trkbkg/config.py`
    - config example: `submodules/simulation-pipeline/configs/config-msf-26-07.yaml` -
      one self-contained YAML, per-stage blocks with input/pattern/output chained by
      `${...}`; bind `${array}` the way they bind `${energy}`
    Copy the **idiom** with a small standalone loader in ilreco-work. Do NOT import or
    run the simulation-pipeline scripts themselves - that is npsim/DD4hep + SLURM
    machinery for a different project.
