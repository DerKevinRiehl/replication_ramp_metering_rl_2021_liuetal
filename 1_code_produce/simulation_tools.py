# #############################################################################
# Set of useful tool methods for simulations.
# #############################################################################




############## IMPORTS
import os
import sys
import numpy as np
from itertools import combinations
from datetime import datetime, timedelta
import zipfile
import traci
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.ticker as ticker
from matplotlib.colors import BoundaryNorm, ListedColormap
from scipy.ndimage import gaussian_filter1d
from simulation_const import measurement_parameters, control_parameters




############## LOGGING METHODS

class Logger(object):
    def __init__(self, filename):
        self.terminal = sys.stdout
        self.log = open(filename, "a")

    def write(self, message):
        self.terminal.write(message)  # print to console
        self.log.write(message)       # write to file
        self.log.flush()              # flush after every write

    def flush(self):
        self.terminal.flush()
        self.log.flush()
        
def reroute_logging(log_path):
    sys.stdout = Logger(log_path)

def log_timestamp(msg):
    now_str = datetime.now()
    timestamp_str = "["+now_str.strftime('%Y-%m-%d %H:%M:%S.') + f'{int(now_str.microsecond/10000):02d}'+"]"
    print(timestamp_str, msg)



############## FILE METHODS

def compress_file(file_src, file_zip):
    with zipfile.ZipFile(file_zip, 'w', compression=zipfile.ZIP_LZMA) as zipf:
        zipf.write(file_src, arcname=os.path.basename(file_src))
    os.remove(file_src)

def setup_rl_training_folder(rl_parameters):
    existed = True
    if not os.path.isdir(rl_parameters["path"]):
        os.makedirs(rl_parameters["path"])  
        existed = False
    snapshots_path = os.path.join(rl_parameters["path"], "checkpoints")
    if not os.path.isdir(snapshots_path):
        os.makedirs(snapshots_path)  
        existed = False
    return existed




############## SETUP VARIABLES METHODS

def setup_variables_alinea():
    """
    This function sets up all variables for ALINEA.
    """
    measurement_data_alinea = {}
    for sensor in control_parameters["merging_area_sensors"]:
        measurement_data_alinea[sensor] = {}
        measurement_data_alinea[sensor]["occupancy_l_interval"] = [[0, 0]]
    measurement_data_alinea["metering_rate"] = [[0, 100.0]]
    measurement_data_alinea["metering_occupancy"] = [[0, 0.0]]
    measurement_data_alinea["queue_length_m"] = [[0, 0]]
    measurement_data_alinea["previous_metering_rate"] = 100.0
    measurement_data_alinea["previous_occupancy"] = 0.0
    measurement_data_alinea["counter"] = 0
    return measurement_data_alinea

def setup_variables_pialinea():
    """
    This function sets up all variables for PIALINEA (proposed as benchmark by Liu et al. 2021).
    """
    measurement_data_pialinea = {
        "control_counter": 0,
        "last_valid_speed": 30.00,
        "hf_occupancy_list": [],
        "hf_velocity_list": [],
        "hf_queuelength_m_list": [],
        "ahf_queuelength_m_list": [],
        "ch_occupancy": [],
        "ch_velocity": [],
        "ch_queuelength_m": [],
        "previous_red_rate": 0,
        "previous_occupancy": 0,
        "cycle_duration": 4,
        "ch_metering_rates": [],
        "ch_cycle_durations": []
    }
    return measurement_data_pialinea

def setup_variables_highway_observation(simulation_parameters):
    """
    This function sets up all variables for highway observation measurements.
    """
    # Determine sensors and positions
    measurement_highway_relevant_detectors, relevant_detectors_lines = _determine_highway_sensors_from_file(simulation_parameters["sensor_file_highway"])
    sensor_to_group, group_to_position = _determine_sensor_groups(relevant_detectors_lines)
    # Data storage for sensors
    measurement_data_highway_observation = {}
    measurement_data_highway_observation["sensors"] = {}
    measurement_data_highway_observation["counter"] = 0
    for sensor in measurement_highway_relevant_detectors:
        measurement_data_highway_observation["sensors"][sensor] = {}
        measurement_data_highway_observation["sensors"][sensor]["speed_l_interval"] = [[0, measurement_parameters["highway_observation"]["default_max_speed"]]]
        measurement_data_highway_observation["sensors"][sensor]["occupancy_l_interval"] = [[0, measurement_parameters["highway_observation"]["default_min_occupancy"]]]
    sensor_info = {
        "sensor_to_group": sensor_to_group, 
        "group_to_position": group_to_position,
        "measurement_highway_relevant_detectors": measurement_highway_relevant_detectors
    }
    return measurement_data_highway_observation, sensor_info

def _determine_highway_sensors_from_file(file):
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

def _determine_sensor_groups(relevant_detectors_lines):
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

