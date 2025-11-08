# #############################################################################
# Summary Statistics (Across Whole Highway).
# #############################################################################




############## IMPORTS
import json
import numpy as np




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

scenario = "uncontrolled"
seed = "1"

for scenario in results:
    with open("../2_data_produce/demonstration_results/"+scenario+"/seed"+seed+"/measurement_data_highway_observation.json", 'r', encoding='utf-8') as file:
        data_dict = json.load(file)
    for measure in ["speed_l_interval", "occupancy_l_interval"]:
        sensor_vals = []
        for sensor in data_dict["sensors"]:
            vals = np.asarray(data_dict["sensors"][sensor][measure])[:,1]
            vals[vals == -1] = np.nan
            sensor_vals.append(np.nanmean(vals))
        results[scenario][measure] = {
            "mean": np.mean(sensor_vals),
            "std": np.std(sensor_vals)
        }




############## TABLE

cols = ['occupancy_l_interval', 'speed_l_interval', ]
header = "| Scenario | " + " | ".join(cols) + " |"
separator = "|" + " --- |" * (len(cols) + 1)
with open("../2_data_produce/demonstration_results/benchmark_table_markdown_2.txt", "w") as f:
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