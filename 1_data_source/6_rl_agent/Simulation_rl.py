# #############################################################################
# Simulation with RL-AGENT controlling and learning as proposed in paper.
# #############################################################################




############## IMPORTS
import os
import sys
if 'SUMO_HOME' in os.environ:
    sys.path.append(os.path.join(os.environ['SUMO_HOME'], 'tools'))
import traci
import matplotlib.pyplot as plt
import numpy as np
from itertools import combinations
import matplotlib.ticker as ticker
from datetime import datetime, timedelta
import torch
import torch.nn as nn
import torch.nn.functional as F
import random
import warnings
warnings.filterwarnings("ignore")




############## PARAMETERS (PLEASE UPDATE ACCORDING TO YOU)
    # SUMO SIMULATION
# SUMO_BINARY = "C:/Users/kriehl/AppData/Local/sumo-1.19.0/bin/sumo-gui.exe" # sumo.exe without GUI but faster
SUMO_BINARY = "C:/Users/kriehl/AppData/Local/sumo-1.19.0/bin/sumo-gui.exe" # sumo.exe without GUI but faster
# sumoBinary = "C:/Program Files (x86)/Eclipse/Sumo/bin/sumo-gui.exe"
SUMO_CONFIG_FILE = "Configuration.sumocfg" 
SUMO_SENSOR_FILE_HIGHWAY = "Sensors_highway.add.xml"
SUMO_RANDOM_SEED = 2
SUMO_CMD = [SUMO_BINARY, "-c", SUMO_CONFIG_FILE, "--start", "--quit-on-end", "--time-to-teleport", "-1", "--seed", str(SUMO_RANDOM_SEED)]
SIMULATION_DURATION_SEC = 4200 # 3h
SIMULATION_TIME_PER_STEP = 0.5 # s/step 
SIMULATION_START_TIME = datetime.strptime("07:50", "%H:%M")
    # HIGHWAY OBSERVATION
DETECTOR_PERIOD = 150 # s
MAX_SPEED = 22.22
MEASUREMENT_N_STEPS = 1
    # ALINEA CONTROL
ALINEA_SENSORS = ["e1_15", "e1_16", "e1_17"]
# ALINEA_SENSORS = ["e1_12", "e1_13", "e1_14"]
# ALINEA_TARGET_OCCUPANCY = 16
ALINEA_TARGET_OCCUPANCY = 1 # 3
ALINEA_KR = 110 # 90
ALINEA_KP = 50 # 50
ALINEA_CYCLE_TIME = 75 # 75 # assumption
ALINEA_MEASUREMENT_N_STEPS = int(ALINEA_CYCLE_TIME / SIMULATION_TIME_PER_STEP)
ALINEA_TL_ID = "2970177507"
ALINEA_MIN_RATE = 5
ALINEA_MAX_RATE = 100
MA_FILTER_PERIOD = 150
    # RL CONTROL
RL_CONTROL_TIME = 4  # s
RL_CONTROL_STEPS = int(RL_CONTROL_TIME / SIMULATION_TIME_PER_STEP)
    # RL SNAPSHOTS
edges_y_offset = {
    "spawner": 0,
    "main_line_1": 2551.27,
    "merging_area": 2551.27+1007.55,
    "main_line_2": 2551.27+1007.55+150,
    "on_ramp": 2551.27+1007.55-385.59,
}
RL_PIX_GREEN = 3
RL_PIX_RED = 2
RL_PIX_CAR = 1
RL_PIX_NO_CAR = 0
RL_PIX_HIGHWAY_LENGTH = 4000
RL_PIX_IM_RES_Y = 512
RL_MU = 0.5
RL_OMEGA = -0.1
RL_EPSILON = 0.1
RL_BATCH_SIZE = 32
RL_N_EPISODES = 1000000
RL_LAMBDA = 0.001
RL_GAMMA = 0.99 # assumed
RL_NU = 0.00025
RL_REPLAY_BUFFER_SIZE = 200000
RL_FREEZE_INTERVAL = 10000




