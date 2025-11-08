# #############################################################################
# Simulation with ALINEA that can be controlled with run arguments
# #############################################################################




############## IMPORTS
import os
import sys
import argparse
import json
if 'SUMO_HOME' in os.environ:
    sys.path.append(os.path.join(os.environ['SUMO_HOME'], 'tools'))
import traci
import matplotlib.pyplot as plt
import numpy as np
from itertools import combinations
import matplotlib.colors as mcolors
import matplotlib.ticker as ticker
from datetime import datetime, timedelta
from scipy.ndimage import gaussian_filter1d
from matplotlib.colors import BoundaryNorm, ListedColormap
    # SUPPRESS WARNINGS
import warnings
warnings.filterwarnings("ignore")




############## PARAMETERS (PLEASE UPDATE ACCORDING TO YOU)
    # SUMO SIMULATION
SUMO_BINARY = "C:/Users/kriehl/AppData/Local/sumo-1.19.0/bin/sumo.exe" # sumo-GUI.exe with GUI but slower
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
ALINEA_TARGET_OCCUPANCY = 3
ALINEA_KR = 90
ALINEA_KP = 50
ALINEA_CYCLE_TIME = 75 # assumption
ALINEA_MEASUREMENT_N_STEPS = int(ALINEA_CYCLE_TIME / SIMULATION_TIME_PER_STEP)
ALINEA_TL_ID = "2970177507"
ALINEA_MIN_RATE = 0
ALINEA_MAX_RATE = 100

MA_FILTER_PERIOD = 150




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

def display_highway_observation_occupancy():
    # calculate measurements per highway position     
    measurement = "occupancy_l_interval"
    sensor_data_grouped = {}
    for sensor_id in data_sensors:
        group_id = sensor_to_group[sensor_id]
        if group_id not in sensor_data_grouped:
            sensor_data_grouped[group_id] = []
        sensor_data_grouped[group_id].append(data_sensors[sensor_id][measurement])
    for group_id in sensor_data_grouped:
        arr = np.asarray(sensor_data_grouped[group_id])
        sensor_data_grouped[group_id] = np.nanmean(arr, axis=0)
    for group_id in sensor_data_grouped:
        # Replace -1 values in the second column with MIN_OCCUPANCY = 0
        sensor_data_grouped[group_id][sensor_data_grouped[group_id][:, 1] == -1, 1] = 0
    # create heatmap
    groups = list(sensor_data_grouped.keys())
    positions = np.array([group_to_position[g] for g in groups])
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
    heatmap_data_interp = gaussian_filter1d(heatmap_data_filtered, sigma=100, axis=1, mode='nearest')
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
    plt.title('Occupancy Heatmap over Time and Position [Random Seed: '+str(SUMO_RANDOM_SEED)+"]", fontweight="bold")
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
    plt.title('Interpolated Occupancy Heatmap over Time and Position [Random Seed: '+str(SUMO_RANDOM_SEED)+"]", fontweight="bold")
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
    plt.title('Interpolated Speed Contourplot over Time and Position [Random Seed: '+str(SUMO_RANDOM_SEED)+"]", fontweight="bold")
    plt.gca().xaxis.set_major_locator(ticker.MultipleLocator(600))  # 600 seconds = 10 minutes
    plt.gca().xaxis.set_major_formatter(ticker.FuncFormatter(format_func))
    plt.xlim(filtered_times_interp[0], filtered_times_interp[-1])
    plt.ylim(0,4000)
    plt.tight_layout()
    plt.show()

def display_highway_observation_speed():
    # add bottom sensor row
    group_to_position["group_0"] = 0
    # calculate measurements per highway position     
    measurement = "speed_l_interval"
    sensor_data_grouped = {}
    for sensor_id in data_sensors:
        group_id = sensor_to_group[sensor_id]
        if group_id not in sensor_data_grouped:
            sensor_data_grouped[group_id] = []
        sensor_data_grouped[group_id].append(data_sensors[sensor_id][measurement])
    for group_id in sensor_data_grouped:
        arr = np.asarray(sensor_data_grouped[group_id])
        sensor_data_grouped[group_id] = np.nanmean(arr, axis=0)
    for group_id in sensor_data_grouped:
        # Replace -1 values in the second column with MAX_SPEED
        sensor_data_grouped[group_id][sensor_data_grouped[group_id][:, 1] == -1, 1] = MAX_SPEED
    sensor_data_grouped["group_0"] = sensor_data_grouped["group_1"].copy()
    sensor_data_grouped["group_0"][:,1] = MAX_SPEED
    # create heatmap
    groups = list(sensor_data_grouped.keys())
    positions = np.array([group_to_position[g] for g in groups])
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
    heatmap_data_interp = gaussian_filter1d(heatmap_data_filtered, sigma=100, axis=1, mode='nearest')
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
        time = SIMULATION_START_TIME + timedelta(seconds=x)
        return time.strftime('%H:%M')
    plt.subplot(3,1,1)
    im = plt.imshow(heatmap_data_filtered, aspect='auto', 
                extent=[filtered_times[0], filtered_times[-1], sorted_positions[0], sorted_positions[-1]],
                origin='lower', cmap=cmap, vmin=12, vmax=21)
    plt.colorbar(im, label='Speed (m/s)')
    plt.xlabel('Time')
    plt.ylabel('Distance (m)')
    plt.title('Speed Heatmap over Time and Position [Random Seed: '+str(SUMO_RANDOM_SEED)+"]", fontweight="bold")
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
    plt.title('Interpolated Speed Heatmap over Time and Position [Random Seed: '+str(SUMO_RANDOM_SEED)+"]", fontweight="bold")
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
    plt.title('Interpolated Speed Contourplot over Time and Position [Random Seed: '+str(SUMO_RANDOM_SEED)+"]", fontweight="bold")
    plt.gca().xaxis.set_major_locator(ticker.MultipleLocator(600))  # 600 seconds = 10 minutes
    plt.gca().xaxis.set_major_formatter(ticker.FuncFormatter(format_func))
    plt.xlim(filtered_times_interp[0], filtered_times_interp[-1])
    plt.ylim(0,4000)
    # finalize
    plt.tight_layout()
    plt.show()

