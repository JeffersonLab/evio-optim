# ilreco-work - PbWO4 calorimeter simulation + analysis framework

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

## PHASE II

Adding new mode of calculation and cluster separation for ilreco

1. Add an option to config to use log-likelihood method or chi-square. E.g. add method=CHI_SQUARE or LOG_LIKELIHOOD to the config 
  default is left CHI_SQUARE
2. Implement log-likelihood method:

The use of the chi-square metric should be replaced with a log-likelihood calculated from tabulated distributions obtained from Monte Carlo simulations. The optimal cluster position should be determined by maximizing this likelihood. The decision of whether to refine the cluster energy by maximizing the likelihood or to keep its original value should be optional. At present, it is preferable to leave the cluster energy calculation as it is.
Similarly, overlapping clusters should be separated by finding the configuration that maximizes the total log-likelihood.
The decision to perform second-level cluster splitting, when the original cluster contains only one primary maximum, should be based on an improvement in the log-likelihood rather than on a reduction in the total chi-square. The improvement must exceed a specified threshold. In the current code, this threshold is defined in terms of chi-square. It must therefore be replaced with a corresponding log-likelihood threshold, whose value should be determined during algorithm tuning.
Now, regarding the tabulated distributions to be used for calculating the log-likelihood:
The primary goal is to determine the cluster center that gives the best likelihood.
The distributions are available as histograms. The histogrammed quantity is the fraction of the incident photon’s total energy deposited in a given calorimeter cell.
The available histogram set corresponds to cells whose centers are located at different horizontal and vertical distances from the photon impact point in the calorimeter. The distance step is one hundredth of the cell size. The cells are square, and the distributions are symmetric under interchange of the horizontal and vertical offsets.
There are 501 horizontal offset steps. For the vertical direction, statistics were collected only for offsets not exceeding the corresponding horizontal offset, in order to avoid duplicate histograms related by symmetry.
The final cluster center estimate may be obtained as a weighted average of the four histogram positions that give the best total likelihood for the entire cluster.
Likelihood evaluation from a histogram:
a. Most histograms, except those corresponding to cells near the shower center, have a rapidly decreasing approximately exponential shape with a maximum at zero deposited-energy fraction.
b. For an observed energy fraction (f), the negative log-likelihood contribution should be calculated as  -ln(p(f)/pmax), where p(f) is the histogram probability density evaluated at (f), and pmax is the maximum value of that probability density.
c. Because of limited Monte Carlo statistics in the noncentral histograms, an exponential fit should be used to describe and extrapolate the tails of these distributions.
d. It is important to determine the likelihood contribution for zero deposited energy, because many calorimeter cells have zero recorded energy due to sparsification. The preferred approach is to obtain the probability at zero by extrapolating the fitted distribution to zero.
4. This task involves preparing a set of  tabulated distributions, clean for human operator scripts how to generate such assets.  explanation of the method in a separate page in documentation with clear plots of how distributions looks like and explanation how this method works.  
5. Make scripts with comparison analysis between method=CHI_SQUARE and LOG_LIKELIHOOD. Use only 20x20 calorimeter with no hole for this example and usual energy range. We also want to compare performance, comparison in performance per event.
  we don't need no-smearing curves from geant4 on validation plots. 

### PHASE I corrections and Answers

- 125 751 nodes + statistics requires very huge data set to be generated (billions of events) 
  it requires farm and before doing this we need take steps to ensure algorithms are correct: 
  - generate just a couple of profiles first, visualize them and asses that this is what is needed (you stop, show us the plots, etc.)
  - if profiles is what we anticipate, we use just a tiny subset of combinations to generate and test algorithms on
  - lets say we run algorithms over night so before we run simulations we test and calculate what reliable statisticss can be generated on this machine in 8 hours and use this subset for the initial test of algorithm. 
- fitted exponential parameters for the far (noncentral) nodes - your idea is good but it adds 
  a layer of new complex algorithm and hypothesis to be tested. It is much better to be simpler algorythms wise now and write it down (carefully and thoroughly) for later
- e-/gamma - lets now use only gamma for initial implementation and test phase
- "no chain-OFF (no-smearing) curves" - it is not clear but use full physics + smearing simulation
- Question 1: Старый алгоритм от Ильи Ларина: у тебя есть single cluster без оверлапнутых если у него хи2 больше чем
пороговое значение делается попытка спросить, не 2 ли это кластера слитых, проверяет на основе профайлов, допустим он
находит что хи2 двух слитых лучше если сравнивать с одним, и если хи2 двух кластеров лучше на дельта (параметр) то
делается разделение. (translate and use english for everything) You implement both old algorithm and new one and compare
in the end.
- Question 2: We assume in the first order the profiles are energy independent and we can tune it in the later phase, still write it down as a future improvement recommendatiojn. 
- Q3 — depth of "maximize TOTAL likelihood" for overlaps - we now do what is simpler and faster saving the future more thorough thing as a recommendation
- Q4 - default=good