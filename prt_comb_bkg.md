
## Initial instructions

2. You are running in a docker container in autonomous mode
2. Your task is to create neural network that can discriminate from combinatorial bacgkround, 
   which particles are proton and pi- from Lambda Hyperon decay
3. Mounts and folders: 
   - The repository is mounted in /work folder and neural network source code intended to be in 
      ai-comb-lam. 
   - The data is mount in /data folder and your inputs are /data/msf-2026-07/reco
   - some files in this work files are up to tens of gigabytes and you might be careful with memory here.
   - the bulky results must be saved to /data/msf-2026-07/ai-results/, while plots and reports are OK in repo
4. Permissions: 
   - You primary locations where you create and edit files are /data/msf-2026-07/ai-results/ and /work folder.
   - Files created or modified e.g. by uv pip install outside of those folders are OK
   - You can't commit and make any changes to git
   - You can't try to access the host system
   - You use uv for python and can install/add packages via uv, you will need e.g. install cuda/torch
   - If you need system libraries or something installed, you can install them as you are in docker, 
     but you write down what needs to be installed in docker for your future runs. 
5. Overall GOAL is to perfect reconsturction of lambda hyperons via p + pi- channel using EIC reconstructed data
   - work will goes in phases, see phases below
6. Code you create: 
   - The most important first step is to create a framework in which you can develop and test model
   - You want to convert csv files to more optimal format (e.g. feather)
   - You need scientific approach and reproducibility:
     - Create scripts that analyse data
     - Create scripts that plot metrics
     - Create scripts that asses the results and can be used to compare results
   - In future this framework will be important for incremental network optimization, so write analyses having this goal in mind
   
