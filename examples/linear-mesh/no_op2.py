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
parser.add_argument("--episodes", type=int, default=10)
parser.add_argument("--distance", type=float, default=500, help="Inter-node distance in meters")
args = parser.parse_args()
if args.episodes < 1:
    parser.error("--episodes must be positive")

port = 0
simTime = 10 # seconds
startSim = True
stepTime = 0.1 # seconds
seed = 0
simArgs = {"--simTime": simTime,
           "--testArg": 123,
           "--nodeNum": 5,
           "--distance": args.distance}
debug = False

env = ns3env.Ns3Env(port=port, stepTime=stepTime, startSim=startSim, simSeed=seed, simArgs=simArgs, debug=debug)

rewards = []
iterations = []
episodes = args.episodes

def get_no_op_action(obs):
    # cwValue 0 is not applied, so no_op
    action = np.zeros(shape=len(obs), dtype=np.uint32)
    return action

# Episodes
for episode in range(episodes):
    # Refresh state
    state, _ = env.reset()
    done = False
    t_reward = 0

    i = 0
    # Run episode
    while True:
        if done:
            break

        i += 1
        action = get_no_op_action(state)
        state, reward, terminated, truncated, info = env.step(action)
        done = terminated or truncated
        t_reward += reward

    print(episode, " Total reward:", t_reward)
    rewards.append(t_reward)
    iterations.append(i)

# Close environment
env.close()

# Plot results
size = episodes
rewards = np.array(rewards)
print("mean value: ", np.mean(rewards), " std:", np.std(rewards),)
#averages = [sum(chunk) / len(chunk) for chunk in chunks]


plt.plot(rewards)
plt.xlabel('Episode')
plt.ylabel('Average Reward')
plt.show()