############## METHODS
def determine_highway_sensors_from_file(file):
    """
    This function reads all available sensors that should be used to monitor the highway.
    """
    f = open(file, "r")
    content = f.read()
    f.close()
    relevant_detectors = content.split("id=\"")[1:]
    relevant_detectors_lines = relevant_detectors.copy()
    relevant_detectors = [sensor.split("\"")[0] for sensor in relevant_detectors]
    return relevant_detectors, relevant_detectors_lines

def determine_sensor_groups(relevant_detectors_lines):
    """
    This function determines the group of 3 sensors that are closest together along the highway.
    An average of these three sensors (triplets) will be required to calculate the speed along the highway.
    """
    # Determine sensor positions
    detector_position_info = []
    for det in relevant_detectors_lines:
        det_id = det.split("\"")[0]
        lane = det.split("lane=\"")[1].split("\"")[0]
        pos = float(det.split("pos=\"")[1].split("\"")[0])
        if lane.startswith("main_line_1"):
            pos += 2550.84
        if lane.startswith("merging_area"):
            pos += 2550.84 + 1007.55
        if lane.startswith("main_line_2"):
            pos += 2550.84 + 1007.55 + 151.01
        detector_position_info.append([det_id, pos])
    # Identify clusters of three
    remaining = detector_position_info[:]
    groups = {}
    group_id = 1
    while len(remaining) >= 3:
        # Find best triplet among remaining
        best_group = None
        best_spread = float("inf")
        for combo in combinations(remaining, 3):
            positions = [p for _, p in combo]
            spread = max(positions) - min(positions)
            if spread < best_spread:
                best_spread = spread
                best_group = combo
        # Assign this group
        groups[f"group_{group_id}"] = list(best_group)
        # Remove those elements from remaining
        for item in best_group:
            remaining.remove(item)
        group_id += 1
    # Any leftovers (<3) go into their own group
    if remaining:
        groups[f"group_{group_id}"] = remaining
    # Build the two maps
    sensor_to_group = {}
    group_to_position = {}
    for g, members in groups.items():
        for vid, _ in members:
            sensor_to_group[vid] = g
        avg_pos = np.mean([p for _, p in members])
        group_to_position[g] = avg_pos
    return sensor_to_group, group_to_position

def print_mean_travel_time_mainline():
    mean_travel_time = np.mean(list(travel_times_finished_mainline.values()))
    print("MEAN TRAVEL TIME MAINLINE: ", mean_travel_time, "[s]")
    return mean_travel_time

def display_travel_time_mainline():
    mean_travel_time = print_mean_travel_time_mainline()
    print("MEAN TRAVEL TIME MAINLINE: ", mean_travel_time, "[s]")
    interval_minutes = 1
    interval_seconds = interval_minutes * 60  # 600 seconds
    # Organize travel times by intervals
    intervals = {}
    for veh_id, start_time in vehicles_starting_time.items():
        if veh_id in travel_times_finished_mainline:
            travel_time = travel_times_finished_mainline[veh_id]
            interval_idx = start_time // interval_seconds
            intervals.setdefault(interval_idx, []).append(travel_time)
    # Sort intervals and compute average travel times
    interval_indices = sorted(intervals.keys())
    avg_travel_times = [np.mean(intervals[idx])/60 for idx in interval_indices]
    # Create corresponding time labels starting at 07:50
    start_datetime = datetime.strptime("07:50", "%H:%M")
    time_labels = [start_datetime + timedelta(minutes=interval_minutes * idx) for idx in interval_indices]
    # Plotting
    plt.figure(figsize=(10, 6))
    plt.plot(time_labels, avg_travel_times, marker='o')
    plt.xlabel('Starting Time')
    plt.ylabel('Mean Travel Time (min)')
    plt.title('Mean Travel Time vs Starting Time Intervals (Mainline)')
    plt.grid(True)
    plt.xticks(rotation=45, ha='right')
    plt.tight_layout()
    plt.show()
    # return
    return mean_travel_time