def setup_variables_rl_reward_measurements():
    """
    This function sets up all variables for RL reward measurements.
    """
    measurement_data_rl_reward = {
        "control_counter": 0,
        "last_valid_speed": 30.00,
        "hf_occupancy_list": [],
        "hf_velocity_list": [],
        "hf_queuelength_m_list": [],
        "ch_occupancy": [],
        "ch_velocity": [],
        "ch_queuelength_m": [],
        "cycle_duration": 4,
    }    
    return measurement_data_rl_reward

def setup_variables_traveltime_measurements():
    """
    This function sets up all variables for travel time measurements.
    """
    measurement_data_traveltime = {}
    measurement_data_traveltime["vehicle_running"] = []
    measurement_data_traveltime["vehicles_starting_time"] = {}
    measurement_data_traveltime["travel_times_finished_mainline"] = {}
    return measurement_data_traveltime




############## MEASUREMENTS

def measurement_highway_observation(current_time, measurement_data_highway_observation, sensor_info):
    """
    Highway Observation Measurements (across whole highway)
    """
    measurement_data_highway_observation["counter"] += 1
    if measurement_data_highway_observation["counter"] == measurement_parameters["highway_observation"]["detector_period"]:
        measurement_data_highway_observation["counter"] = 0
        for sensor in sensor_info["measurement_highway_relevant_detectors"]:
            measurement_data_highway_observation["sensors"][sensor]["speed_l_interval"].append([current_time, traci.inductionloop.getLastIntervalMeanSpeed(sensor)])
            measurement_data_highway_observation["sensors"][sensor]["occupancy_l_interval"].append([current_time, traci.inductionloop.getLastIntervalOccupancy(sensor)])
    return measurement_data_highway_observation

def measurement_traveltime(measurement_data_traveltime, current_time):
    """
    Travel time measurements (of all vehicles on mainline of highway, excluding cars entering from ramps)
    """
        # retrieve vehicle ids
    veh_ids_start = traci.edge.getLastStepVehicleIDs(measurement_parameters["travel_time"]["relevant_edge_start"])
    veh_ids_insim = traci.vehicle.getIDList()
        # register new vehicles
    for veh_id in veh_ids_start:
        if veh_id not in measurement_data_traveltime["vehicle_running"]:
            measurement_data_traveltime["vehicle_running"].append(veh_id)
            measurement_data_traveltime["vehicles_starting_time"][veh_id] = current_time
        # finish completed vehicles
    for veh_id in measurement_data_traveltime["vehicle_running"]:
        if veh_id not in veh_ids_insim:
            travel_time = current_time - measurement_data_traveltime["vehicles_starting_time"][veh_id]
            measurement_data_traveltime["travel_times_finished_mainline"][veh_id] = travel_time
            measurement_data_traveltime["vehicle_running"].remove(veh_id)
    return measurement_data_traveltime

def measurement_rl_reward(measurement_data_rl_reward, simulation_parameters, current_time):
    """
    Merging Area & Ramp related measurements (speed, queue length), necessary for reward function of reinforcement learning (rl).
    """
    # always measure
    vals_occ = []
    vals_vel = []
    for sensor in control_parameters["merging_area_sensors"]:
        vals_occ.append(traci.inductionloop.getLastStepOccupancy(sensor))
        vals_vel.append(traci.inductionloop.getLastStepMeanSpeed(sensor))
    measurement_data_rl_reward["hf_occupancy_list"].append([current_time, *vals_occ])
    measurement_data_rl_reward["hf_velocity_list"].append([current_time, *vals_vel])    
    measurement_data_rl_reward["hf_queuelength_m_list"].append([current_time, traci.lanearea.getJamLengthMeters("ramp_queue_meter")])
    # every 4 seconds aggregation
    measurement_data_rl_reward["control_counter"] += 1
    if measurement_data_rl_reward["control_counter"] >= int(measurement_data_rl_reward["cycle_duration"]/simulation_parameters["time_step"]):
        measurement_data_rl_reward["control_counter"] = 0
        # mean occupancy
        mean_occupancy = np.nanmean(np.asarray(measurement_data_rl_reward["hf_occupancy_list"])[:,1:3])
        measurement_data_rl_reward["ch_occupancy"].append([current_time, mean_occupancy])
        # mean queue length
        mean_queuelength = np.nanmean(np.asarray(measurement_data_rl_reward["hf_queuelength_m_list"])[:,1])
        measurement_data_rl_reward["ch_queuelength_m"].append([current_time, mean_queuelength])
        # mean velocity
        flattened_vel = np.asarray(measurement_data_rl_reward["hf_velocity_list"])[:,1:3].flatten()
        filtered = flattened_vel[flattened_vel != -1] #select only values not equal to -1
        result_list = filtered.tolist()
        if len(result_list)==0:
            mean_speed = measurement_data_rl_reward["last_valid_speed"]
        else:
            mean_speed = np.nanmean(result_list)
        measurement_data_rl_reward["ch_velocity"].append([current_time, mean_speed])
        measurement_data_rl_reward["last_valid_speed"] = mean_speed
        # reset lists
        measurement_data_rl_reward["hf_occupancy_list"] = []
        measurement_data_rl_reward["hf_velocity_list"] = []
        measurement_data_rl_reward["hf_queuelength_m_list"] = []     
    return measurement_data_rl_reward




