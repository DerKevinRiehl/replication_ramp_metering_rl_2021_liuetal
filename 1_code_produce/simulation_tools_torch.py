# #############################################################################
# Set of useful tool methods for simulations. (compatibility issues, all torch related seperate)
# #############################################################################




############## IMPORTS
import os
import numpy as np
import traci
import torch
from simulation_tools import log_timestamp
from simulation_const import control_parameters
from rl_agent_neural_network import ForkedCNN




############## TORCH METHODS

def generate_empty_state(rl_parameters):
    return torch.tensor(np.zeros((rl_parameters["state"]["res_a"],
                                  rl_parameters["state"]["res_b"],
                                  rl_parameters["state"]["res_c"],
                                  rl_parameters["state"]["res_d"])), 
                        dtype=torch.float32)

def generate_empty_state_b(rl_parameters):
    return torch.tensor(np.zeros((rl_parameters["state"]["res_c"],
                                  rl_parameters["state"]["res_d"])))

def generate_empty_state_series(rl_parameters):
    return [generate_empty_state_b(rl_parameters), 
            generate_empty_state_b(rl_parameters), 
            generate_empty_state_b(rl_parameters)]

def observe_state(state_series, rl_parameters):
    state_series.insert(0, generate_RL_highway_camera_snapshot(rl_parameters))
    state_series.pop()
    state = torch.stack(state_series).reshape(rl_parameters["state"]["res_a"], 
                                              rl_parameters["state"]["res_b"], 
                                              rl_parameters["state"]["res_c"], 
                                              rl_parameters["state"]["res_d"]).float()
    return state, state_series




############## RL METHODS

def calculate_reward_rl(rl_parameters, measurement_data_rl_reward):
    last_frame_mean_speed = measurement_data_rl_reward["ch_velocity"][-1][1]
    last_frame_mean_queuelenght = measurement_data_rl_reward["ch_queuelength_m"][-1][1]
    reward = rl_parameters["learning_parameter"]["MU"] * last_frame_mean_speed + rl_parameters["learning_parameter"]["OMEGA"] * last_frame_mean_queuelenght
    return reward

def calculate_rewards_rl(rl_parameters, measurement_data_rl_reward):
    rewards = []
    for n in range(0, len(measurement_data_rl_reward["ch_velocity"])):
        last_frame_mean_speed = measurement_data_rl_reward["ch_velocity"][n][1]
        last_frame_mean_queuelenght = measurement_data_rl_reward["ch_queuelength_m"][n][1]
        reward = rl_parameters["learning_parameter"]["MU"] * last_frame_mean_speed + rl_parameters["learning_parameter"]["OMEGA"] * last_frame_mean_queuelenght
        rewards.append(reward)
    return rewards
    
def generate_RL_decision_epsilon(state, neural_network_model, rl_parameters):
    """
    This function uses the neural network model to make a decision, given a state.
    """
    # state = state.to(next(neural_network_model.parameters()).device)
    _, q_values = neural_network_model(state)
    q_values = q_values.detach().cpu().numpy()
    actions = []
    for q in q_values:
        if np.random.random() < rl_parameters["learning_parameter"]["EPSILON"]:
            action = np.random.choice(2)  # Explore: random action
        else:
            action = np.argmax(q)  # Exploit: best Q-value action
        actions.append(action)
    action = actions[0]
    return action

