# A-secure-multi-agent-system-for-autonomous-network-management (FYP)

Plain-English control of a virtual multi-vendor lab (Nokia SR Linux + FRR) using a small open-weight LLM,
specialist agents, and a rule-enforcing tool gateway. Built on [OpenClaw](https://docs.openclaw.ai).

> **Author:** [Syeda Ayesha Gillani - BSCS23124] [Yumna Shahid - BSCS23194] · **Supervisor:** [Adnan Noor] · **Co-Supervisor:** [Fasih Ullah] · **University / Dept:** [ITU]

## Idea in one paragraph

The LLM never types commands into a router. It can only ask for actions from a short menu of Python tools.
Every write passes a guard that checks a developer-written rulebook (allowed ASNs/VLANs, protected interfaces),
is rehearsed with a dry run, and is then verified by read-only analyst agents.
**Look first, ask through a menu, let the guard check, rehearse, apply, verify, report.**

## Architecture

![Architecture](docs/architecture.png)

| Module | What it is | Where |
|---|---|---|
| 1. Source of truth | Rulebook: nodes, allowed ASNs/VLANs, protected interfaces | `netclaw_lab/inventory.json` |
| 2. Execution layer | Sends commands into the lab (`docker exec` -> `vtysh` / `sr_cli`) | `netclaw_lab/lab.py`, `write_ops.py` |
| 3. Tool gateway | MCP servers (FastMCP): read-only tools, write tools, guard | `mcp_server.py`, `mcp_write_server.py`, `guard.py` |
| 4. Agentic core | Orchestrator, 3 read-only analysts, 1 deployer, on OpenClaw | `agents/` |
| LLM | Qwen2.5-7B-Instruct-AWQ served by vLLM on a Kaggle GPU via ngrok | `kaggle/` |

**Agents (5):** orchestrator (`pompom1`), `link-analyst`, `routing-analyst`, `services-analyst` (read-only), `deployer` (only agent with write tools).

## Lab (Containerlab, Docker)

| Node | Image | Role |
|---|---|---|
| `frr` | `frrouting/frr` | router |
| `sonic` | `frrouting/frr` (linux kind) | switch role |
| `srl` | `ghcr.io/nokia/srlinux` | router + switch |

Topology file and mounted configs: `topology/`.

## Repository layout

```
netclaw_lab/   rulebook, execution layer, guard, MCP servers, demo.py
agents/        role instructions for each agent (AGENTS.md files)
topology/      containerlab topology and FRR configs
kaggle/        notebook that serves the LLM (secrets removed)
docs/          architecture diagram, slides
results/       captured outputs and screenshots
```

## Run the tool layer (no LLM needed)

```bash
cd netclaw_lab
python3 -m venv .venv && source .venv/bin/activate
pip install -r ../requirements.txt
mkdir -p ../results
python demo.py | tee ../results/demo_output.txt
```

`demo.py` reads interfaces from the lab, runs dry-run writes, and shows the guard blocking unsafe requests
(protected interface `mgmt0`, disallowed ASN `99999`, unknown device).

## Run the full agent stack

1. **LLM:** open `kaggle/vllm_server.ipynb` on Kaggle (GPU on, add secrets `NGROK_AUTHTOKEN` and a vLLM API key),
   run it, and copy the printed `BASE URL`.
2. **OpenClaw:** point the `vllm` provider at that URL, then register the tools and create the agents:

```bash
openclaw mcp add netlab-read  --command="$HOME/netclaw_lab/.venv/bin/python" --arg="$HOME/netclaw_lab/mcp_server.py"       --connect-timeout=60 --timeout=60 --parallel
openclaw mcp add netlab-write --command="$HOME/netclaw_lab/.venv/bin/python" --arg="$HOME/netclaw_lab/mcp_write_server.py" --connect-timeout=60 --timeout=60
openclaw agents add link-analyst     --workspace ~/.openclaw/workspace-link     --non-interactive
openclaw agents add routing-analyst  --workspace ~/.openclaw/workspace-routing  --non-interactive
openclaw agents add services-analyst --workspace ~/.openclaw/workspace-services --non-interactive
openclaw agents add deployer         --workspace ~/.openclaw/workspace-deployer --non-interactive
```

Copy each file in `agents/` into the matching workspace as `AGENTS.md`.
(The `mcp add` and some config commands need the OpenClaw Gateway stopped.)

## Safety design

- Read tools and write tools live in **separate MCP servers**; only the deployer is meant to see the write server.
- The **guard** runs before every write: unknown device, ASN not in `allowed_asns`, VLAN not in `allowed_vlans`,
  or interface in `protected_interfaces` are all refused with a reason.
- Writes default to **dry run** (FRR: planned commands shown; SR Linux: candidate config + diff, then discard).
- After a change, analysts **re-read** the devices to confirm the result.

## Status (be honest about this section before submitting)

| Item | State |
|---|---|
| Qwen2.5-7B served via vLLM + ngrok; tool-calling returns structured `tool_calls` | working |
| OpenClaw agent answers using the Kaggle-hosted model | working |
| Rulebook, execution layer, read tools (e.g. SR Linux interfaces) | working |
| Guard + dry-run write operations | implemented, see `results/demo_output.txt` |
| MCP servers registered and pass `openclaw mcp doctor --probe` | working |
| OpenClaw agents actually calling the MCP tools | in progress |
| Per-agent tool separation (analysts read-only, deployer write-only) | in progress |
| Orchestrator delegating to analysts with a 7B model | in progress |
| Real apply + verify loop, BGP enabled on FRR nodes | planned |
| L2 (VLAN/MAC) tools: commands untested on these images | planned |

## Limitations and future work

- A 7B model is unreliable at multi-step delegation; a fixed-order Python orchestrator is the fallback.
- Free-tier Kaggle GPU sessions and ngrok URLs are temporary.
- Juniper/Arista are not in the lab yet; adding them means new entries in `inventory.json` and vendor commands.
- Drift detection (periodic re-reads against intended state) is not implemented.

## Related work (non-exhaustive, found while surveying)

- NetClaw (OpenClaw-based network agent, different project): https://github.com/automateyournetwork/netclaw
- LLMs for zero-touch network configuration management: https://arxiv.org/abs/2408.13298
- Autonomous network administration with agents (FHNW, Nokia SR Linux + Containerlab): https://web0.fhnw.ch/ht/informatik/ip5/25hs/25hs_imvs12/index.html
- network-aiops: https://pypi.org/project/network-aiops/
- mcp-telecom: https://pypi.org/project/mcp-telecom

## Security note

No API keys, ngrok tokens or OpenClaw config files are stored in this repository.
Use Kaggle Secrets / environment variables for credentials.
