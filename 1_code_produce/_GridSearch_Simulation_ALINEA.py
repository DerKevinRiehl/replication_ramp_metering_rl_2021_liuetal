# #############################################################################
# Simulation with ALINEA for GridSearch, uses run arguments, returns results.
# #############################################################################




############## IMPORTS
import argparse
import traci
import json
from datetime import datetime
import numpy as np
from simulation_tools import setup_variables_alinea, setup_variables_rl_reward_measurements, setup_variables_traveltime_measurements
from simulation_tools import control_alinea, measurement_rl_reward, measurement_traveltime
# ignore warnings
import warnings
warnings.filterwarnings('ignore')




############## PARAMETERS (PLEASE UPDATE ACCORDING TO YOU)
    # SIMULATION
simulation_parameters = {
    "sumo_config_file": "../1_data_source/sumo_model/Configuration.sumocfg",
    "sensor_file_highway": "../1_data_source/sumo_model/Sensors_highway.add.xml",
    "duration_sec": 4200, # =3h
    "time_step": 0.5, #s/step
    "start_time": datetime.strptime("07:50", "%H:%M"),
    "sumo_random_seed": 2
}
    # SUMO
SUMO_BINARY = "C:/Users/kriehl/AppData/Local/sumo-1.19.0/bin/sumo.exe" # sumo.exe without GUI but faster # sumoBinary = "C:/Program Files (x86)/Eclipse/Sumo/bin/sumo-gui.exe"
        # ALINEA 
alinea_parameters = {
    "target_occupancy": 1.0,
    "K_R" : 110,
    "K_P": 50,
    "cycle_time": 75,
    "measurement_period": int(75/0.5), #int(ALINEA_CYCLE_TIME / SIMULATION_TIME_PER_STEP)
    "min_rate": 5,
    "max_rate": 100, 
}

    


############## RETRIEVE RUN ARGUMENTS
parser = argparse.ArgumentParser()
parser.add_argument('--ALINEA_TARGET_OCCUPANCY', type=float, required=True)
parser.add_argument('--ALINEA_KR', type=int, required=True)
parser.add_argument('--ALINEA_KP', type=int, required=True)
parser.add_argument('--ALINEA_CYCLE_TIME', type=int, required=True)
parser.add_argument('--SUMO_RANDOM_SEED', type=int, required=True)
args = parser.parse_args()
    # overwrite sumo command
SUMO_CMD = [SUMO_BINARY, "-c", simulation_parameters["sumo_config_file"], "--start", "--quit-on-end", "--time-to-teleport", "-1", 
            "--seed", str(args.SUMO_RANDOM_SEED), '--no-warnings', '--no-step-log']
    # overwrite ALINEA parameters
alinea_parameters["target_occupancy"] = args.ALINEA_TARGET_OCCUPANCY
alinea_parameters["K_R"] = args.ALINEA_KR
alinea_parameters["K_P"] = args.ALINEA_KP
alinea_parameters["cycle_time"] = args.ALINEA_CYCLE_TIME




############## MAIN

######## SETUP VARIABLES
measurement_data_alinea = setup_variables_alinea()
measurement_data_rl_reward = setup_variables_rl_reward_measurements()
measurement_data_traveltime = setup_variables_traveltime_measurements()

######## SIMULATION
# Start Sumo
traci.start(SUMO_CMD)
# Simulation Loop
for simulation_timestep in range(0, int(simulation_parameters["duration_sec"]/simulation_parameters["time_step"])):
    # run one step
    traci.simulationStep()
    current_time = traci.simulation.getTime()
    # conduct control - alinea
    measurement_data_alinea = control_alinea(alinea_parameters, measurement_data_alinea, current_time)
    # conduct measurements
    measurement_data_rl_reward = measurement_rl_reward(measurement_data_rl_reward, simulation_parameters, current_time)
    measurement_data_traveltime = measurement_traveltime(measurement_data_traveltime, current_time)
# Stop Sumo
traci.close()




######## RETURN RESULTS
occupancies = np.asarray(measurement_data_rl_reward["ch_occupancy"])[:,1]
velocities = np.asarray(measurement_data_rl_reward["ch_velocity"])[:,1]
queue_lengths = np.asarray(measurement_data_rl_reward["ch_queuelength_m"])[:,1]
frame_rewards = (0.5) * velocities + (-0.1) * queue_lengths
episode_reward = np.sum(frame_rewards)
output_numbers = {
    "Travel Time": np.mean(list(measurement_data_traveltime["travel_times_finished_mainline"].values())),
    "Merge Occupancy": np.mean(occupancies),
    "Merge Speed": np.mean(velocities),
    "Queue Length": np.mean(queue_lengths),
    "Episode Reward": episode_reward,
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