def display_qlearning_data():
    data_qlearning["speed_1"] = np.asarray(data_qlearning["speed_1"])
    data_qlearning["speed_2"] = np.asarray(data_qlearning["speed_2"])
    data_qlearning["speed_3"] = np.asarray(data_qlearning["speed_3"])
    data_qlearning["speed_filt"] = np.asarray(data_qlearning["speed_filt"])
    data_qlearning["occupancy_1"] = np.asarray(data_qlearning["occupancy_1"])
    data_qlearning["occupancy_2"] = np.asarray(data_qlearning["occupancy_2"])
    data_qlearning["occupancy_3"] = np.asarray(data_qlearning["occupancy_3"])
    data_qlearning["occupancy_filt"] = np.asarray(data_qlearning["occupancy_filt"])
    data_qlearning["queue"] = np.asarray(data_qlearning["queue"])
    
    def format_func(x, pos): # Format x-axis with hh:mm labels every 10 minutes
        time = SIMULATION_START_TIME + timedelta(seconds=x)
        return time.strftime('%H:%M')
    
    plt.figure(figsize=(6,6))
    plt.subplot(3,1,1)
    plt.plot(data_qlearning["speed_1"][:,0], data_qlearning["speed_1"][:,1])
    plt.plot(data_qlearning["speed_2"][:,0], data_qlearning["speed_2"][:,1])
    plt.plot(data_qlearning["speed_3"][:,0], data_qlearning["speed_3"][:,1])
    plt.plot(data_qlearning["speed_filt"][:,0], data_qlearning["speed_filt"][:,1])
    plt.ylabel("Mean Speed\n[m/s]")
    plt.gca().xaxis.set_major_locator(ticker.MultipleLocator(600))  # 600 seconds = 10 minutes
    plt.gca().xaxis.set_major_formatter(ticker.FuncFormatter(format_func))
    plt.subplot(3,1,2)
    plt.plot(data_qlearning["occupancy_1"][:,0], data_qlearning["occupancy_1"][:,1])
    plt.plot(data_qlearning["occupancy_2"][:,0], data_qlearning["occupancy_2"][:,1])
    plt.plot(data_qlearning["occupancy_3"][:,0], data_qlearning["occupancy_3"][:,1])
    plt.plot(data_qlearning["occupancy_filt"][:,0], data_qlearning["occupancy_filt"][:,1])
    plt.ylabel("Occupancy\n[%]")
    plt.gca().xaxis.set_major_locator(ticker.MultipleLocator(600))  # 600 seconds = 10 minutes
    plt.gca().xaxis.set_major_formatter(ticker.FuncFormatter(format_func))
    plt.ylim(0,10)
    plt.subplot(3,1,3)
    plt.plot(data_qlearning["queue"][:,0], data_qlearning["queue"][:,1])
    plt.ylabel("Queue Length\n[m]")
    plt.gca().xaxis.set_major_locator(ticker.MultipleLocator(600))  # 600 seconds = 10 minutes
    plt.gca().xaxis.set_major_formatter(ticker.FuncFormatter(format_func))
    plt.ylim(-2, 202)
    plt.tight_layout()
    plt.show()
    
def update_ramp_signal_control_logic(metering_rate, cycle_duration, ramp):
    """
    Adjusts traffic light phases based on the green time share.

    Parameters:
    - metering_rate: proportion of green time in the cycle (0.0 - 1.0)
    - cycle_duration: total duration of one cycle
    - ramp: traffic light intersection ID (from SUMO)
    """
    # determine red and green time
    green_time = int(metering_rate * cycle_duration)
    red_time = cycle_duration - green_time
    # write new times to traffic light control logic
    traffic_light_logic = traci.trafficlight.getAllProgramLogics(ramp)[0]
    for ph_id in range(0, len(traffic_light_logic.phases)):
        if ph_id == 0:  # G
            traffic_light_logic.phases[ph_id].minDur = green_time
            traffic_light_logic.phases[ph_id].maxDur = green_time
            traffic_light_logic.phases[ph_id].duration = green_time
        elif ph_id == 1:  # R
            traffic_light_logic.phases[ph_id].minDur = red_time
            traffic_light_logic.phases[ph_id].maxDur = red_time
            traffic_light_logic.phases[ph_id].duration = red_time
    traci.trafficlight.setProgramLogic(ramp, traffic_light_logic)
    # reset traffic controller to use new logic
    traci.trafficlight.setPhase(ramp, 0)

