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
GREEN_SHARE = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9]
CYCLE_TIME = [2,4,6,8,10,12,14,16,18,20,25,30,45,60]
RANDOM_SEED = range(1, 11)
    # Worker script filename
WORKER_SCRIPT = "_GridSearch_Simulation_FIXED_CYCLE.py"
MAX_WORKERS = 10
    # Logfile
OUTPUT_FILE = "../2_data_produce/gridsearch_fixed_cycle/results_temp.txt"
FINAL_FILE = "../2_data_produce/gridsearch_fixed_cycle/results_complete.xlsx"




############## METHODS
def run_worker(params):
    # Construct command line arguments
    python_cmd = "python" if platform.system() == "Windows" else "python3"
    cmd = [
        python_cmd, WORKER_SCRIPT,
        "--GREEN_SHARE", str(params[0]),
        "--CYCLE_TIME", str(params[1]),
        "--SUMO_RANDOM_SEED", str(params[2])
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
                    data.get("GREEN_SHARE"),
                    data.get("CYCLE_TIME"),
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
all_params = list(product(GREEN_SHARE, CYCLE_TIME, RANDOM_SEED))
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