def display_alinea_control_statistics(): 
    data_alinea = []
    for sensor in ALINEA_SENSORS:
        data_alinea.append(data_sensors_alinea[sensor]["occupancy_l_interval"])
    data_alinea = np.asarray(data_alinea)
    data_alinea = np.nanmean(data_alinea, axis=0)
    data_sensors_alinea["metering_rate"] = np.asarray(data_sensors_alinea["metering_rate"])
    data_sensors_alinea["metering_occupancy"] = np.asarray(data_sensors_alinea["metering_occupancy"])
    data_sensors_alinea["queue_length_m"] = np.asarray(data_sensors_alinea["queue_length_m"])
    
    def format_func(x, pos): # Format x-axis with hh:mm labels every 10 minutes
        time = SIMULATION_START_TIME + timedelta(seconds=x)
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
    plt.axhline(ALINEA_TARGET_OCCUPANCY, color="black", linestyle="--")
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

def calculate_mean_travel_time_mainline():
    mean_travel_time = np.mean(list(travel_times_finished_mainline.values()))
    return mean_travel_time

def print_mean_travel_time_mainline():
    mean_travel_time = calculate_mean_travel_time_mainline()
    print("MEAN TRAVEL TIME MAINLINE: ", mean_travel_time, "[s]")
    return mean_travel_time

def display_travel_time_mainline():
    mean_travel_time = print_mean_travel_time_mainline()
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
    
    
    

############## MAIN

seed_results_tt = []
seed_results_sp = []
seed_results_oc = []
seed_results_ql = []

parser = argparse.ArgumentParser()
parser.add_argument('--ALINEA_TARGET_OCCUPANCY', type=float, required=True)
parser.add_argument('--ALINEA_KR', type=int, required=True)
parser.add_argument('--ALINEA_KP', type=int, required=True)
parser.add_argument('--ALINEA_CYCLE_TIME', type=int, required=True)
parser.add_argument('--SUMO_RANDOM_SEED', type=int, required=True)
args = parser.parse_args()

ALINEA_TARGET_OCCUPANCY = args.ALINEA_TARGET_OCCUPANCY
ALINEA_KR = args.ALINEA_KR
ALINEA_KP = args.ALINEA_KP
ALINEA_CYCLE_TIME = args.ALINEA_CYCLE_TIME
SUMO_RANDOM_SEED = args.SUMO_RANDOM_SEED

# for ALINEA_TARGET_OCCUPANCY in [6.0, 5.5, 5.0, 4.5, 4.0, 3.5, 3.0, 2.5, 2.0, 1.5, 1.0]:
#     for ALINEA_KR in [60, 70, 80, 90, 100, 110]:
#         for ALINEA_KP in [40, 50, 60]:
#             for ALINEA_CYCLE_TIME in [38, 75, 150]:
#                 seed_results_tt = []
#                 seed_results_sp = []
#                 seed_results_oc = []
#                 seed_results_ql = []
#                 for SUMO_RANDOM_SEED in range(1, 10+1):
                    # print("\t", "... running simulation with seed", SUMO_RANDOM_SEED)
SUMO_CMD = [SUMO_BINARY, "-c", SUMO_CONFIG_FILE, "--start", "--quit-on-end", "--time-to-teleport", "-1", "--seed", str(SUMO_RANDOM_SEED), '--no-warnings', '--no-step-log']

######## ALINEA
# Data storage for alinea
data_sensors_alinea = {}
for sensor in ALINEA_SENSORS:
    data_sensors_alinea[sensor] = {}
    data_sensors_alinea[sensor]["occupancy_l_interval"] = [[0, 0]]
data_sensors_alinea["metering_rate"] = [[0, 100.0]]
data_sensors_alinea["metering_occupancy"] = [[0, 0.0]]
data_sensors_alinea["queue_length_m"] = [[0, 0]]
previous_alinea_metering_rate = 100.0
previous_occupancy = 0