def generate_RL_highway_camera_snapshot(rl_parameters):
    # retrieve vehicle pos from TRACI and SUMO
    veh_pos = {}
    for edge in rl_parameters["camera_sensing"]["edges_y_offset"]:
        vehicles = traci.edge.getLastStepVehicleIDs(edge)
        for veh_id in vehicles:
            pos_x = traci.vehicle.getLaneIndex(veh_id)
            if edge=="on_ramp":
                pos_x = 3 # fourth lane
            pos_y = rl_parameters["camera_sensing"]["edges_y_offset"][edge] + traci.vehicle.getLanePosition(veh_id)
            veh_pos[veh_id] = [pos_x, pos_y]
    Z = np.asarray(list(veh_pos.values()))
    # convert pos to pixel positions
    matrix = np.zeros((4, rl_parameters["camera_sensing"]["PIX_IM_RES_Y"]))
    if len(veh_pos) > 0:
        x_coords = Z[:, 0].astype(int)
        y_coords = Z[:, 1]
        y_indices = np.floor((y_coords / rl_parameters["camera_sensing"]["PIX_HIGHWAY_LENGTH"]) * (rl_parameters["camera_sensing"]["PIX_IM_RES_Y"]-1)).astype(int)
        y_indices = np.clip(y_indices, 0, (rl_parameters["camera_sensing"]["PIX_IM_RES_Y"]-1))
        matrix[x_coords, y_indices] = rl_parameters["camera_sensing"]["PIX_CAR"]
    # set traffic light pixel
    tl_pos = 2551.27+1007.55+150
    tl_pos = np.floor((tl_pos / rl_parameters["camera_sensing"]["PIX_HIGHWAY_LENGTH"]) * (rl_parameters["camera_sensing"]["PIX_IM_RES_Y"]-1)).astype(int)
    tl_pos = np.clip(tl_pos, 0, (rl_parameters["camera_sensing"]["PIX_IM_RES_Y"]-1))
    if traci.trafficlight.getRedYellowGreenState(control_parameters["metering_light_id"])=="GGGG":
        matrix[3][tl_pos] = rl_parameters["camera_sensing"]["PIX_GREEN"]
    else:
        matrix[3][tl_pos] = rl_parameters["camera_sensing"]["PIX_RED"]
    return torch.tensor(matrix, dtype=torch.float32)

def _calculate_discounted_episode_reward(rewards, gamma):
    discounted_reward = 0.0
    for i, r in enumerate(reversed(rewards)):
        discounted_reward += (gamma ** i) * r
    return discounted_reward

def determine_episode_statistics(rl_parameters, rl_entities, measurement_data_rl_reward, measurement_data_traveltime):
    episode_stats = {
        "episode_reward": np.sum(rl_entities["episode_rewards_list"]),
        "discounted_episode_reward": _calculate_discounted_episode_reward(rl_entities["episode_rewards_list"], rl_parameters["learning_parameter"]["GAMMA"]),
        "mean_traveltime": np.mean(list(measurement_data_traveltime["travel_times_finished_mainline"].values())),
        "av_speed": np.mean(np.asarray(measurement_data_rl_reward["ch_velocity"])[:,1]),
        "av_occupancy": np.mean(np.asarray(measurement_data_rl_reward["ch_occupancy"])[:,1]),
        "av_queuelength": np.mean(np.asarray(measurement_data_rl_reward["ch_queuelength_m"])[:,1])
    }
    return episode_stats

def store_last_best_model(rl_entities, path):
    if rl_entities["episode_stats"]["episode_reward"] > rl_entities["last_best_reward"]:
        rl_entities["last_best_reward"] = rl_entities["episode_stats"]["episode_reward"]
        torch.save({
            'model_state_dict': rl_entities["neural_network_model_qnetwork"].state_dict(),
            'optimizer_state_dict': rl_entities["optimizer"].state_dict(),
            'episode': rl_entities["episode"],
            'loss': rl_entities["loss"].item(),
            'f_counter': rl_entities["f_counter"],
            'last_best_reward': rl_entities["last_best_reward"],
            'episode_stats': rl_entities["episode_stats"]
        }, path)
        # compress_file(path, path+".zip")
        log_timestamp("\t saved last best checkpoint...")
    return rl_entities

def rl_checkpoint(rl_entities, path):
    if rl_entities["episode"] % 10 == 0:
        # Replay Buffer
        checkpoint_file_name = path+'replay_buffer.pt'
        # zip_file_name = path+"replay_buffer.zip"
        torch.save(rl_entities["replay_buffer"], checkpoint_file_name)
        # compress_file(checkpoint_file_name, zip_file_name)
        # Neural Network
        episode = rl_entities["episode"]
        checkpoint_file_name = path+f"training_checkpoint_{episode:07d}.pth"
        # zip_file_name = path+f"training_checkpoint_{episode:07d}.zip"
        torch.save({
            'episode': episode,
            'f_counter': rl_entities["f_counter"],
            'last_best_reward': rl_entities["last_best_reward"],
            'neural_network_model_qnetwork_state_dict': rl_entities["neural_network_model_qnetwork"].state_dict(),
            'neural_network_model_target_state_dict': rl_entities["neural_network_model_target"].state_dict(),
            'optimizer_state_dict': rl_entities["optimizer"].state_dict(),
            'loss': rl_entities["loss"].item(),
            'episode_stats': rl_entities["episode_stats"]
        }, checkpoint_file_name)
        # compress_file(checkpoint_file_name, zip_file_name)
        log_timestamp("\t checkpoint saved...")