############## CONTROL

def control_alinea(alinea_parameters, measurement_data_alinea, current_time):
    """
    This function implements the ALINEA ramp metering controller (which is updating the metering rates).
    This function also conducts necessary measurements of the merging area.
    """
    measurement_data_alinea["counter"] += 1
    if measurement_data_alinea["counter"] == alinea_parameters["measurement_period"]:
        measurement_data_alinea["counter"] = 0
        for sensor in control_parameters["merging_area_sensors"]:
            measurement_data_alinea[sensor]["occupancy_l_interval"].append([current_time, traci.inductionloop.getLastIntervalOccupancy(sensor)])
        # determine current occupancy
        current_occupancy = np.nanmean([measurement_data_alinea[sensor]["occupancy_l_interval"][-1][1] for sensor in control_parameters["merging_area_sensors"]])
        # alinea law
        alinea_metering_rate = measurement_data_alinea["previous_metering_rate"] + alinea_parameters["K_R"] * (alinea_parameters["target_occupancy"] - current_occupancy) - alinea_parameters["K_P"] * (measurement_data_alinea["previous_occupancy"] - current_occupancy)
        alinea_metering_rate = min(max(alinea_metering_rate, alinea_parameters["min_rate"]), alinea_parameters["max_rate"])
        # record
        measurement_data_alinea["metering_rate"].append([current_time, alinea_metering_rate])
        measurement_data_alinea["metering_occupancy"].append([current_time, current_occupancy])
        measurement_data_alinea["previous_occupancy"] = current_occupancy
        measurement_data_alinea["previous_metering_rate"] = alinea_metering_rate
        measurement_data_alinea["queue_length_m"].append([current_time, traci.lanearea.getLastIntervalMaxJamLengthInMeters("ramp_queue_meter")])
        # control
        _update_ramp_signal_control_logic_alinea(metering_rate=alinea_metering_rate/100, cycle_duration=alinea_parameters["cycle_time"], ramp=control_parameters["metering_light_id"])
    return measurement_data_alinea

