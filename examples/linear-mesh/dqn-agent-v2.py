#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import argparse
import numpy as np
import matplotlib.pyplot as plt
from tensorflow import keras
from ns3gym import ns3env


class DqnAgent(object):
    """docstring for DqnAgent"""
    def __init__(self, inNum, outNum):
        super(DqnAgent, self).__init__()
        self.model = keras.Sequential()
        self.model.add(keras.layers.Dense(inNum, input_shape=(inNum,), activation='relu'))
        self.model.add(keras.layers.Dense(outNum, activation='linear'))
        self.model.compile(optimizer=keras.optimizers.Adam(learning_rate=0.001),
                           loss='mse')

    def get_action(self, state):
        return np.argmax(self.model(state, training=False).numpy()[0])

    def predict(self, next_state):
        return self.model(next_state, training=False).numpy()[0]

    def fit(self, state, target, action):
        target_f = self.model(state, training=False).numpy()
        target_f[0][action] = target
        self.model.train_on_batch(state, target_f)


parser = argparse.ArgumentParser(description="Train the example Q-network")
parser.add_argument("--episodes", type=int, default=50)
parser.add_argument("--max-steps", type=int, default=100)
parser.add_argument("--no-plot", action="store_true")
args = parser.parse_args()
if args.episodes < 1 or args.max_steps < 1:
    parser.error("episodes and max-steps must be positive")

# Environment initialization
port = 0
simTime = 10 # seconds
startSim = True
stepTime = 0.05 # seconds
seed = 132
simArgs = {"--simTime": simTime,
           "--testArg": 123,
           "--nodeNum": 5,
           "--distance": 10}
debug = False

env = ns3env.Ns3Env(port=port, stepTime=stepTime, startSim=startSim, simSeed=seed, simArgs=simArgs, debug=debug, build=False)
#env = gym.make("ns3-v0", build=False)


ob_space = env.observation_space
ac_space = env.action_space
print("Observation space: ", ob_space,  ob_space.dtype)
print("Action space: ", ac_space, ac_space.dtype)
s_size = ob_space.shape[0]
a_size = ac_space.shape[0]

inputQueues = 1
cwSize = 100

agent0 = DqnAgent(inputQueues, cwSize)
agent1 = DqnAgent(inputQueues, cwSize)
agent2 = DqnAgent(inputQueues, cwSize)
agent3 = DqnAgent(inputQueues, cwSize)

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
            action0 = np.random.randint(cwSize)
            action1 = np.random.randint(cwSize)
            action2 = np.random.randint(cwSize)
            action3 = np.random.randint(cwSize)
        else:
            action0 = agent0.get_action((state[:, 0] - state[:, 1]).reshape(-1, 1))
            action1 = agent1.get_action((state[:, 1] - state[:, 2]).reshape(-1, 1))
            action2 = agent2.get_action((state[:, 2] - state[:, 3]).reshape(-1, 1))
            action3 = agent3.get_action((state[:, 3] - state[:, 4]).reshape(-1, 1))

        # Step
        actionVec = [action0, action1, action2, action3, 100]
        next_state, reward, terminated, truncated, _ = env.step(actionVec)
        done = terminated or truncated

        next_state = np.asarray(next_state, dtype=np.float32).reshape(1, s_size)

        # Train
        target0 = reward
        target1 = reward
        target2 = reward
        target3 = reward

        if not terminated:
            target0 = reward + 0.95 * np.amax(agent0.predict((next_state[:, 0] - next_state[:, 1]).reshape(-1, 1)))
            target1 = reward + 0.95 * np.amax(agent1.predict((next_state[:, 1] - next_state[:, 2]).reshape(-1, 1)))
            target2 = reward + 0.95 * np.amax(agent2.predict((next_state[:, 2] - next_state[:, 3]).reshape(-1, 1)))
            target3 = reward + 0.95 * np.amax(agent3.predict((next_state[:, 3] - next_state[:, 4]).reshape(-1, 1)))

        agent0.fit((state[:, 0] - state[:, 1]).reshape(-1, 1), target0, action0)
        agent1.fit((state[:, 1] - state[:, 2]).reshape(-1, 1), target1, action1)
        agent2.fit((state[:, 2] - state[:, 3]).reshape(-1, 1), target2, action2)
        agent3.fit((state[:, 3] - state[:, 4]).reshape(-1, 1), target3, action3)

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

import scipy.io as io

plt.plot(range(len(time_history)), time_history)
plt.plot(range(len(rew_history)), rew_history)
plt.xlabel('Episode')
plt.ylabel('Time')
plt.show()


curve0 = np.zeros(shape=(101))
curve1 = np.zeros(shape=(101))
curve2 = np.zeros(shape=(101))
curve3 = np.zeros(shape=(101))

for i in range(101):
    state = np.array([i])
    state = np.reshape(state, [1, 1])

    curve0[i] = agent0.get_action(state)
    curve1[i] = agent1.get_action(state)
    curve2[i] = agent2.get_action(state)
    curve3[i] = agent3.get_action(state)

print("Save curves to MATLAB file")
io.savemat("curves_1d.mat", {
                '0':curve0,
                '1':curve1,
                '2':curve2,
                '3':curve3,
               }
          )
