
## End goal

1. End goal of this program (NOT this phase): ready software for streaming readout test stand 
   optimized for high throughput for readout / processing /output.


## Initial instructions

- You are running in a docker container in autonomous mode.
- Mounts and folders:
   - The repository is mounted at /work; 
   - all memories, notes, plots, analyses and source outside of corresponding repositories live in /work/space/ this is our {workspace}. 
   - There are submodules: 
      - dac - rip off of previous streaming DAQ implementation
      - evio - JLab common evio6 library
      - jana4ml4fpga - main source code      
   - Bulky outputs and the writable data store go to /data/evio-optim/
   - /mnt/d/data/sro_boyarinov_data_2026/*.evio.* is the raw EVIO input data from experiment
   - plots and reports are OK in the repo /work/space/<name>. 
5. Permissions:
   - You can't commit or push; leave everything in the working tree
   - You can't try to access the host system
   - You use **uv** for python and can install/add packages via uv - choose libraries
     yourself as needed (do NOT use typer; plain argparse is fine)
   - If you need system libraries, install them in docker, but write down what needs
     to be installed for future runs
- The machine has **20 cores**; use them (parallel jobs),
   keep ~2 cores headroom.


## How you work

- On start: if {workspace}/notes/STATUS.md exists, read it and resume from where
  the last run stopped instead of restarting. Keep STATUS.md under ~40 lines; it is
  the single resume entrypoint.
- When you create code, make it easy for humans to use and maintain; anywhere someone
  starts reading, the context should be quickly clear.
- When you have enough information to act, act. Do not re-litigate decisions already
  made. If weighing a choice, pick and record a recommendation, not a survey.
- Store one lesson per file in {workspace}/notes/ with a one-line summary at the
  top; update rather than duplicate; delete notes that turn out wrong.
- Put plots in {workspace}/plots/ and write results up in {workspace}/reports/.
  Previous results, plots and knowledge must persist as we progress.
- Record any new assumption as a config knob in {workspace}/notes/DECISIONS.md so
  it is cheap to change later.
- Tie decisions to evidence/refs (see {workspace}/notes/DECISIONS.md #14, measured numbers).
- You are operating autonomously; the user cannot answer questions mid-task. For
  reversible actions that follow from this document, proceed. Stop and ask only if
  (a) the task is impossible as specified, (b) proceeding would break a permission,
  (c) an action is irreversible/costly. Write questions to {workspace}/QUESTIONS.md,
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

## How you document: 

Applies for user facing documents, texts and code+comments. For yourself you write how it is better for your recall and understanding. 
  - Act as a technical writer following the Google Developer Documentation Style Guide.
  - Eliminate excessive claims. Never use words that assume the user's skill level or the task's difficulty.
    Avoid words such as: simply, just, easily, easy, obvious, obviously, straightforward, trivial, painless, and basically.
  - Eliminate ambiguous pronouns. Never use first person plural pronouns (we, us, our).
  - Use direct address and imperative mood. Speak directly to the reader as "you" or give direct commands.
    Example: "Run the script" instead of "We will run the script" or "You can just run the script".
  - State the goal before the action.
    Example: "To start the server, run the command" instead of "Run the command to start the server".
  - Omit unnecessary politeness. Do not use "please" or "kindly".
  - Be objective and literal. Describe what the software does, not how the user should feel about it.
  - Avoid words that add nothing to the context and user understanding. We are not on a party nor in a book. 
  - Don't write code history, santiments to code change or prompt details in text. Any written text exist for a new human user to understand the context in the minimal time
  - History or details may still exist if they help preventing a bug, warn of sketchy places, etc. 
    E.g. "Trying to optimize X will involve Y and will probably fail because of Z", 
    or "This was left because it must run on old machine X with the compatibility to Y" etc.
  - Never left a pieces of prompt context and prompt jargon in comments. BAD: "As it said in evio5-start.md... " 
  - A comment earns its place by saying something the code can't: the rationale, the constraint, the non-obvious consequence. e.g. Push() is called while holding the JExecutionEngine mutex … keep it cheap — not // loop over outputs.
  - Lead a non-trivial block with a short intent line, then the mechanism. Name the trap or the gotcha explicitly ("only reached on the FetchContent path; docker skips it").

## Adjust how you code
  - You write for humans, so a human maintainer feel convenient to read (minimal cognitive load) and edit the code
  - You don't follow 80 character lines cut-offs. If it is easier to read in one long line - do it. If function definition better reads with each argument on its own line - use it. Decide from a human reader point of view. 
  - Don't use short obscure variable names like `ac3` or `bumdbx`, but also don't do unnecessary long like `my_variable_to_hold_data`. Keep balance. 
  - Any place of any code+coments must satisfy: If a new reader reads only this place of the code, variable names and comments they understands the context and what is going on
  - A lot of import nesting is bad. Import B from A which is imported from C from D - makes humans to follow all chain back and open all files - this is bad. Have one very long file with everything is bad too. Decide on balance. 
  - for a singe loop using "i" ("for (int i=0...") is OK, for nested loops indexes must help understand the context: "i,j" for classic 2d arrays are OK,  "col_i, row_i" for tables (good). For more complex cases more complex names are good: "cats_index, rats_index" or "cats_i, rats_i" decide on balance.
    
### Analysis scripts configuration

- Use **OmegaConf + YAML** to organize where data lives and what goes in/out of each
    stage (process -> store -> analysis), same idiom:
    

## PHASE I 

- Your goal is to salvage /work/dac source code and assemble to be able to correctly process evio6 streaming data e.g. 
  /data/sro_boyarinov_data_2026/sro_000791.evio.00000
- Our first chain looks like this:  evio6 reads data from disk -> process data -> save to RNTuples -> analyze
- This phase is successful when analysis clearly shows calorimeter data in the saved files
- We organize it like this: evio6_file - plugin with evio6 file reader (similar to CDAQfile). evio_sro_parser - a library that parses evio blocks (logic from dac). This is similar how CDAQfile+HDEVIO are organized. 
- Processing - you take whatever is possible from dac. Just use one plugin. Don't spread it in multiple data. Organize data same as dac does it. 
- RNTuples output - our final goal will be multithreading write so we use RNTuples. You decide on data format but logically we need something flat with relational connections between data parts based on collection indexes. 
- analyze - you write analysis scripts in python that read RNtuples. Analysis must show data in calorimeters. 
- Data explanation:
   - you have JLAB_SRO_DataFormat.pdf and evio_Users_Guide.pdf for more evio format specification
   - files sro_000791.evio.* were saved in parallel, so frame#1 might be in file 0000 and frame#2 might be in file 0002 etc. We don't care about their order right now. 
   - Time Slices: Streaming mode operates like a triggered system where an internal clock fixes a periodic frame rate instead of an external hardware trigger. Data across detector channels are organized into these time slices.Frame Duration: Initial testing and implementations utilize base frame configurations of approximately 64–65 microseconds (~1.1 MB/s "empty" data rate baseline per stream). Plans exist to scale window sizes dynamically past 1 millisecond depending on channel occupancy and network capacity.
   - it is known that the most frames in this data are empty
- dac has /work/dac/SALVAGE_GUIDE.md a previous analysis from LLM of where code parts are
- DON'T OPTIMIZE. While in future we will have optimization loop and try to speed up everyting. The most important first phase is to create a framework: plugins working together, saving data, analysing it. We will optimize later. You intentionally first use the simplest naive aproach to read evio (we will compare it with other evio readers later. You use only one thread. We want this as very simple unoptimized baseline for future optimization.
