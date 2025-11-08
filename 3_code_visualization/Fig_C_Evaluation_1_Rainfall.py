# #############################################################################
# Figure About Evaluation Benchmark (Speed over space and time).
# #############################################################################




############## IMPORTS
import json
import numpy as np
import matplotlib.pyplot as plt
import matplotlib.colors as mcolors
import matplotlib.ticker as ticker
from datetime import datetime, timedelta
from scipy.ndimage import gaussian_filter1d




# ############## CONSTANTS
measurement_parameters = {
    "reward": {
        "ma_filter_period": 150,
    },
    "travel_time": {
        "relevant_edge_start": "spawner",
    },
    "highway_observation": {
        "detector_period": 150, # s
        "default_max_speed": 22.22, # m/s
        "default_min_occupancy": 0, # %
        "observation_period": 1,
    },
}
simulation_parameters = {
    "start_time": datetime.strptime("07:50", "%H:%M"),
}




# ############## LOAD DATA
results = {
    "uncontrolled": {},
    "fixed_cycle": {},
    "alinea": {},
    "pialinea": {},
    "rl_agent": {},
    "closure": {},
}
for key in results:
    with open("../2_data_produce/demonstration_results/"+key+"/measurement_data_rl_reward.json", "r") as file:
        results[key]["measurement_data_rl_reward"] = json.load(file)
    with open("../2_data_produce/demonstration_results/"+key+"/measurement_data_highway_observation.json", "r") as file:
        results[key]["measurement_data_highway_observation"] = json.load(file)
    with open("../2_data_produce/demonstration_results/"+key+"/measurement_data_traveltime.json", "r") as file:
        results[key]["measurement_data_traveltime"] = json.load(file)
    with open("../2_data_produce/demonstration_results/"+key+"/sensor_info.json", "r") as file:
        results[key]["sensor_info"] = json.load(file)
    if key=="alinea":
        with open("../2_data_produce/demonstration_results/"+key+"/measurement_data_alinea.json", "r") as file:
            results[key]["measurement_data_alinea"] = json.load(file)       
result_fig_labels = {
    "uncontrolled": "Uncontrolled",
    "fixed_cycle": "FIXED_CYCLE",
    "alinea": "ALINEA",
    "pialinea": "PI-ALINEA",
    "rl_agent": "RL Agent",
    "closure": "Closure of On-Ramp",
}



############## METHODS
def format_func(x, pos): # Format x-axis with hh:mm labels every 10 minutes
    time = simulation_parameters["start_time"] + timedelta(seconds=x)
    return time.strftime('%H:%M')

def generate_space_time_heatmap(results, scenario, measure, def_nan_value=0, bound_low=0, bound_up=1000):
    sensor_info = results[scenario]["sensor_info"]
    data_sensors = results[scenario]["measurement_data_highway_observation"]
    # add bottom sensor row
    sensor_info["group_to_position"]["group_0"] = 0
    # calculate measurements per highway position     
    measurement = measure+"_l_interval"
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
        # Replace -1 values in the second column with default value
        sensor_data_grouped[group_id][sensor_data_grouped[group_id][:, 1] == -1, 1] = def_nan_value
    sensor_data_grouped["group_0"] = sensor_data_grouped["group_1"].copy()
    sensor_data_grouped["group_0"][:,1] = def_nan_value# measurement_parameters["highway_observation"]["default_max_speed"]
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
    heatmap_data_interp = gaussian_filter1d(heatmap_data_filtered, sigma=0.25, axis=1, mode='nearest')
    heatmap_data_interp = np.array([
        np.interp(x_new, x_old, row) for row in heatmap_data_interp
    ])
    filtered_times_interp = np.interp(
        np.arange(new_num_times), 
        np.linspace(0, new_num_times-1, len(filtered_times)), 
        filtered_times
    )
    # Value bound data
    heatmap_data_interp_bound = heatmap_data_interp.copy()
    heatmap_data_interp_bound[heatmap_data_interp_bound > bound_up] = bound_up
    heatmap_data_interp_bound[heatmap_data_interp_bound < bound_low] = bound_low

    return heatmap_data_interp_bound, sorted_positions, filtered_times_interp
    



############## FIGURE
# Create a custom colormap from blue to red through rainbow colors.
colors = ['red', 'orange', 'yellow', 'green', 'blue', 'darkblue']
cmap = mcolors.LinearSegmentedColormap.from_list('custom_rainbow', colors)

plt.figure(figsize=(12,12))

fig_counter = 1
for scenario in results:
    plt.subplot(6,2,fig_counter)
    plt.xlabel('Time [hh:mm]')
    plt.ylabel('Distance [m]')
    plt.title(result_fig_labels[scenario], fontweight="bold")
    heatmap_data_filtered, sorted_positions, filtered_times = generate_space_time_heatmap(results, 
                                                                                          scenario=scenario, 
                                                                                          measure="speed",
                                                                                          def_nan_value=measurement_parameters["highway_observation"]["default_max_speed"], 
                                                                                          bound_low=0, 
                                                                                          bound_up=measurement_parameters["highway_observation"]["default_max_speed"])
    im = plt.imshow(heatmap_data_filtered, aspect='auto', 
                extent=[filtered_times[0], filtered_times[-1], sorted_positions[0], sorted_positions[-1]],
                origin='lower', cmap=cmap, vmin=12, vmax=21)
    plt.colorbar(im, label='Speed [m/s]')
    plt.gca().xaxis.set_major_locator(ticker.MultipleLocator(600))  # 600 seconds = 10 minutes
    plt.gca().xaxis.set_major_formatter(ticker.FuncFormatter(format_func))
    plt.xlim(filtered_times[0], filtered_times[-1])
    plt.ylim(0,4000)
    fig_counter += 2

fig_counter = 1
for scenario in results:
    plt.subplot(6,2,fig_counter+1)
    plt.xlabel('Time [hh:mm]')
    plt.ylabel('Distance [m]')
    plt.title(result_fig_labels[scenario], fontweight="bold")
    heatmap_data_filtered, sorted_positions, filtered_times = generate_space_time_heatmap(results, 
                                                                                          scenario=scenario, 
                                                                                          measure="occupancy",
                                                                                          def_nan_value=measurement_parameters["highway_observation"]["default_min_occupancy"], 
                                                                                          bound_low=measurement_parameters["highway_observation"]["default_min_occupancy"], 
                                                                                          bound_up=10)
    im = plt.imshow(heatmap_data_filtered, aspect='auto', 
                extent=[filtered_times[0], filtered_times[-1], sorted_positions[0], sorted_positions[-1]],
                origin='lower', cmap=cmap, vmin=0, vmax=10)
    plt.colorbar(im, label='Occupancy [%]')
    plt.gca().xaxis.set_major_locator(ticker.MultipleLocator(600))  # 600 seconds = 10 minutes
    plt.gca().xaxis.set_major_formatter(ticker.FuncFormatter(format_func))
    plt.xlim(filtered_times[0], filtered_times[-1])
    plt.ylim(0,4000)
    fig_counter += 2
    
plt.tight_layout()
plt.show()

plt.savefig("../3_data_visualization/Fig_C_Evaluation_1_Rainfall.pdf")