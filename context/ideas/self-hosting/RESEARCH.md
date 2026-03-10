## Getting Started on Vast.ai

### 1. Rent the Instance

- Create a Vast.ai account, add credits (minimum ~$10 to start)
- Filter: **2× A6000**, **EU region**, sort by price
- Look for: NVLink (bonus), good internet bandwidth (≥500 Mbps for fast model downloads), disk space ≥150GB
- Choose **on-demand** (not interruptible) for experimentation
- Select a **Docker image** — this is where it differs slightly from bare Debian

### 2. The Docker Reality

Vast.ai doesn't give you bare metal Debian. You pick a **Docker template** at launch time. Common choices:

| Template | What You Get |
|---|---|
| **nvidia/cuda:12.x-devel-ubuntu22.04** | Bare CUDA + Ubuntu, build everything yourself |
| **vllm/vllm-openai** | vLLM pre-installed, ready to serve models |
| **ollama/ollama** | Ollama pre-installed, simplest experience |
| **pytorch/pytorch** | PyTorch + CUDA, good general base |

You SSH in (or use their web terminal) and have root access inside the container. You can `apt install` anything, pip install, etc.

### 3. The Ollama Path (Simplest)

```bash
# SSH into your instance
ssh -p <port> root@<ip>

# If using base Ubuntu template, install Ollama
curl -fsSL https://ollama.com/install.sh | sh

# Start Ollama (it auto-detects both A6000 GPUs)
ollama serve &

# Pull a model — this downloads the GGUF quantized weights
ollama pull qwen3:235b-a22b-q4_K_M    # ~55GB, takes a few minutes on fast connection
ollama pull llama3.1:70b-q6_K          # ~58GB, alternative

# Test it
ollama run qwen3:235b-a22b-q4_K_M "Explain Kubernetes in 3 sentences"

# Check GPU usage
nvidia-smi
```

Ollama automatically splits the model across both GPUs. It exposes an **OpenAI-compatible API** on `localhost:11434`, which is what your agents will talk to.

### 4. The vLLM Path (Better for Multi-Agent)

vLLM has proper continuous batching — much better throughput when 3 agents hit it simultaneously:

```bash
# Using vllm Docker template, or install manually:
pip install vllm

# Serve a model with tensor parallelism across 2 GPUs
vllm serve Qwen/Qwen3-235B-A22B-AWQ \
  --tensor-parallel-size 2 \
  --max-model-len 16384 \
  --gpu-memory-utilization 0.90 \
  --port 8000

# This exposes an OpenAI-compatible API at localhost:8000
# Test it:
curl http://localhost:8000/v1/chat/completions \
  -H "Content-Type: application/json" \
  -d '{"model": "Qwen/Qwen3-235B-A22B-AWQ", "messages": [{"role": "user", "content": "Hello"}]}'
```

vLLM uses HuggingFace model IDs and downloads weights automatically. AWQ/GPTQ quantized models are preferred for vLLM (vs GGUF for Ollama/llama.cpp).

### 5. Running Agents

Once the model is serving on an OpenAI-compatible endpoint, any agent framework works:

```python
# Example with a simple agent setup
from openai import OpenAI
import asyncio

client = OpenAI(base_url="http://localhost:8000/v1", api_key="none")

async def agent(name, task):
    response = client.chat.completions.create(
        model="Qwen/Qwen3-235B-A22B-AWQ",
        messages=[{"role": "user", "content": task}],
        stream=True
    )
    for chunk in response:
        print(f"[{name}] {chunk.choices[0].delta.content}", end="")

# Or use frameworks like CrewAI, AutoGen, LangGraph
# They all support OpenAI-compatible endpoints
```

## Practical Experimentation Workflow

A realistic first session might look like:

```
Day 1 (2-3 hours, ~€2-4):
├── Rent 2× A6000, Ollama template
├── Pull Qwen 3 235B-A22B Q4 + Llama 70B Q6
├── Run some prompts, compare quality subjectively
├── Check tok/s with: ollama run <model> --verbose
└── Decide which model you prefer

Day 2 (2-3 hours):
├── Switch to vLLM for multi-agent testing
├── Serve preferred model with tensor parallelism
├── Run 3 concurrent requests, measure throughput
├── Test with your actual consulting use cases
└── Try different context lengths, check degradation

Day 3 (optional):
├── Rent a 3× A6000 machine for comparison
├── Same benchmarks — is the extra cost worth it?
└── Or try Command-A 111B, DeepSeek-V3 at heavier quant
```

## Tips

- **Disk space**: Models are large. Make sure your instance has ≥150GB disk. Vast.ai charges extra for disk, but it's cheap (~€0.05/GB/month)
- **Persistence**: When you stop an instance, your data persists (you keep paying for disk). When you **destroy** it, everything is gone. Download anything you want to keep.
- **Port forwarding**: Vast.ai maps container ports to public ports. You can expose your vLLM/Ollama API and hit it from your local machine for testing — but be aware it's then publicly reachable (add auth or use SSH tunneling)
- **Cost control**: Use `vastai stop` to pause instances when not in use (you still pay for disk, but not GPU time)
- **Ollama vs vLLM**: Start with Ollama for simplicity and model quality comparison. Switch to vLLM when you're ready to benchmark multi-agent throughput seriously.

The whole thing is very low-friction. You can go from zero to chatting with a 235B model in under 15 minutes.