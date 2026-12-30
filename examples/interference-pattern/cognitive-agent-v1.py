#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse

import gymnasium as gym
import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from tensorflow import keras
from ns3gym import ns3env

def save_learning_plot(steps, rewards, output):
    """Render the measured episode metrics in a GitHub-friendly palette."""
    background = "#0d1117"
    panel = "#161b22"
    ink = "#f0f6fc"
    muted = "#b1bac4"
    grid = "#30363d"
    with mpl.rc_context({"font.family": "DejaVu Sans", "font.size": 11}):
        figure, axes = plt.subplots(
            2, 1, sharex=True, figsize=(10, 5.2), layout="constrained",
            facecolor=background,
        )
        figure.suptitle("Cognitive radio learning", color=ink, fontsize=22, fontweight="bold")
        episodes = np.arange(1, len(steps) + 1)
        for ax, values, label, color in zip(
            axes, (steps, rewards), ("Steps per episode", "Cumulative reward"),
            ("#79c0ff", "#ffa657"),
        ):
            ax.set_facecolor(panel)
            ax.set_axisbelow(True)
            ax.grid(axis="y", color=grid, linewidth=0.8)
            ax.plot(episodes, values, color=color, linewidth=1.65)
            ax.set_title(label, loc="left", color=ink, fontsize=12, fontweight="bold")
            ax.tick_params(colors=muted, length=0)
            for spine in ax.spines.values():
                spine.set_color(grid)
            ax.margins(x=0.01, y=0.10)
        axes[-1].set_xlabel("Episode", color=muted, labelpad=8)
        figure.savefig(output, dpi=180, facecolor=background)


parser = argparse.ArgumentParser(description="Train the example Q-network")
parser.add_argument("--episodes", type=int, default=200)
parser.add_argument("--max-steps", type=int, default=100)
parser.add_argument("--no-plot", action="store_true")
parser.add_argument("--plot-output", default="learning.pdf", help="Path for the learning plot")
parser.add_argument("--seed", type=int, help="Seed the learner and the first environment reset")
args = parser.parse_args()
if args.episodes < 1 or args.max_steps < 1:
    parser.error("episodes and max-steps must be positive")
if args.seed is not None:
    keras.utils.set_random_seed(args.seed)

env = gym.make("ns3-v0", build=False)
ob_space = env.observation_space
ac_space = env.action_space
print("Observation space: ", ob_space,  ob_space.dtype)
print("Action space: ", ac_space, ac_space.n)

s_size = ob_space.shape[0]
a_size = ac_space.n
# With one occupied channel per slot, the observation selects one row
# of the weight matrix. Each row learns its own action values.
model = keras.Sequential([
    keras.Input(shape=(s_size,)),
    keras.layers.Dense(a_size, use_bias=False, kernel_initializer="zeros"),
])
model.compile(optimizer=keras.optimizers.Adam(learning_rate=0.001), loss="mse")

total_episodes = args.episodes
max_env_steps = args.max_steps

epsilon = 1.0               # exploration rate
epsilon_min = 0.01
epsilon_decay = 0.999

time_history = []
rew_history = []

for e in range(total_episodes):

    state, _ = env.reset(seed=args.seed if e == 0 else None)
    state = np.asarray(state, dtype=np.float32).reshape(1, s_size)
    rewardsum = 0
    for time in range(max_env_steps):

        # Choose action
        if np.random.rand(1) < epsilon:
            action = np.random.randint(a_size)
        else:
            action = np.argmax(model(state, training=False).numpy()[0])

        # Step
        next_state, reward, terminated, truncated, _ = env.step(action)
        done = terminated or truncated

        next_state = np.asarray(next_state, dtype=np.float32).reshape(1, s_size)

        # Train
        target = reward
        if not terminated:
            target = (reward + 0.95 * np.amax(model(next_state, training=False).numpy()[0]))

        target_f = model(state, training=False).numpy()
        target_f[0][action] = target
        model.train_on_batch(state, target_f)

        state = next_state
        rewardsum += reward
        epsilon = max(epsilon_min, epsilon * epsilon_decay)
        if done:
            break

    time_history.append(time + 1)
    rew_history.append(rewardsum)
    print(f"Episode {e + 1}/{total_episodes}: steps={time + 1}, reward={rewardsum}", flush=True)

env.close()
if args.no_plot:
    raise SystemExit(0)

save_learning_plot(time_history, rew_history, args.plot_output)
plt.show()