######## HIGHWAY OBSERVATION
# Determine sensors and positions
RELEVANT_DETECTORS, relevant_detectors_lines = determine_highway_sensors_from_file(SUMO_SENSOR_FILE_HIGHWAY)
sensor_to_group, group_to_position = determine_sensor_groups(relevant_detectors_lines)
# Data storage for sensors
data_sensors = {}
for sensor in RELEVANT_DETECTORS:
    data_sensors[sensor] = {}
    data_sensors[sensor]["speed_l_interval"] = [[0, MAX_SPEED]]
    data_sensors[sensor]["occupancy_l_interval"] = [[0, MAX_SPEED]]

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
traci.start(SUMO_CMD)

alinea_counter = 0
highway_observation_measure_counter = 0
for simulation_timestep in range(0, int(SIMULATION_DURATION_SEC/SIMULATION_TIME_PER_STEP)):
    # run one step
    traci.simulationStep()
    current_time = traci.simulation.getTime()
    # conduct control - alinea
    alinea_counter += 1
    if alinea_counter == ALINEA_MEASUREMENT_N_STEPS:
        alinea_counter = 0
        for sensor in ALINEA_SENSORS:
            data_sensors_alinea[sensor]["occupancy_l_interval"].append([current_time, traci.inductionloop.getLastIntervalOccupancy(sensor)])
        # determine current occupancy
        current_occupancy = np.nanmean([data_sensors_alinea[sensor]["occupancy_l_interval"][-1][1] for sensor in ALINEA_SENSORS])
        # alinea law
        alinea_metering_rate = previous_alinea_metering_rate + ALINEA_KR * (ALINEA_TARGET_OCCUPANCY - current_occupancy) - ALINEA_KP * (previous_occupancy - current_occupancy)
        alinea_metering_rate = min(max(alinea_metering_rate, ALINEA_MIN_RATE), ALINEA_MAX_RATE)
        # record
        data_sensors_alinea["metering_rate"].append([current_time, alinea_metering_rate])
        data_sensors_alinea["metering_occupancy"].append([current_time, current_occupancy])
        previous_occupancy = current_occupancy
        previous_alinea_metering_rate = alinea_metering_rate
        data_sensors_alinea["queue_length_m"].append([current_time, traci.lanearea.getLastIntervalMaxJamLengthInMeters("ramp_queue_meter")])
        # control
        update_ramp_signal_control_logic(metering_rate=alinea_metering_rate/100, cycle_duration=ALINEA_CYCLE_TIME, ramp=ALINEA_TL_ID)
        
    # conduct measurements - qlearning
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

    """            
    # conduct measurements - highway observation
    highway_observation_measure_counter += 1
    current_time = traci.simulation.getTime()
    if highway_observation_measure_counter == MEASUREMENT_N_STEPS:
        highway_observation_measure_counter = 0
        for sensor in RELEVANT_DETECTORS:
            data_sensors[sensor]["speed_l_interval"].append([current_time, traci.inductionloop.getLastIntervalMeanSpeed(sensor)])
            data_sensors[sensor]["occupancy_l_interval"].append([current_time, traci.inductionloop.getLastIntervalOccupancy(sensor)])
    """
    
    # """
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
    # """
    
# Stop Sumo
traci.close()

# calculate seed results
seed_results_tt.append(calculate_mean_travel_time_mainline())
seed_results_oc.append(np.nanmean(np.asarray(data_qlearning["occupancy_filt"])[:,1]))
seed_results_sp.append(np.nanmean(np.asarray(data_qlearning["speed_filt"])[:,1]))
seed_results_ql.append(np.nanmean(np.asarray(data_qlearning["queue"])[:,1]))

# # PRINT RESULTS
# print("PARAMETERS: ",
#   "ALINEA_TARGET_OCCUPANCY", ALINEA_TARGET_OCCUPANCY, 
#   "ALINEA_KR", ALINEA_KR, 
#   "ALINEA_KP", ALINEA_KP, 
#   "ALINEA_CYCLE_TIME", ALINEA_CYCLE_TIME,)
# print("OUTCOMES:", 
#   "Travel Time", np.mean(seed_results_tt), "[", np.std(seed_results_tt), "]",
#   "Merge Occupancy", np.mean(seed_results_oc), "[", np.std(seed_results_oc), "]",
#   "Merge Speed", np.mean(seed_results_sp), "[", np.std(seed_results_sp), "]",
#   "Queue Length", np.mean(seed_results_ql), "[", np.std(seed_results_ql), "]",)

output_numbers = {
    "Travel Time": np.mean(seed_results_tt),
    "Merge Occupancy": np.mean(seed_results_oc),
    "Merge Speed": np.mean(seed_results_sp),
    "Queue Length": np.mean(seed_results_ql),
}

result = {
    "ALINEA_TARGET_OCCUPANCY": args.ALINEA_TARGET_OCCUPANCY,
    "ALINEA_KR": args.ALINEA_KR,
    "ALINEA_KP": args.ALINEA_KP,
    "ALINEA_CYCLE_TIME": args.ALINEA_CYCLE_TIME,
    "SUMO_RANDOM_SEED": args.SUMO_RANDOM_SEED,
    "OUTCOMES": output_numbers
}

print(json.dumps(result))