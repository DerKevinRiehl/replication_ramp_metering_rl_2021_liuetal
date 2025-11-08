# #############################################################################
# Figure About Evaluation Benchmark (Travel times over time).
# #############################################################################




############## IMPORTS
import json
import numpy as np
import matplotlib.pyplot as plt
from datetime import datetime, timedelta
import matplotlib.dates as mdates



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

def calculate_travel_time_distribution(scenario):
    measurement_data_traveltime = results[scenario]["measurement_data_traveltime"]
    vehicles_starting_time = measurement_data_traveltime["vehicles_starting_time"]
    travel_times_finished_mainline = measurement_data_traveltime["travel_times_finished_mainline"]
    # mean_travel_time = np.mean(list(travel_times_finished_mainline.values()))
    interval_minutes = 2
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
    pc25_travel_times = [np.percentile(intervals[idx], 25)/60 for idx in interval_indices]
    pc50_travel_times = [np.percentile(intervals[idx], 50)/60 for idx in interval_indices]
    pc75_travel_times = [np.percentile(intervals[idx], 75)/60 for idx in interval_indices]
    avg_travel_times = [np.mean(intervals[idx])/60 for idx in interval_indices]
    std_travel_times = [np.std(intervals[idx])/60 for idx in interval_indices]
    return interval_minutes, interval_indices, np.asarray(pc25_travel_times), np.asarray(pc50_travel_times), np.asarray(pc75_travel_times), np.asarray(avg_travel_times), np.asarray(std_travel_times)





############## FIGURE
plt.figure(figsize=(12,3))

interval_minutes, interval_indices, pc25_travel_times, pc50_travel_times, pc75_travel_times, avg_travel_times, std_travel_times = calculate_travel_time_distribution(scenario="uncontrolled")
time_labels = [datetime.strptime("07:50", "%H:%M") + timedelta(minutes=interval_minutes * idx) for idx in interval_indices]

resultsA = ["uncontrolled", "fixed_cycle", "closure"]
resultsB = ["alinea", "pialinea", "rl_agent"]
start_time = datetime.strptime("07:50", "%H:%M")
end_time = datetime.strptime("09:00", "%H:%M")

plt.subplot(1,2,1)
plt.xlabel('Starting Time')
plt.ylabel('Mean Travel Time (min)')
plt.grid(True)
plt.xticks(rotation=45, ha='right')
plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
custom_colors = ['blue', "tab:brown", 'orange', 'green', 'red']
for i, scenario in enumerate(results):
    if scenario in resultsA:
        interval_minutes, interval_indices, pc25, pc50, pc75, avg, std = calculate_travel_time_distribution(scenario)
        plt.plot(time_labels, avg, label=result_fig_labels[scenario])#, color=custom_colors[i % len(custom_colors)])
plt.legend()
plt.ylim(1.6, 5.4)
plt.gca().set_xlim(start_time, end_time)  # Set limits from 07:50 to 09:00

plt.subplot(1,2,2)
plt.xlabel('Starting Time')
plt.ylabel('Mean Travel Time (min)')
plt.grid(True)
plt.xticks(rotation=45, ha='right')
plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
custom_colors = ['blue', "tab:brown", 'orange', 'green', 'red']
for i, scenario in enumerate(results):
    if scenario in resultsB:
        interval_minutes, interval_indices, pc25, pc50, pc75, avg, std = calculate_travel_time_distribution(scenario)
        plt.plot(time_labels, avg, label=result_fig_labels[scenario])#, color=custom_colors[i % len(custom_colors)])
plt.legend()
plt.ylim(1.6, 5.4)
plt.gca().set_xlim(start_time, end_time)  # Set limits from 07:50 to 09:00

plt.tight_layout()
plt.show()

plt.savefig("../3_data_visualization/Fig_C_Evaluation_2_TravelTime.pdf")