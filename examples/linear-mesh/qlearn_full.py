#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import gymnasium as gym
import os
import numpy as np
from ns3gym import ns3env
import matplotlib.pyplot as plt

# Environment initialization
parser = argparse.ArgumentParser(description="Run the linear mesh agent")
parser.add_argument("--episodes", type=int, default=1000)
parser.add_argument("--distance", type=float, default=20, help="Inter-node distance in meters")
args = parser.parse_args()
if args.episodes < 1:
    parser.error("--episodes must be positive")

port = 0
simTime = 10 # seconds
startSim = True
stepTime = 0.005  # seconds
seed = 0
simArgs = {"--simTime": simTime,
           "--testArg": 123,
           "--distance": args.distance}
debug = False

env = ns3env.Ns3Env(port=port, stepTime=stepTime, startSim=startSim, simSeed=seed, simArgs=simArgs, debug=debug)

# Q and rewards
queue_states = int(env.observation_space.high[0]) + 1
Q = np.zeros(shape=(5, queue_states, 100), dtype=np.float64)
action = np.zeros(shape=(5), dtype=np.uint32)

rewards = []
iterations = []

# Parameters
alpha = 0.75
discount = 0.95
episodes = args.episodes

def calculate_q_diff(obs):
    obs = np.array(obs)
    diff = -np.diff(obs)
    obs[:-1] = diff
    obs[-1] = 0
    obs[obs<0] = 0
    return obs

# Episodes
for episode in range(episodes):
    # Refresh state
    state, _ = env.reset()

    #state = calculate_q_diff(state)
    done = False
    t_reward = 0

    i = 0
    # Run episode
    while True:
        if done:
            break

        i += 1
        current = state
        for n in range(5):
            action[n] = np.argmax(Q[n, current[n], :] + np.random.randn(1, 100) * (1 / float(episode + 1)))

        state, reward, terminated, truncated, info = env.step(action)
        done = terminated or truncated
        #state = calculate_q_diff(state)
        #print('state:', state, reward, done)
        #print("action:", action)

        t_reward += reward
        for n in range(5):
            Q[n, current[n], action[n]] += alpha * (reward + discount * np.max(Q[n, state[n], :]) - Q[n, current[n], action[n]])

    print("Total reward:", t_reward)
    rewards.append(t_reward)
    iterations.append(i)

# Close environment
env.close()

# Plot results
size = min(5, episodes)
rewards = np.array(rewards)
chunks = np.array_split(rewards, size)
averages = [sum(chunk) / len(chunk) for chunk in chunks]

plt.plot(averages)
plt.xlabel('Episode')
plt.ylabel('Average Reward')
plt.show()

print(Q)