def _update_ramp_signal_control_logic_alinea(metering_rate, cycle_duration, ramp):
    """
    This function adjusts the traffic light phases of an intersection, based on the metering rate (green time share).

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

def control_pialinea(pialinea_parameters, simulation_parameters, measurement_data_pialinea, current_time):
    """
    This function implements the PI-ALINEA ramp metering controller from Liu et al. 2021 (which is updating the red rates).
    This version of ALINEA explicitly does not work as the original fixed cycle duration approach from Papageorgious et al., as this version of ALINEA
    has a fixed green time duration, but a variable red time duration (and thus a fixed cycle duration).
    This function also conducts necessary measurements of the merging area.
    """
    # always measure
    vals_occ = []
    vals_vel = []
    for sensor in control_parameters["merging_area_sensors"]:
        vals_occ.append(traci.inductionloop.getLastStepOccupancy(sensor))
        vals_vel.append(traci.inductionloop.getLastStepMeanSpeed(sensor))
    measurement_data_pialinea["hf_occupancy_list"].append([current_time, *vals_occ])
    measurement_data_pialinea["hf_velocity_list"].append([current_time, *vals_vel])    
    measurement_data_pialinea["hf_queuelength_m_list"].append([current_time, traci.lanearea.getJamLengthMeters("ramp_queue_meter")])
    measurement_data_pialinea["ahf_queuelength_m_list"].append([current_time, traci.lanearea.getJamLengthMeters("ramp_queue_meter")])
    # every 4 seconds aggregation
    measurement_data_pialinea["control_counter"] += 1
    if measurement_data_pialinea["control_counter"] >= int(measurement_data_pialinea["cycle_duration"]/simulation_parameters["time_step"]):
        measurement_data_pialinea["control_counter"] = 0
        # mean occupancy
        mean_occupancy = np.nanmean(np.asarray(measurement_data_pialinea["hf_occupancy_list"])[:,1:3])
        measurement_data_pialinea["ch_occupancy"].append([current_time, mean_occupancy])
        # mean queue length
        mean_queuelength = np.nanmean(np.asarray(measurement_data_pialinea["hf_queuelength_m_list"])[:,1])
        measurement_data_pialinea["ch_queuelength_m"].append([current_time, mean_queuelength])
        # mean velocity
        flattened_vel = np.asarray(measurement_data_pialinea["hf_velocity_list"])[:,1:3].flatten()
        filtered = flattened_vel[flattened_vel != -1] #select only values not equal to -1
        result_list = filtered.tolist()
        if len(result_list)==0:
            mean_speed = measurement_data_pialinea["last_valid_speed"]
        else:
            mean_speed = np.nanmean(result_list)
        measurement_data_pialinea["ch_velocity"].append([current_time, mean_speed])
        measurement_data_pialinea["last_valid_speed"] = mean_speed
        # reset lists
        measurement_data_pialinea["hf_occupancy_list"] = []
        measurement_data_pialinea["hf_velocity_list"] = []
        measurement_data_pialinea["hf_queuelength_m_list"] = []
        # alinea law
        current_occupancy = mean_occupancy
        pialinea_red_rate = measurement_data_pialinea["previous_red_rate"] + pialinea_parameters["K_R"] * (current_occupancy - pialinea_parameters["target_occupancy"])/100 - pialinea_parameters["K_P"] * (measurement_data_pialinea["previous_occupancy"] - current_occupancy)/100
        pialinea_red_rate = max(pialinea_red_rate, pialinea_parameters["min_red_rate"])
        # record
        measurement_data_pialinea["previous_occupancy"] = current_occupancy
        measurement_data_pialinea["previous_red_rate"] = pialinea_red_rate
        # control
        total_cycle_duration = _update_ramp_signal_control_logic_pialinea(red_rate=pialinea_red_rate, step_size=pialinea_parameters["step_size"], ramp=control_parameters["metering_light_id"])
        # total_cycle_duration = 10
        measurement_data_pialinea["cycle_duration"] = total_cycle_duration
        measurement_data_pialinea["ch_metering_rates"].append([current_time, pialinea_red_rate])
        measurement_data_pialinea["ch_cycle_durations"].append([current_time, total_cycle_duration])
    return measurement_data_pialinea

def _update_ramp_signal_control_logic_pialinea(red_rate, step_size, ramp):
    """
    This function adjusts the traffic light phases of an intersection, based on the metering rate (red time factor).

    Parameters:
    - red_rate: duration of red rate as a factor of step_size (green time duration)
    - step_size: green time duration in seconds
    - ramp: traffic light intersection ID (from SUMO)
    """
    # determine red and green time    
    green_time = int(step_size)
    red_time = int(step_size*red_rate)
    total_cycle_duration = green_time + red_time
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
    return total_cycle_duration

def _update_ramp_signal_control_logic_RL(action):
    """
    This function adjusts the traffic light phases based on an intersection, based on the RL agents decision.

    Parameters:
    - action: 0 (green) or 1 (red)
    """
    # determine red and green time
    cycle_duration = 100
    metering_rate = 0.5
    green_time = int(metering_rate * cycle_duration)
    red_time = cycle_duration - green_time
    # write new times to traffic light control logic
    traffic_light_logic = traci.trafficlight.getAllProgramLogics(control_parameters["metering_light_id"])[0]
    for ph_id in range(0, len(traffic_light_logic.phases)):
        if ph_id == 0:  # G
            traffic_light_logic.phases[ph_id].minDur = green_time
            traffic_light_logic.phases[ph_id].maxDur = green_time
            traffic_light_logic.phases[ph_id].duration = green_time
        elif ph_id == 1:  # R
            traffic_light_logic.phases[ph_id].minDur = red_time
            traffic_light_logic.phases[ph_id].maxDur = red_time
            traffic_light_logic.phases[ph_id].duration = red_time
    traci.trafficlight.setProgramLogic(control_parameters["metering_light_id"], traffic_light_logic)
    # reset traffic controller to use new logic
    if action==0:
        traci.trafficlight.setPhase(control_parameters["metering_light_id"], 0) # green
    else:
        traci.trafficlight.setPhase(control_parameters["metering_light_id"], 1) # red




############## DISPLAY METHODS

def display_highway_observation_occupancy(data_sensors, sensor_info, simulation_parameters):
    # calculate measurements per highway position     
    measurement = "occupancy_l_interval"
    sensor_data_grouped = {}
    for sensor_id in data_sensors["sensors"]:
        group_id = sensor_info["sensor_to_group"][sensor_id]
        if group_id not in sensor_data_grouped:
            sensor_data_grouped[group_id] = []
        sensor_data_grouped[group_id].append(data_sensors["sensors"][sensor_id][measurement])
    for group_id in sensor_data_grouped:
        arr = np.asarray(sensor_data_grouped[group_id])
        sensor_data_grouped[group_id] = np.nanmean(arr, axis=0)
    for group_id in sensor_data_grouped:
        # Replace -1 values in the second column with MIN_OCCUPANCY = 0
        sensor_data_grouped[group_id][sensor_data_grouped[group_id][:, 1] == -1, 1] = 0
    # create heatmap
    groups = list(sensor_data_grouped.keys())
    positions = np.array([sensor_info["group_to_position"][g] for g in groups])
    sorted_indices = np.argsort(positions)
    sorted_positions = positions[sorted_indices]
    sorted_groups = [groups[i] for i in sorted_indices]
    times = sensor_data_grouped["group_1"][:,0]
    heatmap_data = np.zeros((len(sorted_groups), len(times)))
    for i, g in enumerate(sorted_groups):
        heatmap_data[i, :] = sensor_data_grouped[g][:, 1]
    # filter & interpolate heatmap
        # Create a custom colormap from blue to red through rainbow colors.
    colors = ['red', 'orange', 'yellow', 'green', 'blue', 'darkblue']
    cmap = mcolors.LinearSegmentedColormap.from_list('custom_rainbow', colors)
        # Convert times from seconds to datetime objects starting from 07:50
    SIMULATION_START_TIME = datetime.strptime("07:50", "%H:%M")
    time_datetimes = [SIMULATION_START_TIME + timedelta(seconds=t) for t in times]
        # Filter data to include only times between 08:00 and 09:00
    start_plot = datetime.strptime("08:00", "%H:%M")
    end_plot = datetime.strptime("09:00", "%H:%M")
    time_mask = [(t >= start_plot) and (t <= end_plot) for t in time_datetimes]
    filtered_times = np.array(times)[time_mask]
    heatmap_data_filtered = heatmap_data[:, time_mask]
        # interpolation (Gaussian) to increase resolution over time
    new_num_times = heatmap_data_filtered.shape[1] * 2  # double the temporal resolution
    x_old = np.linspace(0, 1, heatmap_data_filtered.shape[1])
    x_new = np.linspace(0, 1, new_num_times)
    heatmap_data_interp = gaussian_filter1d(heatmap_data_filtered, sigma=1, axis=1, mode='nearest')
    heatmap_data_interp = np.array([
        np.interp(x_new, x_old, row) for row in heatmap_data_interp
    ])
    filtered_times_interp = np.interp(
        np.arange(new_num_times), 
        np.linspace(0, new_num_times-1, len(filtered_times)), 
        filtered_times
    )
    heatmap_data_interp_bound = heatmap_data_interp.copy()
    # plotting heatmap
    plt.figure(figsize=(9, 8))
    def format_func(x, pos): # Format x-axis with hh:mm labels every 10 minutes
        time = SIMULATION_START_TIME + timedelta(seconds=x)
        return time.strftime('%H:%M')
    plt.subplot(3,1,1)
    im = plt.imshow(heatmap_data_filtered, aspect='auto', 
                extent=[filtered_times[0], filtered_times[-1], sorted_positions[0], sorted_positions[-1]],
                origin='lower', cmap=cmap)
    plt.colorbar(im, label='Occupancy (%)')
    plt.xlabel('Time')
    plt.ylabel('Distance (m)')
    plt.title('Occupancy Heatmap over Time and Position [Random Seed: '+str(simulation_parameters["sumo_random_seed"])+"]", fontweight="bold")
    plt.gca().xaxis.set_major_locator(ticker.MultipleLocator(600))  # 600 seconds = 10 minutes
    plt.gca().xaxis.set_major_formatter(ticker.FuncFormatter(format_func))
    plt.xlim(filtered_times_interp[0], filtered_times_interp[-1])
    plt.ylim(0,4000)
    plt.subplot(3,1,2)
    im = plt.imshow(heatmap_data_interp, aspect='auto', 
                extent=[filtered_times_interp[0], filtered_times_interp[-1], sorted_positions[0], sorted_positions[-1]],
                origin='lower', cmap=cmap)
    plt.colorbar(im, label='Occupancy (%)')
    plt.xlabel('Time')
    plt.ylabel('Distance (m)')
    plt.title('Interpolated Occupancy Heatmap over Time and Position [Random Seed: '+str(simulation_parameters["sumo_random_seed"])+"]", fontweight="bold")
    plt.gca().xaxis.set_major_locator(ticker.MultipleLocator(600))  # 600 seconds = 10 minutes
    plt.gca().xaxis.set_major_formatter(ticker.FuncFormatter(format_func))
    plt.xlim(filtered_times_interp[0], filtered_times_interp[-1])
    plt.ylim(0,4000)
    plt.subplot(3,1,3)
    levels = [0, 1, 2, 3, 4, 5, 6, 7, 8, 9]
    # Define a colormap with exact colors for each interval (9 intervals need 9 colors)
    colors = ["green", 'red', 'darkorange', 'orange', 'yellow', 'green', 'darkgreen', 'blue', 'darkblue', 'darkblue']  # example, you can customize
    cmap = ListedColormap(colors)
    norm = BoundaryNorm(levels, ncolors=cmap.N, extend='min')
    im = plt.contourf(filtered_times_interp, sorted_positions, heatmap_data_interp_bound, levels=levels, cmap=cmap, norm=norm)
    plt.colorbar(im, label='Occupancy (%)')
    plt.xlabel('Time')
    plt.ylabel('Distance (m)')
    plt.title('Interpolated Speed Contourplot over Time and Position [Random Seed: '+str(simulation_parameters["sumo_random_seed"])+"]", fontweight="bold")
    plt.gca().xaxis.set_major_locator(ticker.MultipleLocator(600))  # 600 seconds = 10 minutes
    plt.gca().xaxis.set_major_formatter(ticker.FuncFormatter(format_func))
    plt.xlim(filtered_times_interp[0], filtered_times_interp[-1])
    plt.ylim(0,4000)
    plt.tight_layout()
    plt.show()

def display_highway_observation_speed(data_sensors, sensor_info, simulation_parameters):
    # add bottom sensor row
    sensor_info["group_to_position"]["group_0"] = 0
    # calculate measurements per highway position     
    measurement = "speed_l_interval"
    sensor_data_grouped = {}
    for sensor_id in data_sensors["sensors"]:
        group_id = sensor_info["sensor_to_group"][sensor_id]
        if group_id not in sensor_data_grouped:
            sensor_data_grouped[group_id] = []
        sensor_data_grouped[group_id].append(data_sensors["sensors"][sensor_id][measurement])
    for group_id in sensor_data_grouped:
        arr = np.asarray(sensor_data_grouped[group_id])
        sensor_data_grouped[group_id] = np.nanmean(arr, axis=0)
    for group_id in sensor_data_grouped:
        # Replace -1 values in the second column with MAX_SPEED
        sensor_data_grouped[group_id][sensor_data_grouped[group_id][:, 1] == -1, 1] = measurement_parameters["highway_observation"]["default_max_speed"]
    sensor_data_grouped["group_0"] = sensor_data_grouped["group_1"].copy()
    sensor_data_grouped["group_0"][:,1] = measurement_parameters["highway_observation"]["default_max_speed"]
    # create heatmap
    groups = list(sensor_data_grouped.keys())
    positions = np.array([sensor_info["group_to_position"][g] for g in groups])
    sorted_indices = np.argsort(positions)
    sorted_positions = positions[sorted_indices]
    sorted_groups = [groups[i] for i in sorted_indices]
    times = sensor_data_grouped["group_1"][:,0]
    heatmap_data = np.zeros((len(sorted_groups), len(times)))
    for i, g in enumerate(sorted_groups):
        heatmap_data[i, :] = sensor_data_grouped[g][:, 1]
    # filter & interpolate heatmap
        # Create a custom colormap from blue to red through rainbow colors.
    colors = ['red', 'orange', 'yellow', 'green', 'blue', 'darkblue']
    cmap = mcolors.LinearSegmentedColormap.from_list('custom_rainbow', colors)
        # Convert times from seconds to datetime objects starting from 07:50
    time_datetimes = [simulation_parameters["start_time"] + timedelta(seconds=t) for t in times]
        # Filter data to include only times between 08:00 and 09:00
    start_plot = datetime.strptime("08:00", "%H:%M")
    end_plot = datetime.strptime("09:00", "%H:%M")
    time_mask = [(t >= start_plot) and (t <= end_plot) for t in time_datetimes]
    filtered_times = np.array(times)[time_mask]
    heatmap_data_filtered = heatmap_data[:, time_mask]
        # interpolation (Gaussian) to increase resolution over time
    new_num_times = heatmap_data_filtered.shape[1] * 2  # double the temporal resolution
    x_old = np.linspace(0, 1, heatmap_data_filtered.shape[1])
    x_new = np.linspace(0, 1, new_num_times)
    heatmap_data_interp = gaussian_filter1d(heatmap_data_filtered, sigma=1, axis=1, mode='nearest')
    heatmap_data_interp = np.array([
        np.interp(x_new, x_old, row) for row in heatmap_data_interp
    ])
    filtered_times_interp = np.interp(
        np.arange(new_num_times), 
        np.linspace(0, new_num_times-1, len(filtered_times)), 
        filtered_times
    )
    heatmap_data_interp_bound = heatmap_data_interp.copy()
    heatmap_data_interp_bound[heatmap_data_interp_bound > 21] = 21.0
    heatmap_data_interp_bound[heatmap_data_interp_bound < 12] = 12.0
    # plotting heatmap
    plt.figure(figsize=(9, 8))
    def format_func(x, pos): # Format x-axis with hh:mm labels every 10 minutes
        time = simulation_parameters["start_time"] + timedelta(seconds=x)
        return time.strftime('%H:%M')
    plt.subplot(3,1,1)
    im = plt.imshow(heatmap_data_filtered, aspect='auto', 
                extent=[filtered_times[0], filtered_times[-1], sorted_positions[0], sorted_positions[-1]],
                origin='lower', cmap=cmap, vmin=12, vmax=21)
    plt.colorbar(im, label='Speed (m/s)')
    plt.xlabel('Time')
    plt.ylabel('Distance (m)')
    plt.title('Speed Heatmap over Time and Position [Random Seed: '+str(simulation_parameters["sumo_random_seed"])+"]", fontweight="bold")
    plt.gca().xaxis.set_major_locator(ticker.MultipleLocator(600))  # 600 seconds = 10 minutes
    plt.gca().xaxis.set_major_formatter(ticker.FuncFormatter(format_func))
    plt.xlim(filtered_times_interp[0], filtered_times_interp[-1])
    plt.ylim(0,4000)
    # interpolated heatmap
    plt.subplot(3,1,2)
    im = plt.imshow(heatmap_data_interp, aspect='auto', 
                extent=[filtered_times_interp[0], filtered_times_interp[-1], sorted_positions[0], sorted_positions[-1]],
                origin='lower', cmap=cmap, vmin=12, vmax=21)
    plt.colorbar(im, label='Speed (m/s)')
    plt.xlabel('Time')
    plt.ylabel('Distance (m)')
    plt.title('Interpolated Speed Heatmap over Time and Position [Random Seed: '+str(simulation_parameters["sumo_random_seed"])+"]", fontweight="bold")
    plt.gca().xaxis.set_major_locator(ticker.MultipleLocator(600))  # 600 seconds = 10 minutes
    plt.gca().xaxis.set_major_formatter(ticker.FuncFormatter(format_func))
    plt.xlim(filtered_times_interp[0], filtered_times_interp[-1])
    plt.ylim(0,4000)
    # contour plot
    plt.subplot(3,1,3)
    # levels = [12, 13, 14, 15, 16, 17, 18, 19, 20, 21]
    # norm = BoundaryNorm(levels, ncolors=cmap.N, extend='min')
    # im = plt.contourf(filtered_times_interp, sorted_positions, heatmap_data_interp_bound, levels=levels, cmap=cmap, norm=norm)
    levels = [12, 13, 14, 15, 16, 17, 18, 19, 20, 21]
    # Define a colormap with exact colors for each interval (9 intervals need 9 colors)
    colors = ["green", 'red', 'darkorange', 'orange', 'yellow', 'green', 'darkgreen', 'blue', 'darkblue', 'darkblue']  # example, you can customize
    cmap = ListedColormap(colors)
    norm = BoundaryNorm(levels, ncolors=cmap.N, extend='min')
    im = plt.contourf(filtered_times_interp, sorted_positions, heatmap_data_interp_bound, levels=levels, cmap=cmap, norm=norm)
    plt.colorbar(im, label='Speed (m/s)')
    plt.xlabel('Time')
    plt.ylabel('Distance (m)')
    plt.title('Interpolated Speed Contourplot over Time and Position [Random Seed: '+str(simulation_parameters["sumo_random_seed"])+"]", fontweight="bold")
    plt.gca().xaxis.set_major_locator(ticker.MultipleLocator(600))  # 600 seconds = 10 minutes
    plt.gca().xaxis.set_major_formatter(ticker.FuncFormatter(format_func))
    plt.xlim(filtered_times_interp[0], filtered_times_interp[-1])
    plt.ylim(0,4000)
    # finalize
    plt.tight_layout()
    plt.show()

def display_alinea_control_statistics(data_sensors_alinea, alinea_parameters, simulation_parameters): 
    data_alinea = []
    for sensor in control_parameters["merging_area_sensors"]:
        data_alinea.append(data_sensors_alinea[sensor]["occupancy_l_interval"])
    data_alinea = np.asarray(data_alinea)
    data_alinea = np.nanmean(data_alinea, axis=0)
    data_sensors_alinea["metering_rate"] = np.asarray(data_sensors_alinea["metering_rate"])
    data_sensors_alinea["metering_occupancy"] = np.asarray(data_sensors_alinea["metering_occupancy"])
    data_sensors_alinea["queue_length_m"] = np.asarray(data_sensors_alinea["queue_length_m"])
    def format_func(x, pos): # Format x-axis with hh:mm labels every 10 minutes
        time = simulation_parameters["start_time"] + timedelta(seconds=x)
        return time.strftime('%H:%M')
    plt.figure()
    plt.subplot(3,1,1)
    plt.ylabel("Queue Length [m]")
    plt.plot(data_sensors_alinea["queue_length_m"][:,0], data_sensors_alinea["queue_length_m"][:,1])
    plt.gca().xaxis.set_major_locator(ticker.MultipleLocator(600))  # 600 seconds = 10 minutes
    plt.gca().xaxis.set_major_formatter(ticker.FuncFormatter(format_func))
    plt.subplot(3,1,2)
    plt.ylabel("Occupancy [%]")
    # plt.plot(data_alinea[:,0], data_alinea[:,1])
    plt.plot(data_sensors_alinea["metering_occupancy"][:,0], data_sensors_alinea["metering_occupancy"][:,1])
    plt.axhline(alinea_parameters["target_occupancy"], color="black", linestyle="--")
    plt.gca().xaxis.set_major_locator(ticker.MultipleLocator(600))  # 600 seconds = 10 minutes
    plt.gca().xaxis.set_major_formatter(ticker.FuncFormatter(format_func))
    plt.subplot(3,1,3)
    plt.ylabel("ALINEA\nMetering Rate [%]")
    plt.plot(data_sensors_alinea["metering_rate"][:,0], data_sensors_alinea["metering_rate"][:,1])
    plt.gca().xaxis.set_major_locator(ticker.MultipleLocator(600))  # 600 seconds = 10 minutes
    plt.gca().xaxis.set_major_formatter(ticker.FuncFormatter(format_func))
    plt.ylim(0,100)
    plt.tight_layout()
    plt.show()

def display_pialinea_control_statistics(measurement_data_pialinea, pialinea_parameters):
    plt.figure()
    plt.subplot(2,2,1)
    plt.ylabel("Occupancy [%]")
    plt.plot(np.asarray(measurement_data_pialinea["ch_occupancy"])[:,0], np.asarray(measurement_data_pialinea["ch_occupancy"])[:,1])
    plt.axhline(pialinea_parameters["target_occupancy"], linestyle="--", color="black")
    plt.subplot(2,2,2)
    plt.ylabel("Velocity [m/s]")
    plt.plot(np.asarray(measurement_data_pialinea["ch_velocity"])[:,0], np.asarray(measurement_data_pialinea["ch_velocity"])[:,1])
    plt.subplot(2,2,3)
    plt.ylabel("Cycle Duration [s]")
    plt.plot(np.asarray(measurement_data_pialinea["ch_cycle_durations"])[:,0], np.asarray(measurement_data_pialinea["ch_cycle_durations"])[:,1])
    plt.subplot(2,2,4)
    plt.ylabel("Queuelength [m]")
    plt.plot(np.asarray(measurement_data_pialinea["ch_queuelength_m"])[:,0], np.asarray(measurement_data_pialinea["ch_queuelength_m"])[:,1])
    
    plt.tight_layout()
    plt.show()

def print_mean_travel_time_mainline(travel_times_finished_mainline):
    mean_travel_time = np.mean(list(travel_times_finished_mainline.values()))
    print("MEAN TRAVEL TIME MAINLINE: ", mean_travel_time, "[s]")
    return mean_travel_time

def display_travel_time_mainline(measurement_data_traveltime):
    vehicles_starting_time = measurement_data_traveltime["vehicles_starting_time"]
    travel_times_finished_mainline = measurement_data_traveltime["travel_times_finished_mainline"]
    mean_travel_time = print_mean_travel_time_mainline(travel_times_finished_mainline)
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

def display_rl_reward_data(measurement_data_rl_reward, simulation_parameters):
    def format_func(x, pos): # Format x-axis with hh:mm labels every 10 minutes
        time = simulation_parameters["start_time"] + timedelta(seconds=x)
        return time.strftime('%H:%M')
    plt.figure(figsize=(6,6))
    plt.subplot(3,1,1)
    plt.plot(np.asarray(measurement_data_rl_reward["ch_velocity"])[:,0], np.asarray(measurement_data_rl_reward["ch_velocity"])[:,1])
    plt.ylabel("Mean Speed\n[m/s]")
    plt.gca().xaxis.set_major_locator(ticker.MultipleLocator(600))  # 600 seconds = 10 minutes
    plt.gca().xaxis.set_major_formatter(ticker.FuncFormatter(format_func))
    plt.subplot(3,1,2)
    plt.plot(np.asarray(measurement_data_rl_reward["ch_occupancy"])[:,0], np.asarray(measurement_data_rl_reward["ch_occupancy"])[:,1])
    plt.ylabel("Occupancy\n[%]")
    plt.gca().xaxis.set_major_locator(ticker.MultipleLocator(600))  # 600 seconds = 10 minutes
    plt.gca().xaxis.set_major_formatter(ticker.FuncFormatter(format_func))
    plt.subplot(3,1,3)
    plt.plot(np.asarray(measurement_data_rl_reward["ch_queuelength_m"])[:,0], np.asarray(measurement_data_rl_reward["ch_queuelength_m"])[:,1])
    plt.ylabel("Queue Length\n[m]")
    plt.gca().xaxis.set_major_locator(ticker.MultipleLocator(600))  # 600 seconds = 10 minutes
    plt.gca().xaxis.set_major_formatter(ticker.FuncFormatter(format_func))
    plt.ylim(-2, 202)
    plt.tight_layout()
    plt.show()
    
    