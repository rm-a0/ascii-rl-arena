#!/usr/bin/env bash
# Train PPO, PPO without the clip, the actor-critic (two learning rates) and SB3 on each
# seed, then test and plot them.
# Usage: scripts/experiment.sh [steps per run]. Default: 10M steps.
# A short check: SEEDS=0 scripts/experiment.sh 500000
set -euo pipefail
cd "$(dirname "$0")/.."

usage() {
    echo "usage: scripts/experiment.sh [steps per run, default 10000000]"
    echo "environment: SEEDS (default \"0 1 2 3 4\"), JOBS (runs at the same time, default 4)"
    echo "short check: SEEDS=0 scripts/experiment.sh 500000"
}
case "${1:-}" in
    -h | --help)
        usage
        exit 0
        ;;
esac
STEPS=${1:-10000000}
if ! [[ "$STEPS" =~ ^[0-9]+$ ]]; then
    echo "error: the steps per run must be a whole number, not '$STEPS'" >&2
    usage >&2
    exit 1
fi

SEEDS=${SEEDS:-0 1 2 3 4}
JOBS=${JOBS:-4} # runs at the same time
export OMP_NUM_THREADS=1 # one core per run

runs=$((5 * $(wc -w <<< "$SEEDS")))
echo "Training $runs runs of $STEPS steps, $JOBS at a time. Each line below is a run that ended."
for seed in $SEEDS; do
    echo "train.ppo --seed $seed --steps $STEPS"
    # PPO with a clip range that never acts, to measure what the clip does.
    echo "train.ppo --name ppo-noclip --seed $seed --steps $STEPS --ppo.clip-range 1e9"
    # One gradient step on the whole rollout: the ratio stays 1 and the clip never acts.
    echo "train.ppo --name ac --seed $seed --steps $STEPS --ppo.n-epochs 1 --ppo.batch-size 4096"
    # The same with the learning rate chosen on the training curve of seed 0 (runs/sweep/).
    echo "train.ppo --name ac-tuned --seed $seed --steps $STEPS --ppo.n-epochs 1 --ppo.batch-size 4096 --ppo.learning-rate 3e-3"
    echo "train.sb3 --seed $seed --steps $STEPS"
done | xargs -P "$JOBS" -I{} sh -c 'uv run python -m {} > /dev/null && echo "done: {}"'

echo "Testing the models in runs/ on the held-out fights."
uv run python -m train.eval
uv run python -m train.plot
