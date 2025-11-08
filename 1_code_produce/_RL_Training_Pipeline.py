# #############################################################################
# Training + of RL-AGENT with Simulation controlling and learning as proposed in paper.
# #############################################################################




############## IMPORTS
import traci
import numpy as np
from tqdm import tqdm
from datetime import datetime
import random
import torch
from simulation_tools import setup_variables_rl_reward_measurements
from simulation_tools import setup_variables_traveltime_measurements
from simulation_tools import measurement_rl_reward, measurement_traveltime
from simulation_tools import _update_ramp_signal_control_logic_RL
from simulation_tools import setup_rl_training_folder, reroute_logging
from simulation_tools_torch import print_episode_statistics, calculate_reward_rl, determine_episode_statistics
from simulation_tools_torch import store_last_best_model, rl_checkpoint, setup_rl_starting_point
from simulation_tools_torch import generate_empty_state, generate_empty_state_series
from simulation_tools_torch import load_latest_training_checkpoint, observe_state, generate_RL_decision_epsilon
# Ignore warnings
import warnings
warnings.filterwarnings("ignore")




############## PARAMETERS (PLEASE UPDATE ACCORDING TO YOU)
    # SIMULATION
simulation_parameters = {
    "sumo_config_file": "../1_data_source/sumo_model/Configuration.sumocfg",
    "sensor_file_highway": "../1_data_source/sumo_model/Sensors_highway.add.xml",
    "duration_sec": 4200, # =3h
    "time_step": 0.5, #s/step
    "start_time": datetime.strptime("07:50", "%H:%M"),
    "sumo_random_seed": 2
}
    # SUMO
SUMO_BINARY = "C:/Users/kriehl/AppData/Local/sumo-1.19.0/bin/sumo.exe" # sumo.exe without GUI but faster # sumoBinary = "C:/Program Files (x86)/Eclipse/Sumo/bin/sumo-gui.exe"
    # RL CONTROL
rl_parameters = {
    "path": "../2_data_produce/rl_training_bench/",
    "control_cycle": 4, # s
    "control_steps": 8, # int(RL_CONTROL_TIME / simulation_parameters["time_step"])
    "state": {
        "res_a": 1,
        "res_b": 3,
        "res_c": 4,
        "res_d": 512,
    },
    "camera_sensing": {
        "PIX_GREEN": 3,
        "PIX_RED": 2,
        "PIX_CAR": 1,
        "PIX_NO_CAR": 0,
        "PIX_HIGHWAY_LENGTH": 4000,
        "PIX_IM_RES_Y": 512,
        "edges_y_offset": {
            "spawner": 0,
            "main_line_1": 2551.27,
            "merging_area": 2551.27+1007.55,
            "main_line_2": 2551.27+1007.55+150,
            "on_ramp": 2551.27+1007.55-385.59,
        }
    },
    "learning_parameter": {
        "MU": 0.5,
        "OMEGA": -0.1,
        "EPSILON": 0.1,
        "BATCH_SIZE": 32,
        "N_EPISODES": 1000,
        "LAMBDA": 0.001,
        "GAMMA": 0.99, # assumed
        "NU": 0.00025,
        "REPLAY_BUFFER_SIZE": 200000,
        "FREEZE_INTERVAL": 10000
    }    
}
reroute_logging("../2_data_produce/rl_training.log")




############## MAIN

torch.manual_seed(42)

######## RL AGENT

# setup training entities
existed = setup_rl_training_folder(rl_parameters)
if not existed:
    rl_entities = setup_rl_starting_point(rl_parameters)
else:
    try:
        rl_entities = load_latest_training_checkpoint(rl_parameters)
    except:
        rl_entities = setup_rl_starting_point(rl_parameters)
        
