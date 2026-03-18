#!/usr/bin/env bash
# =============================================================================
# host-audio-setup.sh — Set up PulseAudio on macOS for dev-container audio
#
# This script:
#   1. Installs PulseAudio via Homebrew (if not already installed)
#   2. Configures PulseAudio to accept TCP connections on port 4714
#   3. Creates a launchd plist so PulseAudio starts on login (survives reboots)
#   4. Starts the PulseAudio daemon
#
# Usage:
#   ./scripts/host-audio-setup.sh          # Install & configure
#   ./scripts/host-audio-setup.sh status   # Check if running
#   ./scripts/host-audio-setup.sh remove   # Remove launchd service
# =============================================================================
set -euo pipefail

PULSE_PORT=4714
PLIST_LABEL="com.pulseaudio.daemon"
PLIST_PATH="$HOME/Library/LaunchAgents/${PLIST_LABEL}.plist"

bold=$'\e[1m'
cyan=$'\e[36m'
green=$'\e[32m'
yellow=$'\e[33m'
red=$'\e[31m'
reset=$'\e[0m'

info()  { echo "${cyan}${bold}==>${reset} $*"; }
ok()    { echo "${green}${bold} ✓${reset} $*"; }
warn()  { echo "${yellow}${bold}  !${reset} $*"; }
die()   { echo "${red}${bold}ERR${reset} $*" >&2; exit 1; }

# ── Check we're on macOS ────────────────────────────────────────────────────
[[ "$(uname)" == "Darwin" ]] || die "This script is for macOS only."

# ── Status command ──────────────────────────────────────────────────────────
cmd_status() {
  if launchctl list "${PLIST_LABEL}" &>/dev/null; then
    ok "PulseAudio launchd service is loaded."
  else
    warn "PulseAudio launchd service is NOT loaded."
  fi

  if pgrep -x pulseaudio &>/dev/null; then
    ok "PulseAudio is running (PID $(pgrep -x pulseaudio))."
  else
    warn "PulseAudio is NOT running."
  fi

  if lsof -iTCP:"${PULSE_PORT}" -sTCP:LISTEN &>/dev/null; then
    ok "Port ${PULSE_PORT} is listening."
  else
    warn "Port ${PULSE_PORT} is NOT listening."
  fi
}

# ── Remove command ──────────────────────────────────────────────────────────
cmd_remove() {
  info "Removing PulseAudio launchd service…"
  if launchctl list "${PLIST_LABEL}" &>/dev/null; then
    launchctl unload "${PLIST_PATH}" 2>/dev/null || true
  fi
  rm -f "${PLIST_PATH}"
  ok "Removed. PulseAudio will no longer start on login."
  echo "  To also uninstall: brew uninstall pulseaudio"
}

# ── Install command (default) ──────────────────────────────────────────────
cmd_install() {
  # 1. Install PulseAudio
  if command -v pulseaudio &>/dev/null; then
    ok "PulseAudio already installed."
  else
    info "Installing PulseAudio via Homebrew…"
    command -v brew &>/dev/null || die "Homebrew is required. Install from https://brew.sh"
    brew install pulseaudio
    ok "PulseAudio installed."
  fi

  # 2. Find PulseAudio binary path
  local pulse_bin
  pulse_bin="$(command -v pulseaudio)"

  # 3. Configure PulseAudio for TCP on port 4714
  local pa_config_dir="$HOME/.config/pulse"
  local pa_default="/etc/pulse/default.pa"
  local pa_user="${pa_config_dir}/default.pa"

  mkdir -p "${pa_config_dir}"

  # Only modify if not already configured
  if [[ -f "${pa_user}" ]] && grep -q "module-native-protocol-tcp.*port=${PULSE_PORT}" "${pa_user}"; then
    ok "PulseAudio TCP config already present."
  else
    info "Configuring PulseAudio TCP listener on port ${PULSE_PORT}…"

    # Start from system default if user config doesn't exist
    if [[ ! -f "${pa_user}" ]]; then
      if [[ -f "${pa_default}" ]]; then
        cp "${pa_default}" "${pa_user}"
      else
        # Homebrew may place it elsewhere
        local brew_default
        brew_default="$(brew --prefix)/etc/pulse/default.pa"
        if [[ -f "${brew_default}" ]]; then
          cp "${brew_default}" "${pa_user}"
        else
          die "Cannot find default.pa — create ${pa_user} manually."
        fi
      fi
    fi

    # Append TCP module
    cat >> "${pa_user}" << EOF

# dev-container audio: accept TCP connections on port ${PULSE_PORT}
load-module module-native-protocol-tcp port=${PULSE_PORT} auth-anonymous=1
EOF
    ok "TCP listener configured."
  fi

  # 4. Create launchd plist for auto-start
  info "Creating launchd service for PulseAudio…"
  mkdir -p "$HOME/Library/LaunchAgents"
  cat > "${PLIST_PATH}" << EOF
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN"
  "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
  <key>Label</key>
  <string>${PLIST_LABEL}</string>
  <key>ProgramArguments</key>
  <array>
    <string>${pulse_bin}</string>
    <string>--exit-idle-time=-1</string>
    <string>--log-target=syslog</string>
  </array>
  <key>RunAtLoad</key>
  <true/>
  <key>KeepAlive</key>
  <true/>
</dict>
</plist>
EOF
  ok "Launchd plist created at ${PLIST_PATH}"

  # 5. Load and start
  info "Loading PulseAudio service…"
  # Unload first if already loaded (idempotent)
  launchctl unload "${PLIST_PATH}" 2>/dev/null || true
  launchctl load "${PLIST_PATH}"
  ok "PulseAudio service loaded and will start on every login."

  echo ""
  info "Verifying…"
  sleep 1
  cmd_status
}

# ── Entrypoint ──────────────────────────────────────────────────────────────
case "${1:-install}" in
  install)        cmd_install ;;
  status)         cmd_status  ;;
  remove|uninstall) cmd_remove ;;
  help|--help|-h)
    echo "Usage: $0 [install|status|remove]"
    echo "  install  — Install & configure PulseAudio (default)"
    echo "  status   — Check if PulseAudio is running"
    echo "  remove   — Remove launchd auto-start"
    ;;
  *) die "Unknown command: $1" ;;
esac
