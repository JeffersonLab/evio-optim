# How to run claude agent autonomously

## Setup

Docker resolves --gpus all through CDI, but nothing ever generated a CDI spec because the toolkit isn't there. Two commands fix it (CachyOS = Arch, so it's in the extra repo):

# 1. Install the toolkit
```bash
sudo pacman -S nvidia-container-toolkit
```
# 2. Generate the CDI spec Docker looks for

 The toolkit injects nvidia-smi + driver libs into the container, so this works even though the image itself has no CUDA:

```bash
sudo nvidia-ctk cdi generate --output=/etc/cdi/nvidia.yaml
docker run --rm --device nvidia.com/gpu=all \
  -v ~/.claude/.credentials.json:/root/.claude/.credentials.json \
  -v /home/romanov/dev/optim:/work -w /work eicdev/eic-claude:latest \
  bash -lc 'uv run --with torch python -c "import torch; print(torch.__version__, torch.cuda.is_available())"'
```

```bash
claude setup-token
```

## Run

Here's the full flow — one container, bash shell, login, then run headless in the same session.

**1. Prep the host (once):**

```bash

mkdir -p ~/.claude-docker                 # persists the login across container runs
```

**2. Start the container in bash** (GPU + data + work mounted, config dir mounted so the login survives):

```bash
docker run --rm -it --init --device nvidia.com/gpu=all \
  --user $(id -u):$(id -g) \
  -e HOME=/myhome \
  -v ~/.claude-docker:/myhome/.claude \
  -v /data2:/data \
  -v /home/romanov/dev/optim:/work \
  -v /home/romanov/dev/eic-workbench:/eic-workbench \
  -w /work \
  eicdev/eic-claude:latest bash
```

> Note on ID and claude login
> - --user $(id -u):$(id -g) runs the process as your numeric ID, so file modifications in mounted folders are not made by root. 
> - `-e HOME=/myhome` because the image's default HOME is /root, which your ID can't write to. /myhome is just any writable path.
> - The .claude mount follows HOME so Claude Code finds its credentials.
> - 'claude auth status' to check logged in information

**3. Inside the container — log in:**

First run you login
```bash
claude
# Then in the Claude UI: type 
/login
# then `/exit` (or Ctrl-C)
```

Ways to run prompt

```bash
claude -p --model claude-fable-5 --dangerously-skip-permissions --verbose < /work/trk_hit_bkg.md
```
```bash
claude --model claude-fable-5 --dangerously-skip-permissions --add-dir /data --add-dir /work --add-dir /eic-workbench
```

```bash
claude -p --model claude-fable-5 --dangerously-skip-permissions \
  --verbose --output-format stream-json < /work/trk_hit_bkg.md \
  | tee /work/ai-trk-bkg/run-$(date +%H%M).jsonl
```

Notes:

bash -lc '… < /work/trk_hit_bkg.md' runs inside the container, 
so the redirect resolves to the mounted path. 

claude -p with no prompt argument reads the prompt from stdin.
--dangerously-skip-permissions = fully autonomous, 
no prompts (works as root because IS_SANDBOX=1 is baked into the image).
/data is mounted straight through as /data.
No ANTHROPIC_API_KEY — the mounted .credentials.json carries subscription login. 

Mount it read-write (as here) so token refresh can write back.
If you'd rather pass the prompt as an argument instead of stdin (e.g. so you can append extra instructions):

```bash
  bash -lc 'claude -p "$(cat /work/trk_hit_bkg.md)" --dangerously-skip-permissions'
```