# training loop over episodes
for episode in range(rl_entities["episode"]+1, rl_parameters["learning_parameter"]["N_EPISODES"]):   
    rl_entities["episode"] = episode
    rl_entities["episode_rewards_list"] = []
    
    ######## setup variables
    previous_state = generate_empty_state(rl_parameters)
    previous_action = 0
    state_series = generate_empty_state_series(rl_parameters)
    measurement_data_rl_reward = setup_variables_rl_reward_measurements()
    measurement_data_traveltime = setup_variables_traveltime_measurements()

    ######## Simulation
    # Start Sumo
    SUMO_RANDOM_SEED = np.random.randint(1000)
    SUMO_CMD = [SUMO_BINARY, "-c", simulation_parameters["sumo_config_file"], "--start", "--quit-on-end", "--time-to-teleport", "-1", "--seed", str(SUMO_RANDOM_SEED), '--no-warnings', '--no-step-log']
    traci.start(SUMO_CMD)
    rl_counter = 0
    for simulation_timestep in tqdm(range(0, int(simulation_parameters["duration_sec"]/simulation_parameters["time_step"])), desc=f"Episode {episode} simulation"):
        # run one step
        traci.simulationStep()
        current_time = traci.simulation.getTime()
        # conduct measurements
        measurement_data_rl_reward = measurement_rl_reward(measurement_data_rl_reward, simulation_parameters, current_time)
        measurement_data_traveltime = measurement_traveltime(measurement_data_traveltime, current_time)
        # conduct RL control
        rl_counter += 1
        if rl_counter == rl_parameters["control_steps"]:
            rl_counter = 0
            # observe state
            state, state_series = observe_state(state_series, rl_parameters)
            # obtain reward
            reward = calculate_reward_rl(rl_parameters, measurement_data_rl_reward)
            rl_entities["episode_rewards_list"].append(reward)
            v = measurement_data_rl_reward["ch_velocity"][-1][1]
            u = measurement_data_rl_reward["ch_queuelength_m"][-1][1]
            # store transition to replay buffer
            transition = [previous_state, previous_action, reward, v, u, state]
            rl_entities["replay_buffer"].insert(0,transition)
            if len(rl_entities["replay_buffer"])>rl_parameters["learning_parameter"]["REPLAY_BUFFER_SIZE"]:
                rl_entities["replay_buffer"].pop()
            # uniformly sample k (batchsize) transitions from replay buffer
            train_batch_transitions = random.sample(rl_entities["replay_buffer"], k=rl_parameters["learning_parameter"]["BATCH_SIZE"])
            # compute gradient of loss function & update weights
            rl_entities["optimizer"].zero_grad()
            rl_entities["loss"] = 0.0
            for transition in train_batch_transitions:
                # Forward pass through the network
                s_values_1, q_values_1 = rl_entities["neural_network_model_qnetwork"](transition[0])
                act_q = q_values_1[0,transition[1]]
                # Use target network to get max Q-value for next state
                with torch.no_grad():  # Important: no gradient for target network
                    s_values_2, q_values_2 = rl_entities["neural_network_model_target"](transition[5])
                    max_q = torch.max(q_values_2)  # Target network provides stable target
                # Compute losses (now as PyTorch tensors)
                L1 = (transition[2] + rl_parameters["learning_parameter"]["GAMMA"] * max_q - act_q) ** 2
                L2 = (s_values_1[0,0] - transition[3]) ** 2 + (s_values_1[0,1] - transition[4]) ** 2
                L = L1 + rl_parameters["learning_parameter"]["LAMBDA"] * L2
                rl_entities["loss"] += L
            rl_entities["loss"] /= len(train_batch_transitions)
            rl_entities["loss"].backward()
            rl_entities["optimizer"].step()
            rl_entities["f_counter"] += 1
            # update target network after freeze interval
            if rl_entities["episode"] % rl_parameters["learning_parameter"]["FREEZE_INTERVAL"] == 0:
                rl_entities["neural_network_model_target"].load_state_dict(rl_entities["neural_network_model_qnetwork"].state_dict())
            # choose action with epsilon-greedy-strategy
            action = generate_RL_decision_epsilon(state, rl_entities["neural_network_model_qnetwork"], rl_parameters)
            # execute action
            _update_ramp_signal_control_logic_RL(action)
            # backup
            previous_action = action
            previous_state = state
    # Stop Sumo
    traci.close()

    # Episode Statistics
    rl_entities["episode_stats"] = determine_episode_statistics(rl_parameters, rl_entities, measurement_data_rl_reward, measurement_data_traveltime)
    print_episode_statistics(rl_entities)
    rl_entities = store_last_best_model(rl_entities, path=rl_parameters["path"]+'qnetwork_checkpoint_lastbest.pth')
    rl_checkpoint(rl_entities, path=rl_parameters["path"]+"checkpoints/")