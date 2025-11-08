# #############################################################################
# Summary Statistics (For Merging Area).
# #############################################################################




############## IMPORTS
import json
import numpy as np



# ############## CONSTANTS
RL_REWARD_MU = 0.5
RL_REWARD_OM = -0.1


# ############## LOAD DATA
results = {
    "uncontrolled": {},
    "fixed_cycle": {},
    "alinea": {},
    "pialinea": {},
    "rl_agent": {},
    "closure": {},
}
seeds = ["1", "2", "3", "4", "5", "6", "7", "8", "9", "10"]


for scenario in results:
    seed_results = []
    for seed in seeds:
        with open("../2_data_produce/demonstration_results/"+scenario+"/seed"+seed+"/measurement_data_traveltime.json", 'r', encoding='utf-8') as file:
            data_dict = json.load(file)
        mean_travel_time = np.mean(list(data_dict["travel_times_finished_mainline"].values()))
        seed_results.append(mean_travel_time)
    results[scenario]["travel_time"] = {
        "mean": np.mean(seed_results),
        "std": np.std(seed_results),
        "vals": seed_results
    }

for measure in ["ch_queuelength_m", "ch_occupancy", "ch_velocity"]:
    for scenario in results:
        seed_results = []
        results[scenario][measure] = {}
        for seed in seeds:
            with open("../2_data_produce/demonstration_results/"+scenario+"/seed"+seed+"/measurement_data_rl_reward.json", 'r', encoding='utf-8') as file:
                data_dict = json.load(file)
            val = np.mean(np.asarray(data_dict[measure])[:,1])
            seed_results.append(val)
        results[scenario][measure]["mean"] = np.mean(seed_results)
        results[scenario][measure]["std"] = np.std(seed_results)
        results[scenario][measure]["vals"] = seed_results

for scenario in results:
    queue_vals = results[scenario]["ch_queuelength_m"]["vals"]
    speed_vals = results[scenario]["ch_velocity"]["vals"]
    reward = RL_REWARD_MU*np.asarray(speed_vals) + RL_REWARD_OM*np.asarray(queue_vals)
    results[scenario]["frame_reward"] = {
        "mean": np.mean(reward),
        "std": np.std(reward),
        "vals": reward
    }

for scenario in results:
    seed_results = []
    frame_res = []
    for seed in seeds:
        with open("../2_data_produce/demonstration_results/"+scenario+"/seed"+seed+"/measurement_data_rl_reward.json", 'r', encoding='utf-8') as file:
            data_dict = json.load(file)
        queue_length_lst = np.asarray(data_dict["ch_queuelength_m"])[:, 1]
        velocities_lst = np.asarray(data_dict["ch_velocity"])[:, 1]
        rewards_lst = RL_REWARD_MU*velocities_lst + RL_REWARD_OM*queue_length_lst
        
        episode_reward = np.sum(rewards_lst)
        frame_rewards = rewards_lst
        seed_results.append(episode_reward)
        frame_res += list(frame_rewards)
    results[scenario]["episode_reward"] = {
        "mean": np.mean(seed_results),
        "std": np.std(seed_results),
        "vals": seed_results
    }
    results[scenario]["frame_reward"] = {
        "mean": np.mean(frame_res),
        "std": np.std(frame_res),
        "vals": frame_res
    }


############## TABLE

cols = ['ch_occupancy', 'ch_velocity', 'ch_queuelength_m', 'frame_reward', 'episode_reward', 'travel_time']
header = "| Scenario | " + " | ".join(cols) + " |"
separator = "|" + " --- |" * (len(cols) + 1)
with open("../2_data_produce/demonstration_results/benchmark_table_markdown.txt", "w") as f:
    print(header)
    print(separator)
    print(header, file=f)
    print(separator, file=f)
    for scenario in results:
        row_values = []
        for col in cols:
            mean_val = results[scenario][col]["mean"]
            std_val = results[scenario][col]["std"]
            row_values.append(f"{mean_val:.2f} ± ({std_val:.2f})")
        line = f"| {scenario} | " + " | ".join(row_values) + " |"
        print(line)
        print(line, file=f)