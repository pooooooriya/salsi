#!/usr/bin/env bash
# Install the salsi skill into whichever agent tools are present.
#
#   ./install.sh              interactive: shows what it found, asks
#   ./install.sh --all        install everywhere it detects
#   ./install.sh claude cursor    install into named targets only
#   ./install.sh --list       just report what is detected
#   ./install.sh --bundle DIR build a self-contained skill folder (for claude.ai)
#
# Targets: claude, claude-project, codex, cursor, windsurf, cline, continue, zed
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SKILL_DIR="$ROOT/skills/salsi"
ADAPTERS="$ROOT/skills/adapters"

bold() { printf '\033[1m%s\033[0m\n' "$1"; }
ok()   { printf '  \033[32m✓\033[0m %s\n' "$1"; }
skip() { printf '  \033[2m·\033[0m %s\n' "$1"; }
warn() { printf '  \033[33m!\033[0m %s\n' "$1"; }

# Assemble a self-contained copy of the skill at $1.
#
# The skill ships the engine and the full lexicon alongside its instructions,
# rather than assuming `pip install` has happened. Without this, installing the
# skill would give an assistant only the ~119-word offline table, and the other
# twenty thousand Pasban words would be unreachable — which is most of the point
# of the skill. It also sidesteps PEP 668, which blocks pip on many systems.
bundle_skill() {
  local dest="$1"
  rm -rf "$dest"
  mkdir -p "$dest/engine" "$dest/bin"
  cp -R "$SKILL_DIR/." "$dest/"
  cp -R "$ROOT/salsi" "$dest/engine/salsi"
  find "$dest/engine" -name '__pycache__' -type d -exec rm -rf {} + 2>/dev/null || true
  cat > "$dest/bin/salsi" <<'SHIM'
#!/usr/bin/env bash
# Runs the bundled engine without installing anything.
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
exec env PYTHONPATH="$DIR/engine${PYTHONPATH:+:$PYTHONPATH}" python3 -m salsi "$@"
SHIM
  chmod +x "$dest/bin/salsi"
}

# Each target: a marker that means "this tool is in use" and an install action.
detect() {
  case "$1" in
    claude)         [ -d "$HOME/.claude" ] ;;
    claude-project) [ -d "$PWD/.claude" ] ;;
    codex)          [ -d "$HOME/.codex" ] || [ -f "$PWD/AGENTS.md" ] ;;
    cursor)         [ -d "$HOME/.cursor" ] || [ -d "$PWD/.cursor" ] ;;
    windsurf)       [ -d "$HOME/.codeium" ] || [ -d "$PWD/.windsurf" ] ;;
    cline)          [ -d "$PWD/.clinerules" ] ;;
    continue)       [ -d "$HOME/.continue" ] || [ -d "$PWD/.continue" ] ;;
    zed)            [ -d "$HOME/.config/zed" ] ;;
    *)              return 1 ;;
  esac
}

install_to() {
  case "$1" in
    claude)
      bundle_skill "$HOME/.claude/skills/salsi"
      ok "Claude Code (user)    ~/.claude/skills/salsi/  (with the full lexicon)"
      ;;
    claude-project)
      bundle_skill "$PWD/.claude/skills/salsi"
      ok "Claude Code (project) .claude/skills/salsi/  (with the full lexicon)"
      ;;
    codex)
      local target="$PWD/AGENTS.md"
      if [ -f "$target" ] && grep -q "salsi" "$target"; then
        skip "Codex                 AGENTS.md already mentions salsi"
      else
        printf '\n' >> "$target"
        cat "$ADAPTERS/AGENTS.md" >> "$target"
        ok "Codex                 appended to AGENTS.md"
      fi
      ;;
    cursor)
      mkdir -p "$PWD/.cursor/rules"
      cp "$ADAPTERS/salsi.mdc" "$PWD/.cursor/rules/salsi.mdc"
      ok "Cursor                .cursor/rules/salsi.mdc"
      ;;
    windsurf)
      mkdir -p "$PWD/.windsurf/rules"
      cp "$ADAPTERS/PROMPT.md" "$PWD/.windsurf/rules/salsi.md"
      ok "Windsurf              .windsurf/rules/salsi.md"
      ;;
    cline)
      mkdir -p "$PWD/.clinerules"
      cp "$ADAPTERS/PROMPT.md" "$PWD/.clinerules/salsi.md"
      ok "Cline                 .clinerules/salsi.md"
      ;;
    continue)
      mkdir -p "$PWD/.continue/rules"
      cp "$ADAPTERS/PROMPT.md" "$PWD/.continue/rules/salsi.md"
      ok "Continue              .continue/rules/salsi.md"
      ;;
    zed)
      cat "$ADAPTERS/PROMPT.md" >> "$PWD/.rules"
      ok "Zed                   appended to .rules"
      ;;
  esac
}

ALL_TARGETS=(claude claude-project codex cursor windsurf cline continue zed)

bold "سالسی — installing the skill"
echo

case "${1:-}" in
  --bundle)
    dest="${2:-$PWD/salsi}"
    bundle_skill "$dest"
    ok "self-contained skill at $dest"
    echo "     upload it to claude.ai, or copy it anywhere — no pip needed"
    exit 0
    ;;
  --list)
    for t in "${ALL_TARGETS[@]}"; do
      if detect "$t"; then ok "detected: $t"; else skip "not found: $t"; fi
    done
    exit 0
    ;;
  --all)
    for t in "${ALL_TARGETS[@]}"; do detect "$t" && install_to "$t"; done
    ;;
  "")
    found=()
    for t in "${ALL_TARGETS[@]}"; do detect "$t" && found+=("$t"); done
    if [ ${#found[@]} -eq 0 ]; then
      warn "no agent tools detected here."
      echo "     Install by hand: skills/salsi/reference/install.md"
      exit 0
    fi
    echo "Detected: ${found[*]}"
    read -rp "Install into all of them? [Y/n] " reply
    case "$reply" in [nN]*) echo "nothing done."; exit 0 ;; esac
    for t in "${found[@]}"; do install_to "$t"; done
    ;;
  *)
    for t in "$@"; do install_to "$t"; done
    ;;
esac

echo
if command -v parsi >/dev/null 2>&1; then
  ok "parsi is on your PATH: $(salsi --version 2>/dev/null || echo installed)"
else
  ok "no pip install needed — each skill carries its own engine and lexicon"
fi
echo
echo "Word list by پاسبان — https://pasbans.ir"
