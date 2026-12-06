#!/usr/bin/env bash
set -euo pipefail

# --- Mode flags ---
do_build=false
do_run=false

# --- Build settings ---
image_name="my-local-grader:latest"
no_cache=true   # default: yes (--no-cache)

# --- Required run settings (must be provided when running) ---
workspace_dir=""
exercise=""

# --- Default run settings (overridable) ---
course="2026WS-eidp"
student="alice"
job_kind="grade"

usage() {
  cat <<'EOF'
Usage: ./run.sh [-b] [-r] [-c 0|1] -w <workspace_dir> -e <exercise> [-C <course>] [-s <student>] [-j <job_kind>] [-h]

Modes (if neither -b nor -r is given, both run):
  -b              Build the Docker image
  -r              Run the Docker container

Build options:
  -c <0|1>        Use --no-cache (default: 1 = yes, 0 = use cache)

Required run options (required whenever -r is active):
  -w <dir>        Host directory mounted to /workspace
  -e <exercise>   EXERCISE environment variable (e.g., exercise-07)

Optional run overrides:
  -C <course>     COURSE environment variable (default: 2026WS-eidp)
  -s <student>    STUDENT environment variable (default: alice)
  -j <job_kind>   JOB_KIND environment variable (default: grade)
  -h              Show this help message
EOF
}

while getopts ":brc:w:e:C:s:j:h" opt; do
  case "$opt" in
    b) do_build=true ;;
    r) do_run=true ;;
    c)
      case "$OPTARG" in
        1|true|yes) no_cache=true ;;
        0|false|no) no_cache=false ;;
        *)
          echo "Error: -c must be 1 (no-cache) or 0 (allow cache)." >&2
          exit 1
          ;;
      esac
      ;;
    w) workspace_dir="$OPTARG" ;;
    e) exercise="$OPTARG" ;;
    C) course="$OPTARG" ;;
    s) student="$OPTARG" ;;
    j) job_kind="$OPTARG" ;;
    h)
      usage
      exit 0
      ;;
    \?)
      echo "Invalid option: -$OPTARG" >&2
      usage
      exit 1
      ;;
    :)
      echo "Option -$OPTARG requires an argument." >&2
      usage
      exit 1
      ;;
  esac
done

# Default to both build and run when neither -b nor -r is passed
if ! $do_build && ! $do_run; then
  do_build=true
  do_run=true
fi

# Validate required parameters whenever the run step will execute
if $do_run; then
  if [[ -z "$workspace_dir" || -z "$exercise" ]]; then
    echo "Error: -w (workspace directory) and -e (exercise) are required when running." >&2
    usage
    exit 1
  fi
  if [[ ! -d "$workspace_dir" ]]; then
    echo "Error: workspace directory does not exist: $workspace_dir" >&2
    exit 1
  fi
fi

if $do_build; then
  build_args=(-t "$image_name" .)
  if $no_cache; then
    build_args+=(--no-cache)
  fi
  echo "Building $image_name (no_cache=$no_cache)..."
  docker build "${build_args[@]}"
fi

if $do_run; then
  echo "Running $image_name for exercise=$exercise, student=$student..."
  docker run --rm \
    -e "COURSE=$course" \
    -e "STUDENT=$student" \
    -e "EXERCISE=$exercise" \
    -e "JOB_KIND=$job_kind" \
    -v "$workspace_dir:/workspace" \
    "$image_name"
fi