def update_ramp_signal_control_logic_RL(ramp, action):
    """
    Adjusts traffic light phases based on the green time share.

    Parameters:
    - metering_rate: proportion of green time in the cycle (0.0 - 1.0)
    - cycle_duration: total duration of one cycle
    - ramp: traffic light intersection ID (from SUMO)
    """
    # determine red and green time
    cycle_duration = 100
    metering_rate = 0.5
    green_time = int(metering_rate * cycle_duration)
    red_time = cycle_duration - green_time
    # write new times to traffic light control logic
    traffic_light_logic = traci.trafficlight.getAllProgramLogics(ramp)[0]
    for ph_id in range(0, len(traffic_light_logic.phases)):
        if ph_id == 0:  # G
            traffic_light_logic.phases[ph_id].minDur = green_time
            traffic_light_logic.phases[ph_id].maxDur = green_time
            traffic_light_logic.phases[ph_id].duration = green_time
        elif ph_id == 1:  # R
            traffic_light_logic.phases[ph_id].minDur = red_time
            traffic_light_logic.phases[ph_id].maxDur = red_time
            traffic_light_logic.phases[ph_id].duration = red_time
    traci.trafficlight.setProgramLogic(ramp, traffic_light_logic)
    # reset traffic controller to use new logic
    if action==0:
        traci.trafficlight.setPhase(ramp, 0) # green
    else:
        traci.trafficlight.setPhase(ramp, 1) # red
            
    
def generate_RL_highway_snapshot():
    # retrieve vehicle pos from TRACI and SUMO
    veh_pos = {}
    for edge in edges_y_offset:
        vehicles = traci.edge.getLastStepVehicleIDs(edge)
        for veh_id in vehicles:
            pos_x = traci.vehicle.getLaneIndex(veh_id)
            if edge=="on_ramp":
                pos_x = 3 # fourth lane
            pos_y = edges_y_offset[edge] + traci.vehicle.getLanePosition(veh_id)
            veh_pos[veh_id] = [pos_x, pos_y]
    Z = np.asarray(list(veh_pos.values()))
    # convert pos to pixel positions
    matrix = np.zeros((4, RL_PIX_IM_RES_Y))
    if len(veh_pos) > 0:
        x_coords = Z[:, 0].astype(int)
        y_coords = Z[:, 1]
        y_indices = np.floor((y_coords / RL_PIX_HIGHWAY_LENGTH) * (RL_PIX_IM_RES_Y-1)).astype(int)
        y_indices = np.clip(y_indices, 0, (RL_PIX_IM_RES_Y-1))
        matrix[x_coords, y_indices] = RL_PIX_CAR
    # set traffic light pixel
    tl_pos = 2551.27+1007.55+150
    tl_pos = np.floor((tl_pos / RL_PIX_HIGHWAY_LENGTH) * (RL_PIX_IM_RES_Y-1)).astype(int)
    tl_pos = np.clip(tl_pos, 0, (RL_PIX_IM_RES_Y-1))
    if traci.trafficlight.getRedYellowGreenState(ALINEA_TL_ID)=="GGGG":
        matrix[3][tl_pos] = RL_PIX_GREEN
    else:
        matrix[3][tl_pos] = RL_PIX_RED
    return matrix
    
def generate_RL_decision_epsilon(state, neural_network_model):
    # state = state.to(next(neural_network_model.parameters()).device)
    _, q_values = neural_network_model(state)
    q_values = q_values.detach().cpu().numpy()
    actions = []
    for q in q_values:
        if np.random.random() < RL_EPSILON:
            action = np.random.choice(2)  # Explore: random action
        else:
            action = np.argmax(q)  # Exploit: best Q-value action
        actions.append(action)
    action = actions[0]
    return action



