# #############################################################################
# Simulation_example_create_speed_heatmap
#   - how to create speed heatmap on the case study network
# #############################################################################




############## PARAMETERS (PLEASE UPDATE ACCORDING TO YOU)
SUMO_BINARY = "C:/Users/kriehl/AppData/Local/sumo-1.19.0/bin/sumo-gui.exe" # sumo.exe without GUI but faster
# sumoBinary = "C:/Program Files (x86)/Eclipse/Sumo/bin/sumo-gui.exe"
SUMO_CONFIG_FILE = "Configuration.sumocfg" 
SUMO_SENSOR_FILE_HIGHWAY = "Sensors_highway.add.xml"
SUMO_RANDOM_SEED = 2
SUMO_CMD = [SUMO_BINARY, "-c", SUMO_CONFIG_FILE, "--start", "--quit-on-end", "--time-to-teleport", "-1", "--seed", str(SUMO_RANDOM_SEED)]

SIMULATION_DURATION_SEC = 4200 # 3h
SIMULATION_TIME_PER_STEP = 0.5 # s/step 

DETECTOR_PERIOD = 150 # s
MAX_SPEED = 22.22
MEASUREMENT_N_STEPS = 1




############## IMPORTS
import os
import sys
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
from matplotlib.colors import BoundaryNorm
from matplotlib.colors import ListedColormap, BoundaryNorm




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




############## MAIN

# Determine sensors and positions
RELEVANT_DETECTORS, relevant_detectors_lines = determine_highway_sensors_from_file(SUMO_SENSOR_FILE_HIGHWAY)
sensor_to_group, group_to_position = determine_sensor_groups(relevant_detectors_lines)

# Data storage for sensors
data_sensors = {}
for sensor in RELEVANT_DETECTORS:
    data_sensors[sensor] = {}
    data_sensors[sensor]["speed_l_interval"] = [[0, MAX_SPEED]]
    
# Start Sumo
traci.start(SUMO_CMD)

measure_counter = 0
for simulation_timestep in range(0, int(SIMULATION_DURATION_SEC/SIMULATION_TIME_PER_STEP)):
    # run one step
    traci.simulationStep()
    # conduct measurements
    measure_counter += 1
    current_time = traci.simulation.getTime()
    if measure_counter == MEASUREMENT_N_STEPS:
        measure_counter = 0
        for sensor in RELEVANT_DETECTORS:
            data_sensors[sensor]["speed_l_interval"].append([current_time, traci.inductionloop.getLastIntervalMeanSpeed(sensor)])

# Stop Sumo
traci.close()




############## DISPLAY SENSOR DATA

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
start_time = datetime.strptime("07:50", "%H:%M")
time_datetimes = [start_time + timedelta(seconds=t) for t in times]
    # Filter data to include only times between 08:00 and 09:00
start_plot = datetime.strptime("08:00", "%H:%M")
end_plot = datetime.strptime("09:00", "%H:%M")
time_mask = [(t >= start_plot) and (t <= end_plot) for t in time_datetimes]
filtered_times = np.array(times)[time_mask]
filtered_time_datetimes = np.array(time_datetimes)[time_mask]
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
filtered_time_datetimes_interp = [start_time + timedelta(seconds=t) for t in filtered_times_interp]
heatmap_data_interp_bound = heatmap_data_interp.copy()
heatmap_data_interp_bound[heatmap_data_interp_bound > 21] = 21.0
heatmap_data_interp_bound[heatmap_data_interp_bound < 12] = 12.0

# plotting heatmap
plt.figure(figsize=(9, 8))
def format_func(x, pos): # Format x-axis with hh:mm labels every 10 minutes
    time = start_time + timedelta(seconds=x)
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

plt.tight_layout()
plt.show()
