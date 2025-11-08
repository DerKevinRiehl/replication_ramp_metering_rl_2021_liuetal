# #############################################################################
# Script that calls the simulation many times in parallel for different parameter combinations.
# #############################################################################




############## IMPORTS
import subprocess
import json
from concurrent.futures import ThreadPoolExecutor, as_completed
from itertools import product
import os
import platform
from tqdm import tqdm
import pandas as pd




############## PARAMETERS
    # Define parameter grids
TARGET_OCCUPANCY = [25.0, 24.0, 23.0, 22.0, 21.0, 20.0, 19.0, 18.0, 17.0, 16.0, 15.0, 14.0, 13.0, 12.0, 11.0, 10.0, 9.0, 8.0, 7.0, 6.0, 5.0, 4.5, 4.0, 3.5, 3.0, 2.5, 2.0, 1.5, 1.0, 0.5]
KR = [50, 60, 70, 80, 90, 100, 110, 120, 130, 140]
KP = [30, 40, 50, 60, 70, 80, 90, 100]
RANDOM_SEED = range(1, 11)
    # Worker script filename
WORKER_SCRIPT = "_GridSearch_Simulation_PIALINEA.py"
MAX_WORKERS = 20
    # Logfile
OUTPUT_FILE = "../2_data_produce/gridsearch_pialinea/results_temp.txt"
FINAL_FILE = "../2_data_produce/gridsearch_pialinea/results_complete.xlsx"




############## METHODS
def run_worker(params):
    # Construct command line arguments
    python_cmd = "python" if platform.system() == "Windows" else "python3"
    cmd = [
        python_cmd, WORKER_SCRIPT,
        "--PIALINEA_TARGET_OCCUPANCY", str(params[0]),
        "--PIALINEA_KR", str(params[1]),
        "--PIALINEA_KP", str(params[2]),
        "--SUMO_RANDOM_SEED", str(params[3])
    ]

    # Run subprocess, capture output
    result = subprocess.run(cmd, capture_output=True, text=True)
    if result.returncode == 0:
        try:
            output_json = json.loads(result.stdout)
            return output_json
        except json.JSONDecodeError:
            print(f"Failed to parse output: {result.stdout}")
    else:
        print(f"Error in subprocess with params {params}: {result.stderr}")
    return None

def read_done_params(filepath):
    done_params = set()
    if not os.path.exists(filepath):
        return done_params
    with open(filepath, "r", encoding="utf-8") as f:
        for line in f:
            try:
                data = json.loads(line)
                # Extract the tuple of parameters in same order as used in run_worker
                param_tuple = (
                    data.get("PIALINEA_TARGET_OCCUPANCY"),
                    data.get("PIALINEA_KR"),
                    data.get("PIALINEA_KP"),
                    data.get("SUMO_RANDOM_SEED")
                )
                # Store as tuple for easy comparison
                done_params.add(param_tuple)
            except json.JSONDecodeError:
                # Skip malformed lines
                pass
    return done_params




############## MAIN
    # Create all parameter combinations
all_params = list(product(TARGET_OCCUPANCY, KR, KP, RANDOM_SEED))
    # Read already done parameter combinations
done_params = read_done_params(OUTPUT_FILE)
    # Filter only params not yet done
all_params = [p for p in all_params if p not in done_params]
    # Run with max 10 threads in parallel
results = []
with ThreadPoolExecutor(max_workers=MAX_WORKERS) as executor:
    futures = [executor.submit(run_worker, params) for params in all_params]
    with tqdm(total=len(all_params), desc="Grid Search Progress") as pbar:
        for future in as_completed(futures):
            res = future.result()
            if res is not None:
                results.append(res)
                # Write JSON as single line with no line breaks
                json_line = json.dumps(res, separators=(',', ':'))
                with open(OUTPUT_FILE, "a", encoding="utf-8") as f:
                    f.write(json_line + "\n")  # Append newline after each JSON object
            pbar.update(1)




############## PRODUCE FINAL RESULTS EXCEL
records = []
with open(OUTPUT_FILE, "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        data = json.loads(line)
        outcomes = data.pop("OUTCOMES", {})
        flat_record = {**data, **outcomes}
        records.append(flat_record)
df = pd.DataFrame(records)
df.to_excel(FINAL_FILE, index=False)