############## GENERATE NEURAL NETWORK
class ForkedCNN(nn.Module):
    def __init__(self):
        super(ForkedCNN, self).__init__()
        # Shared convolutional layers
        self.conv1 = nn.Conv2d(in_channels=3, out_channels=32, kernel_size=(1,8), stride=(1,4))
        self.conv2 = nn.Conv2d(in_channels=32, out_channels=64, kernel_size=(1,4), stride=(1,2))
        self.conv3 = nn.Conv2d(in_channels=64, out_channels=64, kernel_size=(1,3), stride=(1,1))
        # Output branch 1
        self.fc1_branch1 = nn.Linear(64 * 4 * 60, 256)  # 15360
        self.output1 = nn.Linear(256, 2)
        # Output branch 2
        self.fc1_branch2 = nn.Linear(64 * 4 * 60, 256)
        self.output2 = nn.Linear(256, 2)

    def forward(self, x):
        # Pass through shared CNN layers
        x = F.relu(self.conv1(x))
        x = F.relu(self.conv2(x))
        x = F.relu(self.conv3(x))
        # Flatten the tensor for the fully connected layers
        x = x.view(x.size(0), -1)
        # Branch 1
        b1 = F.relu(x)
        b1 = F.relu(self.fc1_branch1(b1))
        out1 = self.output1(b1)
        # Branch 2
        b2 = F.relu(x)
        b2 = F.relu(self.fc1_branch2(b2))
        out2 = self.output2(b2)
        return out1, out2




############## MAIN

######## RL AGENT
snapshots_buffer = [np.zeros((4,512)), np.zeros((4,512)), np.zeros((4,512))]
replay_buffer = []
    # fill the replay buffer randomly
for n in range(0, RL_BATCH_SIZE):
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
torch.manual_seed(42)
neural_network_model_qnetwork = ForkedCNN()
neural_network_model_target = ForkedCNN()
neural_network_model_target.load_state_dict(neural_network_model_qnetwork.state_dict())
f_counter = 0


last_best_reward = 0

