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
parser.add_argument("--episodes", type=int, default=25)
parser.add_argument("--distance", type=float, default=500, help="Inter-node distance in meters")
args = parser.parse_args()
if args.episodes < 1:
    parser.error("--episodes must be positive")

port = 0
simTime = 20 # seconds
startSim = True
stepTime = 0.1 # seconds
seed = 122
simArgs = {"--simTime": simTime,
           "--testArg": 123,
           "--nodeNum": 5,
           "--distance": args.distance}
debug = False

env = ns3env.Ns3Env(port=port, stepTime=stepTime, startSim=startSim, simSeed=seed, simArgs=simArgs, debug=debug)

# Q and rewards
stateNum = 11
actionNum = 10
factor = 100 // (stateNum - 1)
contention_windows = np.linspace(1, int(env.action_space.high[0]), actionNum, dtype=np.uint32)
print(stateNum, actionNum, factor)
Q0 = np.zeros(shape=(stateNum, stateNum, stateNum, actionNum), dtype=np.float64)
Q1 = np.zeros(shape=(stateNum, stateNum, stateNum, actionNum), dtype=np.float64)
Q2 = np.zeros(shape=(stateNum, stateNum, stateNum, actionNum), dtype=np.float64)
Q3 = np.zeros(shape=(stateNum, stateNum, stateNum, actionNum), dtype=np.float64)

sigma = 0.1
Q0 = np.random.randn(stateNum, stateNum, stateNum, actionNum) * sigma
Q1 = np.random.randn(stateNum, stateNum, stateNum, actionNum) * sigma
Q2 = np.random.randn(stateNum, stateNum, stateNum, actionNum) * sigma
Q3 = np.random.randn(stateNum, stateNum, stateNum, actionNum) * sigma

rewards = []
iterations = []

# Parameters
alpha = 0.2
discount = 0.6
episodes = args.episodes

learning = True

def calculate_q_diff(obs):
    obs = np.array(obs)
    diff = -np.diff(obs)
    diff[diff<0] = 0
    return diff

# Episodes
for episode in range(episodes):
    # Refresh state
    if episode == 15:
        env.simSeed = 0 # random seed
        learning = False

    state, _ = env.reset()
    state = np.minimum(state // factor, stateNum - 1)
    state = state[1:-1]
    done = False
    t_reward = 0

    i = 0
    # Run episode
    while True:
        if done:
            break

        i += 1
        current = state
        divider = episode
        [a, b, c] = current
        if learning:
            tmpQ = Q0[a,b,c, :] + np.random.randn(actionNum) * (1 / float(divider + 1))
            action0 = np.argmax(tmpQ)
            tmpQ = Q1[a,b,c, :] + np.random.randn(actionNum) * (1 / float(divider + 1))
            action1 = np.argmax(tmpQ)
            tmpQ = Q2[a,b,c, :] + np.random.randn(actionNum) * (1 / float(divider + 1))
            action2 = np.argmax(tmpQ)
            tmpQ = Q3[a,b,c, :] + np.random.randn(actionNum) * (1 / float(divider + 1))
            action3 = np.argmax(tmpQ)
        else:
            action0 = np.argmax(Q0[a,b,c, :])
            action1 = np.argmax(Q1[a,b,c, :])
            action2 = np.argmax(Q2[a,b,c, :])
            action3 = np.argmax(Q3[a,b,c, :])

        action0 = np.unravel_index(action0, Q0.shape)[-1]
        action1 = np.unravel_index(action1, Q1.shape)[-1]
        action2 = np.unravel_index(action2, Q2.shape)[-1]
        action3 = np.unravel_index(action3, Q3.shape)[-1]

        action = np.array([action0, action1, action2, action3, 0], dtype=np.uint32)
        action = contention_windows[action]
        print(action)

        state, reward, terminated, truncated, info = env.step(action)
        done = terminated or truncated
        state = np.minimum(state // factor, stateNum - 1)
        state = state[1:-1]

        t_reward += reward
        [x,y,z] = state
        if learning:
            Q0[a,b,c, action0] += alpha * (reward + discount * np.max(Q0[x,y,z, :]) - Q0[a,b,c, action0])
            Q1[a,b,c, action1] += alpha * (reward + discount * np.max(Q1[x,y,z, :]) - Q1[a,b,c, action1])
            Q2[a,b,c, action2] += alpha * (reward + discount * np.max(Q2[x,y,z, :]) - Q2[a,b,c, action2])
            Q3[a,b,c, action3] += alpha * (reward + discount * np.max(Q3[x,y,z, :]) - Q3[a,b,c, action3])
        print(np.max(Q1), reward)


    print(episode, " Total reward:", t_reward)
    rewards.append(t_reward)
    iterations.append(i)

# Close environment
env.close()

# Plot results
size = episodes
rewards = np.array(rewards)
summary = rewards[10:] if len(rewards) > 10 else rewards
print("mean value: ", np.mean(summary), " std:", np.std(summary))
chunks = np.array_split(rewards, size)
averages = [sum(chunk) / len(chunk) for chunk in chunks]


plt.plot(averages)
plt.xlabel('Episode')
plt.ylabel('Average Reward')
plt.show()

#print("Q0",Q0)
#print("Q1",Q1)
#print("Q2",Q2)
#print("Q3",Q3)
