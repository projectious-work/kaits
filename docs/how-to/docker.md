# Run with Docker

## Dev Container

kaits includes a dev container configuration in `.devcontainer/`. This is the recommended way to run the project in a consistent, reproducible environment with all dependencies pre-installed.

The dev container is defined by `.devcontainer/Dockerfile` and (optionally) `.devcontainer/devcontainer.json`. It is based on a Python 3.13 base image with `uv`, Node.js (required by Reflex's frontend build), and other tools pre-installed.

### With VS Code

1. Install the [Dev Containers extension](https://marketplace.visualstudio.com/items?itemName=ms-vscode-remote.remote-containers).
2. Clone the repo and open it in VS Code:
   ```bash
   git clone https://github.com/projectious-work/kaits.git
   code kaits
   ```
3. When prompted, select **Reopen in Container**. VS Code builds the container image and opens the project inside it. This takes a few minutes on the first build.
4. Once inside the container, set your API key and start the app:
   ```bash
   export ANTHROPIC_API_KEY=sk-ant-...
   uv run reflex init
   uv run reflex run
   ```

### With GitHub Codespaces

Open the repo on GitHub and select **Code → Codespaces → Create codespace on main**. The dev container starts automatically. Set `ANTHROPIC_API_KEY` as a Codespace secret in your GitHub settings to avoid entering it each time.

### With the Dev Container CLI

```bash
npm install -g @devcontainers/cli
devcontainer up --workspace-folder .
devcontainer exec --workspace-folder . bash
```

### With Podman

Podman Desktop and other OCI-compatible runtimes with dev container support can be used as drop-in alternatives to Docker Desktop.

## Persisting System Dependencies

If you install system packages inside a running container (e.g. `apt-get install some-tool`), add them to `.devcontainer/Dockerfile` before the next rebuild:

```dockerfile
RUN apt-get update && apt-get install -y \
    some-tool \
    && rm -rf /var/lib/apt/lists/*
```

Packages installed directly in a running container are ephemeral — they are lost when the container is rebuilt. The rule: if you install it, make it persistent in the Dockerfile.

## Standalone Docker Deployment

A standalone Docker image and Docker Compose configuration for production deployment are planned for **Phase 3**. This will include:

- A multi-stage Dockerfile that builds the Reflex frontend assets and packages the Python application.
- A `docker-compose.yml` covering the web app, PostgreSQL, and Redis.
- A Helm chart for Kubernetes deployment.

!!! info
    Until Phase 3, the dev container is suitable for local development and personal use. For self-hosted production deployments in the meantime, run the application directly with `uv run reflex run` in a Python 3.13+ environment and manage process supervision yourself (systemd, supervisord, etc.).