# training loop over episodes
for episode in range(0, RL_N_EPISODES):    
    previous_state = torch.tensor(np.zeros((1,3,4,512)), dtype=torch.float32)
    previous_action = 0
    # optimizer
    optimizer = torch.optim.Adam(neural_network_model_qnetwork.parameters(), lr=RL_NU)

    ######## QLEARNING OBSERVATION
    data_qlearning = {}
    data_qlearning["queue"] = [[0,0]]
    data_qlearning["speed_1"] = [[0, MAX_SPEED]]
    data_qlearning["speed_2"] = [[0, MAX_SPEED]]
    data_qlearning["speed_3"] = [[0, MAX_SPEED]]
    data_qlearning["speed_1_filt"] = [[0, MAX_SPEED]]
    data_qlearning["speed_2_filt"] = [[0, MAX_SPEED]]
    data_qlearning["speed_3_filt"] = [[0, MAX_SPEED]]
    data_qlearning["speed_filt"] = [[0, MAX_SPEED]]
    data_qlearning["occupancy_1"] = [[0, 0]]
    data_qlearning["occupancy_2"] = [[0, 0]]
    data_qlearning["occupancy_3"] = [[0, 0]]
    data_qlearning["occupancy_1_filt"] = [[0, 0]]
    data_qlearning["occupancy_2_filt"] = [[0, 0]]
    data_qlearning["occupancy_3_filt"] = [[0, 0]]
    data_qlearning["occupancy_filt"] = [[0, 0]]
    
    ######## TRAVEL TIME OBSERVATION
    relevant_edge_start = "spawner"
    relevant_edge_end = "main_line_2"
    vehicles_running = []
    vehicles_starting_time = {}
    travel_times_finished_mainline = {}
    
    ######## SIMULATION
    # Start Sumo
    SUMO_RANDOM_SEED = np.random.randint(1000)
    SUMO_CMD = [SUMO_BINARY, "-c", SUMO_CONFIG_FILE, "--start", "--quit-on-end", "--time-to-teleport", "-1", "--seed", str(SUMO_RANDOM_SEED)]
    traci.start(SUMO_CMD)
    
    alinea_counter = 0
    highway_observation_measure_counter = 0
    rl_counter = 0
    for simulation_timestep in range(0, int(SIMULATION_DURATION_SEC/SIMULATION_TIME_PER_STEP)):
        # run one step
        traci.simulationStep()
        current_time = traci.simulation.getTime()

        # conduct measurements for RL reward - speed and queue length
        if current_time % 1 == 0 :
            sensor_ctr = 1
            for sensor in ALINEA_SENSORS:
                sensor_speed = traci.inductionloop.getLastStepMeanSpeed(sensor)
                sensor_occupancy = traci.inductionloop.getLastStepOccupancy(sensor)
                data_qlearning["speed_"+str(sensor_ctr)].append([current_time, sensor_speed])
                data_qlearning["occupancy_"+str(sensor_ctr)].append([current_time, sensor_occupancy])
                sensor_ctr += 1
            data_qlearning["queue"].append([current_time, traci.lanearea.getJamLengthMeters("ramp_queue_meter")])
            def process_data_filtered_mean(hist_array):
                number_of_measures_considered = MA_FILTER_PERIOD
                data_so_far = np.asarray(hist_array)[:,1]
                data_so_far = data_so_far[-number_of_measures_considered:]
                data_so_far[data_so_far == -1] = np.nan
                filtered_val = np.nanmean(data_so_far)
                return filtered_val
            data_qlearning["speed_1_filt"].append([current_time, process_data_filtered_mean(data_qlearning["speed_1"])])
            data_qlearning["speed_2_filt"].append([current_time, process_data_filtered_mean(data_qlearning["speed_2"])])
            data_qlearning["speed_3_filt"].append([current_time, process_data_filtered_mean(data_qlearning["speed_3"])])
            data_qlearning["occupancy_1_filt"].append([current_time, process_data_filtered_mean(data_qlearning["occupancy_1"])])
            data_qlearning["occupancy_2_filt"].append([current_time, process_data_filtered_mean(data_qlearning["occupancy_2"])])
            data_qlearning["occupancy_3_filt"].append([current_time, process_data_filtered_mean(data_qlearning["occupancy_3"])])
            mean_filt_sp = np.sum([process_data_filtered_mean(data_qlearning["speed_"+str(i)]) for i in [1,2,3]])/3
            mean_filt_oc = np.sum([process_data_filtered_mean(data_qlearning["occupancy_"+str(i)]) for i in [1,2,3]])/3
            if str(mean_filt_sp) == "nan":
                mean_filt_sp = data_qlearning["speed_filt"][-1][1]
            if str(mean_filt_oc) == "nan":
                mean_filt_oc = data_qlearning["occupancy_filt"][-1][1]
            data_qlearning["speed_filt"].append([current_time, mean_filt_sp])
            data_qlearning["occupancy_filt"].append([current_time, mean_filt_oc])

        # conduct measurements - travel time
            # retrieve vehicle ids
        veh_ids_start = traci.edge.getLastStepVehicleIDs(relevant_edge_start)
        veh_ids_insim = traci.vehicle.getIDList()
            # register new vehicles
        for veh_id in veh_ids_start:
            if veh_id not in vehicles_running:
                vehicles_running.append(veh_id)
                vehicles_starting_time[veh_id] = current_time
            # finish completed vehicles
        for veh_id in vehicles_running:
            if veh_id not in veh_ids_insim:
                travel_time = current_time - vehicles_starting_time[veh_id]
                travel_times_finished_mainline[veh_id] = travel_time
                vehicles_running.remove(veh_id)
                
        # conduct RL control
        rl_counter += 1
        if rl_counter == RL_CONTROL_STEPS:
            rl_counter = 0
            # observe state
            snapshots_buffer.insert(0, generate_RL_highway_snapshot())
            snapshots_buffer.pop()
            state = np.reshape(np.stack(snapshots_buffer), (1, 3, 4, 512))
            state = torch.tensor(state, dtype=torch.float32)
            # obtain reward
            reward = RL_MU * data_qlearning["speed_filt"][-1][1] + RL_OMEGA * data_qlearning["queue"][-1][1]
            v = data_qlearning["speed_filt"][-1][1]
            u = data_qlearning["queue"][-1][1]
            # store transition to replay buffer
            transition = [previous_state, previous_action, reward, v, u, state]
            replay_buffer.insert(0,transition)
            if len(replay_buffer)>RL_REPLAY_BUFFER_SIZE:
                replay_buffer.pop()
            # uniformly sample k (batchsize) transitions from replay buffer
            train_batch_transitions = random.sample(replay_buffer, k=RL_BATCH_SIZE)
            # compute gradient of loss function & update weights
            optimizer.zero_grad()
            loss = 0.0
            for transition in train_batch_transitions:
                # Forward pass through the network
                s_values_1, q_values_1 = neural_network_model_qnetwork(transition[0])
                act_q = q_values_1[0,transition[1]]
                # Use target network to get max Q-value for next state
                with torch.no_grad():  # Important: no gradient for target network
                    s_values_2, q_values_2 = neural_network_model_target(transition[5])
                    max_q = torch.max(q_values_2)  # Target network provides stable target
                # Compute losses (now as PyTorch tensors)
                L1 = (transition[2] + RL_GAMMA * max_q - act_q) ** 2
                L2 = (s_values_1[0,0] - transition[3]) ** 2 + (s_values_1[0,1] - transition[4]) ** 2
                L = L1 + RL_LAMBDA * L2
                loss += L
            loss /= len(train_batch_transitions)
            loss.backward()
            optimizer.step()
            f_counter += 1
            # update target network after freeze interval
            if f_counter % RL_FREEZE_INTERVAL == 0:
                neural_network_model_target.load_state_dict(neural_network_model_qnetwork.state_dict())
                print("\t freezed network updated...")
            # choose action with epsilon-greedy-strategy
            action = generate_RL_decision_epsilon(state, neural_network_model_qnetwork)
            # execute action
            update_ramp_signal_control_logic_RL(ALINEA_TL_ID, action)
            # backup
            previous_action = action
            previous_state = state
            
    # Stop Sumo
    traci.close()

    # Print Console Statemement    
    episode_reward = RL_MU * np.mean(np.asarray(data_qlearning["speed_filt"])[:,1]) + RL_OMEGA * np.mean(np.asarray(data_qlearning["queue"])[:,1])
    episode_tt = np.mean(list(travel_times_finished_mainline.values()))
    episode_av_speed = np.mean(np.asarray(data_qlearning["speed_filt"])[:,1])
    episode_av_occ = np.mean(np.asarray(data_qlearning["occupancy_filt"])[:,1])
    episode_av_ql = np.mean(np.asarray(data_qlearning["queue"])[:,1])
    print(episode, "\t", f_counter, "\t", len(replay_buffer), "\t", episode_reward, "\t", episode_tt, "\t", episode_av_speed, "\t", episode_av_occ, "\t", episode_av_ql)
    
    # Store Checkpoint
    if episode % 10 == 0:
        torch.save({
            'model_state_dict': neural_network_model_qnetwork.state_dict(),
            'optimizer_state_dict': optimizer.state_dict(),
            'epoch': episode,
            'loss': loss.item(),
        }, 'qnetwork_checkpoint_'+f"{episode:07d}"+'.pth')
        print("\t checkpoint saved...")
    if episode_reward > last_best_reward:
        last_best_reward = episode_reward
        torch.save({
            'model_state_dict': neural_network_model_qnetwork.state_dict(),
            'optimizer_state_dict': optimizer.state_dict(),
            'epoch': episode,
            'loss': loss.item(),
        }, 'qnetwork_checkpoint_lastbest.pth')
        print("\t saved last best checkpoint...")
        
torch.save(replay_buffer, 'replay_buffer.pt')