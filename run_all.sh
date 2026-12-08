#!/usr/bin/env bash
# Usage: ./run_all.sh [offline|api]   (default offline; api needs ANTHROPIC_API_KEY)
set -euo pipefail
MODE="${1:-offline}"
cd "$(dirname "$0")/src"
python classify.py --mode "$MODE"
python generate_replies.py --mode "$MODE"
python export_results.py
python validate.py
