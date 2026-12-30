#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import gymnasium as gym
import argparse
import numpy as np
import matplotlib as mpl
import matplotlib.pyplot as plt
from tensorflow import keras
from ns3gym import ns3env

parser = argparse.ArgumentParser(description="Train the example Q-network")
parser.add_argument("--episodes", type=int, default=200)
parser.add_argument("--max-steps", type=int, default=100)
parser.add_argument("--no-plot", action="store_true")
args = parser.parse_args()
if args.episodes < 1 or args.max_steps < 1:
    parser.error("episodes and max-steps must be positive")

env = gym.make("ns3-v0", build=False)
ob_space = env.observation_space
ac_space = env.action_space
print("Observation space: ", ob_space,  ob_space.dtype)
print("Action space: ", ac_space, ac_space.n)

s_size = ob_space.shape[0]
a_size = ac_space.n
model = keras.Sequential()
model.add(keras.layers.Dense(s_size, input_shape=(s_size,), activation='relu'))
model.add(keras.layers.Dense(a_size, activation='linear'))
model.compile(optimizer=keras.optimizers.Adam(learning_rate=0.001),
              loss='mse')

total_episodes = args.episodes
max_env_steps = args.max_steps

epsilon = 1.0               # exploration rate
epsilon_min = 0.01
epsilon_decay = 0.999

time_history = []
rew_history = []

for e in range(total_episodes):

    state, _ = env.reset()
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

print("Plot Learning Performance")
mpl.rcdefaults()
mpl.rcParams.update({'font.size': 16})

fig, ax = plt.subplots(figsize=(10,4))
plt.grid(True, linestyle='--')
plt.title('Learning Performance')
plt.plot(range(len(time_history)), time_history, label='Steps', marker="^", linestyle=":")#, color='red')
plt.plot(range(len(rew_history)), rew_history, label='Reward', marker="", linestyle="-")#, color='k')
plt.xlabel('Episode')
plt.ylabel('Time')
plt.legend(prop={'size': 12})

plt.savefig('learning.pdf', bbox_inches='tight')
plt.show()
