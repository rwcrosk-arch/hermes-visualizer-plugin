#!/usr/bin/env bash
#
# Hermes Visualizer Plugin Installer
# ===================================
# Installs the catgirl mood animation plugin for Hermes Agent.
#
# Usage:
#   bash install.sh              # install
#   bash install.sh --uninstall  # remove
#   bash install.sh --test       # test without installing
#
set -euo pipefail

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
MAGENTA='\033[1;35m'
BOLD='\033[1m'
NC='\033[0m'

PLUGIN_NAME="visualizer"
HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
PLUGIN_DIR="$HERMES_HOME/plugins/$PLUGIN_NAME"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

banner() {
    echo -e "${MAGENTA}"
    echo '  ============================================'
    echo '    🐱 Hermes Visualizer Plugin 🐱'
    echo '    Catgirl mood animations for terminal'
    echo '  ============================================'
    echo -e "${NC}"
}

check_deps() {
    local missing=0
    echo -e "${CYAN}Checking dependencies...${NC}"

    if command -v python3 &>/dev/null; then
        echo -e "  ${GREEN}✓${NC} Python 3: $(python3 --version 2>&1)"
    else
        echo -e "  ${RED}✗${NC} Python 3 not found"
        missing=1
    fi

    if command -v chafa &>/dev/null; then
        echo -e "  ${GREEN}✓${NC} Chafa: $(chafa --version 2>&1 | head -1)"
    else
        echo -e "  ${YELLOW}!${NC} Chafa not found (optional but recommended)"
        echo -e "    Install with:"
        echo -e "    ${CYAN}sudo apt install chafa${NC}   (Debian/Ubuntu)"
        echo -e "    ${CYAN}sudo dnf install chafa${NC}   (Fedora)"
        echo -e "    ${CYAN}brew install chafa${NC}       (macOS)"
    fi

    if python3 -c "import yaml" 2>/dev/null; then
        echo -e "  ${GREEN}✓${NC} PyYAML: available"
    else
        echo -e "  ${RED}✗${NC} PyYAML not found (required by Hermes plugin system)"
        echo -e "    Install with: ${CYAN}pip install pyyaml${NC}"
        missing=1
    fi

    echo ""
    return $missing
}

install() {
    banner
    echo -e "${BOLD}Installing visualizer plugin...${NC}\n"

    if ! check_deps; then
        echo -e "${RED}Missing required dependencies. Install them and retry.${NC}"
        exit 1
    fi

    if [ -d "$PLUGIN_DIR" ]; then
        echo -e "${YELLOW}Plugin already installed at: $PLUGIN_DIR${NC}"
        read -p "Overwrite? [y/N] " -n 1 -r
        echo ""
        if [[ ! $REPLY =~ ^[Yy]$ ]]; then
            echo "Aborted."
            exit 0
        fi
        rm -rf "$PLUGIN_DIR"
    fi

    mkdir -p "$PLUGIN_DIR"

    echo -e "${CYAN}Copying plugin files...${NC}"
    for file in plugin.yaml __init__.py schemas.py tools.py daemon.py skill.md README.md; do
        if [ -f "$SCRIPT_DIR/$file" ]; then
            cp "$SCRIPT_DIR/$file" "$PLUGIN_DIR/"
            echo -e "  ${GREEN}✓${NC} $file"
        else
            echo -e "  ${RED}✗${NC} $file (missing from source)"
        fi
    done

    if [ -d "$SCRIPT_DIR/animations" ]; then
        cp -r "$SCRIPT_DIR/animations" "$PLUGIN_DIR/"
        local count=$(find "$PLUGIN_DIR/animations" -type f 2>/dev/null | wc -l)
        echo -e "  ${GREEN}✓${NC} animations/ ($count files)"
    else
        mkdir -p "$PLUGIN_DIR/animations"
        for mood in happy curious working thinking sad excited sleeping surprised; do
            mkdir -p "$PLUGIN_DIR/animations/$mood"
        done
        echo -e "  ${GREEN}✓${NC} animations/ (8 empty mood dirs)"
    fi

    chmod +x "$PLUGIN_DIR/daemon.py"

    echo ""
    echo -e "${GREEN}${BOLD}✓ Installation complete!${NC}\n"
    echo -e "${BOLD}Quick Start:${NC}"
    echo -e "  1. Restart hermes:     ${CYAN}hermes${NC}"
    echo -e "  2. Start daemon:       ${CYAN}python3 $PLUGIN_DIR/daemon.py${NC}"
    echo -e "  3. Test:               ${CYAN}python3 $PLUGIN_DIR/daemon.py --test${NC}"
    echo ""
    echo -e "${BOLD}Available Tools:${NC}"
    echo -e "  show_mood      Display a mood animation"
    echo -e "  add_animation  Add GIF to mood library"
    echo -e "  list_moods     List all moods and animations"
    echo ""
    echo -e "${BOLD}Moods:${NC} happy curious working thinking sad excited sleeping surprised"
    echo ""
    echo -e "${YELLOW}🐱 Don\'t forget to start the daemon in a separate terminal!${NC}"
}

uninstall() {
    banner
    echo -e "${BOLD}Uninstalling visualizer plugin...${NC}\n"

    if [ ! -d "$PLUGIN_DIR" ]; then
        echo -e "${YELLOW}Plugin not installed at: $PLUGIN_DIR${NC}"
        exit 0
    fi

    if [ -f "$PLUGIN_DIR/daemon.pid" ]; then
        local pid=$(cat "$PLUGIN_DIR/daemon.pid" 2>/dev/null)
        if [ -n "$pid" ] && kill -0 "$pid" 2>/dev/null; then
            kill "$pid" 2>/dev/null
            echo -e "  ${GREEN}✓${NC} Stopped daemon (PID: $pid)"
        fi
    fi

    rm -f "$PLUGIN_DIR/events.pipe" "$PLUGIN_DIR/daemon.pid"
    rm -rf "$PLUGIN_DIR"
    echo -e "  ${GREEN}✓${NC} Removed $PLUGIN_DIR"

    echo ""
    echo -e "${GREEN}${BOLD}✓ Uninstall complete!${NC}"
    echo -e "Restart hermes to fully unload the plugin."
}

test_install() {
    banner
    echo -e "${BOLD}Testing visualizer plugin (not installing)...${NC}\n"
    check_deps

    echo -e "${CYAN}Testing daemon...${NC}"
    if python3 "$SCRIPT_DIR/daemon.py" --list-moods; then
        echo -e "\n${GREEN}${BOLD}✓ Test passed!${NC}"
    else
        echo -e "\n${RED}${BOLD}✗ Test failed!${NC}"
    fi
}

case "${1:-}" in
    --uninstall|-u)
        uninstall
        ;;
    --test|-t)
        test_install
        ;;
    --help|-h)
        banner
        echo "Usage:"
        echo "  bash install.sh              Install plugin"
        echo "  bash install.sh --uninstall  Remove plugin"
        echo "  bash install.sh --test       Test without installing"
        echo "  bash install.sh --help       Show this help"
        ;;
    *)
        install
        ;;
esac