def load_latest_training_checkpoint(rl_parameters):
    folder = rl_parameters["path"]+"checkpoints/"
    checkpoint_files = [f for f in os.listdir(folder) if f.startswith("training_checkpoint") and f.endswith(".pth")]
    latest_file = max(checkpoint_files, key=lambda x: int(x.split("_")[-1].split(".")[0]))
    latest_path = os.path.join(folder, latest_file)    
    rl_entities = torch.load(latest_path, weights_only=False)
    rl_entities["replay_buffer"] = torch.load(os.path.join(folder, "replay_buffer.pt"), weights_only=False)
    rl_entities["neural_network_model_qnetwork"] = ForkedCNN()
    rl_entities["neural_network_model_target"] = ForkedCNN()
    rl_entities["neural_network_model_qnetwork"].load_state_dict(rl_entities['neural_network_model_qnetwork_state_dict'])
    rl_entities["neural_network_model_target"].load_state_dict(rl_entities['neural_network_model_target_state_dict'])    
    rl_entities["optimizer"] = torch.optim.Adam(rl_entities["neural_network_model_qnetwork"].parameters(), 
                                                lr=rl_parameters["learning_parameter"]["NU"])
    rl_entities["optimizer"].load_state_dict(rl_entities['optimizer_state_dict'])
    log_timestamp("\t continue training from "+str(latest_file)+" at episode "+str(rl_entities["episode"])+"/"+str(rl_entities["f_counter"])+"...")
    return rl_entities

def print_episode_statistics(rl_entities):
    log_timestamp("".join([str(el) for el in 
                           ["Episode", " ", rl_entities["episode"], " ", "Statistics:", "\t", 
                            rl_entities["episode_stats"]["episode_reward"], "\t", rl_entities["episode_stats"]["mean_traveltime"], 
                           "\t", rl_entities["episode_stats"]["av_speed"], "\t", rl_entities["episode_stats"]["av_occupancy"], 
                           "\t", rl_entities["episode_stats"]["av_queuelength"]]
                           ]))

def load_network_for_inference_best(network_path_pth):
    rl_entities = torch.load(network_path_pth, weights_only=False)
    rl_agent_neural_network = ForkedCNN()
    rl_agent_neural_network.load_state_dict(rl_entities['model_state_dict'])
    return rl_agent_neural_network

def load_network_for_inference_checkpoint(network_path_pth):
    rl_entities = torch.load(network_path_pth, weights_only=False)
    rl_agent_neural_network = ForkedCNN()
    try:
        rl_agent_neural_network.load_state_dict(rl_entities['neural_network_model_qnetwork_state_dict'])
    except:
        rl_agent_neural_network.load_state_dict(rl_entities['model_state_dict'])
    return rl_agent_neural_network




############## SETUP VARIABLES METHODS

def setup_rl_starting_point(rl_parameters):
    """
    This function sets up all variables for reinforcement learning (entities).
    """
    episode = -1
    f_counter = 0
    last_best_reward = 0
        # fill the replay buffer randomly
    replay_buffer = []
    for n in range(0, rl_parameters["learning_parameter"]["BATCH_SIZE"]):
        # transition = [previous_state, previous_action, reward, v, u, state]
        transition = [
            torch.tensor(np.random.randint(0, 2, size=(1, 3, 4, 512)), dtype=torch.float32),
            np.random.randint(0,2),
            50+np.random.random()*100,
            15+np.random.random()*10,
            55+np.random.random()*20,
            torch.tensor(np.random.randint(0, 2, size=(1, 3, 4, 512)), dtype=torch.float32),
        ]
        replay_buffer.append(transition)
    # instantiate models
    neural_network_model_qnetwork = ForkedCNN()
    neural_network_model_target = ForkedCNN()
    neural_network_model_target.load_state_dict(neural_network_model_qnetwork.state_dict())
    
    rl_entities = {
        "episode": episode,
        "f_counter": f_counter, 
        "episode_rewards_list": [],
        "last_best_reward": last_best_reward, 
        "replay_buffer": replay_buffer, 
        "neural_network_model_qnetwork": neural_network_model_qnetwork, 
        "neural_network_model_target": neural_network_model_target
    }
    rl_entities["optimizer"] = torch.optim.Adam(rl_entities["neural_network_model_qnetwork"].parameters(), 
                                                lr=rl_parameters["learning_parameter"]["NU"])
    log_timestamp("\t no previous training found, created material from scratch...")
    return rl_entities
    