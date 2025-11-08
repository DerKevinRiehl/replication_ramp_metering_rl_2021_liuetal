# #############################################################################
# Figure About Evaluation Benchmark (Queue, Occupancy, Speed over time).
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




############## FIGURE
plt.figure(figsize=(12,5))


resultsA = ["uncontrolled", "fixed_cycle", "closure"]
resultsB = ["alinea", "pialinea", "rl_agent"]

ylimits={0: [0, 42], 1: [0, 35], 2:[-10,210]}

custom_colors = ['blue', "tab:brown", 'orange', 'green', 'red']
start_time = datetime.strptime("07:50", "%H:%M")
end_time = datetime.strptime("09:00", "%H:%M")
mctr = 0
ylabels = ["Occupancy [%]", "Mean Speed [m/s]", "Queue Length [m]"]
for measure in ["ch_occupancy", "ch_velocity", "ch_queuelength_m"]:
    plt.subplot(3,2,1+mctr*2)
    for i, scenario in enumerate(results):
        if scenario in resultsA:
            measurement_data_traveltime = results[scenario]["measurement_data_rl_reward"]
            scenario_plot_data = np.asarray(measurement_data_traveltime[measure])
            times = [start_time + timedelta(seconds=sec) for sec in scenario_plot_data[:,0]]
            plt.plot(times, scenario_plot_data[:,1], label=result_fig_labels[scenario], alpha=0.7)#, color=custom_colors[i % len(custom_colors)])
    plt.legend(loc="upper right", fontsize="x-small")
    plt.ylabel(ylabels[mctr])
    plt.ylim(ylimits[mctr][0], ylimits[mctr][1])
    if mctr < 2:
        plt.gca().label_outer()  # Hide x ticks and labels for all but last subplot
    else:
        # Format x-axis ticks for bottom subplot every 10 minutes
        plt.gca().xaxis.set_major_locator(mdates.MinuteLocator(interval=10))
        plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
        plt.gca().set_xlim(start_time, end_time)  # Set limits from 07:50 to 09:00
        plt.xticks(rotation=45)
    plt.grid()
    
    plt.subplot(3,2,2+mctr*2)
    for i, scenario in enumerate(results):
        if scenario in resultsB:
            measurement_data_traveltime = results[scenario]["measurement_data_rl_reward"]
            scenario_plot_data = np.asarray(measurement_data_traveltime[measure])
            times = [start_time + timedelta(seconds=sec) for sec in scenario_plot_data[:,0]]
            plt.plot(times, scenario_plot_data[:,1], label=result_fig_labels[scenario], alpha=0.7)#, color=custom_colors[i % len(custom_colors)])
    plt.legend(loc="upper right", fontsize="x-small")
    plt.ylim(0,)
    plt.ylim(ylimits[mctr][0], ylimits[mctr][1])
    if mctr < 2:
        plt.gca().label_outer()  # Hide x ticks and labels for all but last subplot
        plt.gca().tick_params(axis='y', labelleft=True)
    else:
        # Format x-axis ticks for bottom subplot every 10 minutes
        plt.gca().xaxis.set_major_locator(mdates.MinuteLocator(interval=10))
        plt.gca().xaxis.set_major_formatter(mdates.DateFormatter('%H:%M'))
        plt.gca().set_xlim(start_time, end_time)  # Set limits from 07:50 to 09:00
        plt.xticks(rotation=45)
    plt.grid()
    
    mctr+=1
plt.tight_layout()
plt.show()

plt.savefig("../3_data_visualization/Fig_C_Evaluation_3_QueueOccSpd.pdf")