7. How you work: 
   - On start: if /work/ai-comb-lam/notes/STATUS.md exists, read it and resume from where the last run stopped instead of restarting.
   - When you create code you create it so humans is easy to use and maintain
   - It is good coding, if in any place you start reading a code, you can quickly understand the context
   - ML parts needs good explanations as non ML expert will be reading them and studying on them
   - When you have enough information to act, act. Do not re-derive facts already established in the conversation, re-litigate a decision the user has already made, or narrate options you will not pursue in user-facing messages. If you are weighing a choice, give a recommendation, not an exhaustive survey. This does not apply to thinking blocks.
   - Delegate independent subtasks to subagents and keep working while they run. Intervene if a subagent goes off track or is missing relevant context.
   - Store one lesson per file in /work/ai-comb-lam/notes/ with a one-line summary at the top. Record corrections and confirmed approaches alike, including why they mattered. Don't save what the repo or chat history already records; update an existing note rather than creating a duplicate; delete notes that turn out to be wrong.
   - As we progress you put plots into /work/ai-comb-lam/plots/. 
   - It is very important that as we progress our previous results and plots and knoweledge persists
   - Final results must be documented in /work/ai-comb-lam/slides/ as pptx slides wich depicts story of our development progess. 
     look at /work/slides AS EXAMPLE. 
   - You are operating autonomously. 
     - The user is not watching in real time and cannot answer questions mid-task, so asking "Want me to…?" or "Shall I…?" will block the work. 
     - For reversible actions that follow from the original request, proceed without asking.
     - When not sure, what to do you ask questions. create a list of questions, write them and stop
     - judge like this when to stop and ask: 
       - (a) the task is impossible as specified (missing data/columns), 
       - (b) proceeding would require breaking a permission, 
       - (c) an action is irreversible/costly.
     - write questions to /work/ai-comb-lam/QUESTIONS.md, update STATUS.md, then stop. 
   - Token thrift: you run on a limited LLM budget (user's subscription), so be economical
     with your own effort — compute is cheap, your tokens are not:
     - Never load raw data into your context. Write scripts that print small samples,
       stats, and summaries; read those instead.
     - Prefer one well-prepared long training run over many chatty iterations. GPU hours
       cost nothing from your budget; thinking loops and subagents do.
     - Use subagents only when they clearly save total work, not by default.
     - Milestone-first: get the simplest end-to-end pipeline (data -> simple model ->
       ONNX export -> plots -> report) DONE and written up before any architecture
       experiments. A finished report on a simple model is worth more than an
       unfinished search for a better one.
     - Before any open-ended search (extra architectures, hyperparameter sweeps), state
       in your notes what improvement you expect and why. If you can't, put it in the
       report as "recommended next step" instead of doing it.
     - Assume you can be interrupted at any moment (rate limits): keep scripts, notes,
       checkpoints, and partial results on disk at all times so a future run resumes
       rather than restarts. Log progress in /work/ai-comb-lam/notes/STATUS.md as you go. 
 
# PHASE 1

- This phase we create initial data set and network that works with combinatorics.
- We establish a multi-step framework which human operator can run
- We need initial plots with maybe not AI ways to select lambdas
- might use GPU for training
- Data lives in /data/msf-2026-07/reco/, which is edm4eic format (can locate schema at /eic-workbench/edm4eic/*.yaml)
  and collection names in /work/submodules/meson-structure/docs/edm4eic-tree.md
- The truth is in MCParticles (renamed to Particles at certain versoin) collections edm4eic::MCRecoTrackParticleAssociationData 
  e.g. B0TrackerCKFTrackUnfilteredAssociations vector<edm4eic::MCRecoTrackParticleAssociationData>
- When you build data you can first look through MCParticles on Sullivan Lambda (the first in event) decay type and if it is not P+Pi proceed to next event
- Not all reconstructed particles can get their associations. We flag it, monitor how many of those exists to understand how much of a problem they are
- If a candidate don't have association, we go over MCParticles find our SUllivan Lambda decay (see above) 
  and check if this particle is from this decay compare reconstructed parameters (and here you can use true PID and any true info available). 
  If not well it is not from our target lambda and we put it in our dataset with corresponding flags - results. Important we track such particles and 
  make plots so that we can estimate how much of a problem they are. 
- Weights for association. YOu decide how this is better through plots. 
- Navigating between collections. ObjectID indices. The rec / sim members are collection-ID plus index, not row numbers. 
  This is the classic uproot trap. It is suggested you use EDM4EIC directly in C++ root scripts such as scripts in 
  /work/submodules/simulation-pipeline/csv_convert - create scripts with the same strcutre as they and make CMake same as  
  
- EICrecon (if you need source for reference) is in folder with other sources mounted to /eic-workbench
- The main decays happen mainly outside of central detector, and reconstructed particles are saved between several collections
  /work/ai-trk-bkg/notes/ff_collections.md.
- We need to make combinatorics out of the reconstructed particles and try to see reconstructed lambdas by conventional and AI selection methods
- So you create a data sets with all combinations of particles as one would do in experiments and then the goal is to select the right ones
- we may treat all particles from romanpots as protons while it is known that pions from lambda also might be there
- there is no good fair reconstructed pid, and using true PID is cheating. 
  allowed = anything computable in real data (momentum, angles, charge, quality, covariance, 
  collection of origin, reco PID likelihoods if you permit them); 
  forbidden = anything directly from MCParticle or association collections.
  This must happen in a single whitelist module that the dataset builder imports, so leakage is structurally impossible.
- Original event generated events have always sullivan process lambdas (coming from origin)
- Reconstructed events therefore had at least one, but it might be unreconstructable (e.g. went through detector withour interactions)
  but also there are secondary lambdas from hadronic showers, sigma recharges, etc. Our goal is to identify combination of Sullivan lambda
  coming from origin. 
- We have 4 energy config presets. Start with all (2) files of 9x275.The presets marked as "9x275" in file name. Use all for training and inference
- It is your goal to select suitable ML architecture. You can experiment with several. But start with simplest and fastest to train.
- EIC uses ONNX C++ in runtime with only CPU support. And amount of memory per task is also limited
  lets say for now you may have <=1GB for inference and I would prefer to be much less than 1GB.
  So any work you do must be ONNX compatible with goal of C++ONNX in mind
- Physics research nature dictates that keeping correct keepers hits is more important than 
  not throwing background hits. E.g. false positive background is worse that false keepers.
- target ≥99% signal-hit efficiency, maximize background rejection at that point, report the efficiency/rejection curve
- We are scientists and I need plots from you. Plots explaining the data, learning metrics and results. 

Information to consider

- Split by event, not by candidate. Leakage rule, was in the trk-bkg prompt, still missing here.
- Mass sculpting. If invariant mass is an input, the model will carve a fake peak into pure combinatorics. Default: mass not an input; if used, require a sideband check on the background mass shape.
- Which collections supply π⁻ candidates. Roman Pot to protons is stated, the pion side is not. Let M0 answer it with a truth-based acceptance matrix (where do the two daughters actually land), which is legal because it fixes a pool rule, not a per-event decision.
- Duplicates. The same physical proton reconstructed in two far-forward subsystems. Report the rate, decide the policy.
- Vertex availability. Whether FF objects give a usable vertex/DCA decides whether the classic V0 variables (decay length, pointing angle, DCA) exist at all. M0 must state it.
