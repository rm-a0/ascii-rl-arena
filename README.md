# ascii-rl-arena

https://github.com/user-attachments/assets/db1b33fd-8372-44c8-b084-ffc571ddae4d

A 2D side-view boss fight, simulated in Rust and rendered as ASCII art in the terminal.
A reinforcement learning agent, the wanderer, learns to beat a scripted boss, the moth.

To install and run the course experiment (SFC 2026/27), read [Experiment](#experiment).
In the submission archive, `report.pdf` is the technical report and `results/` holds the
trained models and logs. The sections after the experiment list the design
decisions and the open questions of the game.

## Experiment

The experiment compares variants of our own actor-critic training on the same env,
with Stable-Baselines3 (SB3) as the reference. The agent is the wanderer. Its opponent is
the scripted moth.

| Method | Command name | Update on each rollout of 4096 steps |
| -- | -- | -- |
| PPO | `ppo` | 4 epochs of 4 minibatches, clipped ratio. `train/ppo.py` |
| PPO, no clip | `ppo-noclip` | As `ppo`, with a clip range of 1e9 that never acts |
| Actor-critic, lr 3e-4 | `ac` | 1 gradient step on the whole rollout. The ratio stays 1, so the clip never acts |
| Actor-critic, lr 3e-3 | `ac-tuned` | As `ac`, with a 10 times larger learning rate |
| SB3 PPO | `sb3` | The same settings as `ppo`, in SB3. `train/sb3.py` |

All methods use the same network size (two hidden layers of 64) and the same settings in
`train/config.py`, except where the table says otherwise. Every setting is also a
command-line flag: add `--help` to a `train.*` command.

The learning rate of `ac-tuned` was chosen from 1e-3, 3e-3 and 1e-2 by the training win
rate of seed 0 (`results/sweep/` in the submission archive), not by the test. 1e-3 learned too slowly, and with 1e-2
the policy collapsed to fixed moves.

### Install

Unpack the archive. It has one folder, `<n>-<login>/`: run every command below in it.
The install needs no admin rights. It puts Rust and uv into your home folder and the
Python packages into `.venv`. It needs a C compiler (`cc`), which Rust uses as its linker.

```sh
scripts/install.sh
export PATH="$HOME/.cargo/bin:$HOME/.local/bin:$PATH"   # in each new shell
```

### Run

| Command | What it does | 12 threads | Course VM, 2 cores |
| -- | -- | -- | -- |
| `SEEDS=0 scripts/experiment.sh 500000` | Short variant: each method on seed 0 for 0.5M steps, then test and plot | 1 min | 1.5 min |
| `scripts/experiment.sh` | Main experiment: each method on seeds 0 to 4 for 10M steps, then test and plot | about 70 min | about 2.5 hours |
| `uv run python -m train.ppo --seed 3` | One training run of 5M steps, the default | 5 min | 5–10 min |
| `uv run python -m train.eval` | Test every model in `runs/` | 1 min | 1 min |
| `uv run python -m train.plot` | Draw the training curves into `runs/plots/` | seconds | seconds |

The short variant checks that every part runs. 0.5M steps are too few to learn, so expect
a win rate near 0 %. The agents learn to win after about 2M steps. To see trained agents,
test the models from the archive (see [Trained models](#trained-models)).

Each run writes `runs/<method>/seed<k>/`: `config.json`, `progress.csv` (one row per
update), the model (`model.pt` or SB3's `model.zip`) and, after the test, `eval.json`.
`eval.json` holds the test results and how often the agent chose each option (the
strategy table of the report). A new run with the same method and seed replaces these
files.

### Play the game

To see what the agent trains against, play the wanderer against the moth yourself:

```sh
make run      # or: cargo run -p arena-render --example preview
```

| Key | Action |
| -- | -- |
| `a`, `d` | move left, right |
| space | jump |
| left mouse button | attack with the sword |
| right mouse button | cast the orb (once per 5 s) |
| Shift | dash (only in terminals that report Shift on its own, such as kitty) |
| `p`, `r`, `n` | pause, restart, other arena |
| `-`, `=` | slower, faster |
| Esc | quit |

The first start compiles the game for about a minute. The fight starts paused: press
`p` to play. The moth has 20 hit points and the wanderer 5, and the moth attacks at once.
The fight needs a terminal of at least 192 × 44 characters: until it fits, the game shows
a message. Use full screen and zoom out, for example with Ctrl+- (two or three times) in
GNOME Terminal. In kitty, `scripts/preview.sh` sets the
font size for you, and a held key stays held; in other terminals a held key repeats.

### Parameters

Add `--help` to a `train.*` command for the full list, or run `scripts/experiment.sh --help`. `train.ppo` and `train.sb3` share these:

| Parameter | Default | Meaning |
| -- | -- | -- |
| `--name` | `ppo`, `sb3` | Folder of the run: `runs/<name>/seed<seed>` |
| `--seed` | 0 | Seed of the network weights and of the fights. Run `k` plays fight seeds from `k × 10⁹` |
| `--steps` | 5000000 | Env steps of the whole run, over all envs. `scripts/experiment.sh` uses 10M |
| `--num-envs` | 16 | Fights that run at the same time |
| `--hidden` | 64 | Units in each of the two hidden layers |
| `--log-interval` | 5 | Updates between two lines on the terminal |
| `--ppo.n-steps` | 256 | Steps of each env in one rollout. One update uses `num-envs × n-steps` steps |
| `--ppo.batch-size` | 1024 | Steps in one minibatch |
| `--ppo.n-epochs` | 4 | Passes over each rollout |
| `--ppo.learning-rate` | 0.0003 | Step size of Adam |
| `--ppo.gamma` | 0.99 | Discount of future rewards |
| `--ppo.gae-lambda` | 0.95 | λ of the advantage estimate (GAE) |
| `--ppo.clip-range` | 0.2 | Limit of the probability ratio in the PPO loss |
| `--ppo.ent-coef` | 0.01 | Weight of the entropy bonus |
| `--ppo.vf-coef` | 0.5 | Weight of the value loss |
| `--ppo.max-grad-norm` | 0.5 | Largest gradient norm |

`train.eval` takes `--runs` (the folder to test, default `runs`) and `--fights` (default
1000). `train.plot` takes `--runs` and `--out` (default `runs/plots`).

### Trained models

The submission archive holds the models and logs of the experiment below in `results/`.
To fit the 5 MB limit of the faculty system, its logs are rounded to 6 significant digits,
which changes no result, and the figures are left out: `report.pdf` shows them. No training run writes there, so a test run cannot replace the models.
The two commands below test the trained models on the held-out fights and draw their
curves again into `results/plots/`; the test rewrites `eval.json` in `results/` with the
same values:

```sh
uv run python -m train.eval --runs results
uv run python -m train.plot --runs results --out results/plots
```

### Seeds and the test

The seed sets the network weights and the fights. Training run `k` plays fight seeds
from `k × 10⁹` upward, so no two runs share a fight. The test plays 1000 fights with
seeds from 2⁶², which no training run reaches. No setting was tuned on the test fights.
The test reports the greedy policy (the likeliest option in each slot) and the sampled
policy.

### Results

From `scripts/experiment.sh`, with the training code of commit `943deed` (later commits
change only comments, scripts and plots): 10M steps per run, 5 seeds per method. Test
values are the mean ± standard deviation over the 5 seeds.

| Method | Test win, greedy | Test win, sampled | Test reward | Training steps to 50 % win | to 90 % win |
| -- | -- | -- | -- | -- | -- |
| PPO | 1.00 ± 0.01 | 0.99 ± 0.02 | 29.3 ± 0.7 | 2.2M ± 0.4M | 3.6M ± 0.1M |
| PPO, no clip | 0.99 ± 0.01 | 0.98 ± 0.02 | 28.9 ± 0.9 | 3.2M ± 1.1M | 4.9M ± 1.0M |
| SB3 PPO | 1.00 ± 0.00 | 0.99 ± 0.01 | 29.1 ± 0.5 | 2.3M ± 0.6M | 3.6M ± 0.6M |
| Actor-critic, lr 3e-3 | 0.99 ± 0.02 | 0.99 ± 0.03 | 29.2 ± 1.1 | 3.2M ± 0.5M | 4.6M ± 0.7M |
| Actor-critic, lr 3e-4 | 0.07 ± 0.06 | 0.11 ± 0.06 | −3.1 ± 4.3 | not reached | not reached |

Hardware: Intel Core i5-11400H (6 cores, 12 threads), 16 GB RAM, no GPU. Each run used
one core, with 5 or 6 runs at a time. One run took 10–13 minutes (PPO, SB3) or 8–10
minutes (actor-critic). The whole experiment takes about 70 minutes. The submission archive holds the trained
models and the figures in `results/` (see [Trained models](#trained-models)).

## Goals

- Learn Rust by writing the simulation by hand.
- Learn reinforcement learning by training a boss.
- Render the fight in the terminal with a high visual quality: animated sprites, color
  and effects, not a plain text UI.
- Make the opponent pluggable: a scripted bot, a human player, or another learning agent
  with a different move set.

## Decisions

| Topic | Decision |
| -- | -- |
| Language | Rust for the simulation and the renderer. Python for training |
| View | 2D side view: one floor, gravity, jump, dash |
| Learner | The wanderer, against the scripted moth boss. The boss as the learner is planned |
| Opponents | Any fighter can face any other. Each fighter gets its actions from a controller: keyboard, scripted bot or trained policy |
| Order of work | Easiest setup first: a scripted boss against a human, then a learning boss against a scripted player bot. Human opponents and other learning agents come after that |
| First mechanics | Hollow Knight: the Knight as the player and Hornet as the boss |
| Later mechanics | Other games, for example 2D versions of Elden Ring bosses |
| Mechanic structure | No scripting language. Moves and mechanics are Rust code that follows a common structure, so that a new move or mechanic is cheap to add |
| Training | PPO in Python. The Rust simulation is exposed to Python through PyO3 |
| Trained policy in the game | Planned, not built yet: exported to ONNX and run from Rust |
| Reward | Configurable, not fixed in code |
| Frame size | A fixed grid of 192 × 44 cells, centered in the terminal, so the art is made for one size. With kitty, `scripts/preview.sh` sets the font size so that the grid fills the screen |
| Art | Hand-made ASCII art files in `crates/arena-render/art/`: two arenas (`hollow.txt`, `lake.txt`) and the frames of each fighter. Fighters are drawn facing right and mirrored for facing left. A frame can also set cell background colors, for light such as a lantern's glow. A background can start as a picture converted to ASCII, then adjusted by hand |
| Camera | Fixed. The arena is centered and does not scroll. The grid shows about 310 world pixels across, and the small fighter is 7 rows tall. The background is drawn for an arena 294 world pixels wide |
| Output | The current terminal first. Frame composition is separate from output, so that other outputs can be added later |

## Architecture rules

- **The simulation is deterministic.** The same seed and the same actions give the same
  fight. This makes replays and regression tests possible.
- **The simulation does no I/O and no drawing.** Controllers and renderers are outside
  it.
- **The renderer only reads the simulation.** Visual state, such as particles and
  screen shake, never changes the fight.
- **Fighters interact only through shared data and events.** The simulation resolves
  every fight with the same rules.
- **Observations are relative to the observing fighter,** so one policy can play either
  side.
- **A trait is generalized only when two fighters need it.**

## Open questions

**Action space.** One option is to give the two sides different kinds of action:

- The player gets raw buttons every frame. Buttons combine, and hold time matters.
- The boss chooses one committed move, such as a lunge or a jump back, and chooses again
  when the move ends. This is how the Hollow Knight boss AI works.

**Fairness.** Cooldowns and frame data limit each move, but not when the boss uses it.
Hornet in Hollow Knight is fair partly because her AI waits between attacks and reacts
late. A policy with her exact move set can counter each attack on its first frame,
punish every heal, and chain attacks with no gap. Possible limits are an observation
delay, a minimum pause between moves, telegraphs that cannot be cancelled, and
cooldowns per move. These limits can be settings, like the reward.

**Training on human fights.** A recorded fight cannot train the boss as a plain replay,
because the replay does not react to the boss. Options are to start training episodes
from states in a recording, to train a bot that imitates the human (behavior cloning),
and to keep the replay as one opponent in a pool. A boss must handle more than one play
style, so evaluation needs a win rate per opponent.

**Art.** Each fighter has a hand-made idle loop and one pose for each state and move.
There are two arenas, each with two frames: a mossy hollow with a ruined arch, and a
moonlit lake with a stone bridge. The `n` key in the preview switches between them. Hit
effects and the HUD are not made yet. Run the preview with `make kitty` in kitty, or with
`make run` in any terminal. `make` lists all commands.

**Own window.** A window that the game opens itself would give a fixed font and color
scheme instead of the terminal's.

## License

MIT OR Apache-2.0, at your option. [LICENSE](LICENSE) holds both texts. [SOURCES.md](SOURCES.md) lists every outside source.

## AI agents

[CLAUDE.md](CLAUDE.md) states what an AI agent may write in this repository and what it
only reviews.
