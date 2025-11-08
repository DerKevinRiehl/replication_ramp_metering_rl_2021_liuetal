# #############################################################################
# Simulation with RL Agent controlling and learning as proposed in paper.
# #############################################################################




############## IMPORTS
import traci
import pickle
import json
from datetime import datetime
import torch
from simulation_tools import setup_variables_rl_reward_measurements, setup_variables_traveltime_measurements, setup_variables_highway_observation
from simulation_tools import measurement_traveltime, measurement_highway_observation, measurement_rl_reward, _update_ramp_signal_control_logic_RL
from simulation_tools_torch import generate_empty_state_series, load_network_for_inference_best, load_network_for_inference_checkpoint, observe_state, generate_RL_decision_epsilon
# Ignore warnings
import warnings
warnings.filterwarnings("ignore")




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
SUMO_BINARY = "C:/Users/kriehl/AppData/Local/sumo-1.19.0/bin/sumo-gui.exe" # sumo.exe without GUI but faster # sumoBinary = "C:/Program Files (x86)/Eclipse/Sumo/bin/sumo-gui.exe"
SUMO_CMD = [SUMO_BINARY, "-c", simulation_parameters["sumo_config_file"], "--start", "--quit-on-end", "--time-to-teleport", "-1", "--seed", str(simulation_parameters["sumo_random_seed"]), '--no-warnings', '--no-step-log']
    # RL CONTROL
rl_parameters = {
    # "network_path_pth": "../2_data_produce/rl_training_bench_20251026/qnetwork_checkpoint_lastbest.pth",
    # "network_path_pth": "../2_data_produce/rl_training_bench_20251026/checkpoints/training_checkpoint_0000410.pth",
    "network_path_pth": "../2_data_produce/rl_training_bench/checkpoints/training_checkpoint_0000400.pth",
    "control_cycle": 4, # s
    "control_steps": 8, # int(RL_CONTROL_TIME / simulation_parameters["time_step"])
    "state": {
        "res_a": 1,
        "res_b": 3,
        "res_c": 4,
        "res_d": 512,
    },
    "camera_sensing": {
        "PIX_GREEN": 3,
        "PIX_RED": 2,
        "PIX_CAR": 1,
        "PIX_NO_CAR": 0,
        "PIX_HIGHWAY_LENGTH": 4000,
        "PIX_IM_RES_Y": 512,
        "edges_y_offset": {
            "spawner": 0,
            "main_line_1": 2551.27,
            "merging_area": 2551.27+1007.55,
            "main_line_2": 2551.27+1007.55+150,
            "on_ramp": 2551.27+1007.55-385.59,
        }
    },
    "learning_parameter": {
        "EPSILON": 0.0, # we want deterministic decisions from network, no deviation, for training this was used: 0.1
    }    
}




############## MAIN

torch.manual_seed(42)
######## setup variables
state_series = generate_empty_state_series(rl_parameters)
measurement_data_highway_observation, sensor_info = setup_variables_highway_observation(simulation_parameters)
measurement_data_rl_reward = setup_variables_rl_reward_measurements()
measurement_data_traveltime = setup_variables_traveltime_measurements()
# rl_agent_neural_network = load_network_for_inference_best(rl_parameters["network_path_pth"])
rl_agent_neural_network = load_network_for_inference_checkpoint(rl_parameters["network_path_pth"])

######## Simulation
# Start Sumo
traci.start(SUMO_CMD)
# Simulation Loop
rl_counter = 0
for simulation_timestep in range(0, int(simulation_parameters["duration_sec"]/simulation_parameters["time_step"])):
    # run one step
    traci.simulationStep()
    current_time = traci.simulation.getTime()
    # conduct measurements
    measurement_data_rl_reward = measurement_rl_reward(measurement_data_rl_reward, simulation_parameters, current_time)
    measurement_data_highway_observation = measurement_highway_observation(current_time, measurement_data_highway_observation, sensor_info)
    measurement_data_traveltime = measurement_traveltime(measurement_data_traveltime, current_time)
    # conduct RL control
    rl_counter += 1
    if rl_counter == rl_parameters["control_steps"]:
        rl_counter = 0
        state, state_series = observe_state(state_series, rl_parameters)
        action = generate_RL_decision_epsilon(state, rl_agent_neural_network, rl_parameters)
        _update_ramp_signal_control_logic_RL(action)
# Stop Sumo
traci.close()




# ######## STORE RESULTS
with open("../2_data_produce/demonstration_results/rl_agent/measurement_data_rl_reward.json", "w") as file:
    json.dump(measurement_data_rl_reward, file, indent=4)
with open("../2_data_produce/demonstration_results/rl_agent/measurement_data_highway_observation.json", "w") as file:
    json.dump(measurement_data_highway_observation, file, indent=4)
with open("../2_data_produce/demonstration_results/rl_agent/measurement_data_traveltime.json", "w") as file:
    json.dump(measurement_data_traveltime, file, indent=4)
with open("../2_data_produce/demonstration_results/rl_agent/sensor_info.json", "w") as file:
    json.dump(sensor_info, file, indent=4)  
    
data_to_pickle = {
    "measurement_data_rl_reward": measurement_data_rl_reward,
    "simulation_parameters": simulation_parameters,
    "measurement_data_traveltime": measurement_data_traveltime,
    "measurement_data_highway_observation": measurement_data_highway_observation,
    "sensor_info": sensor_info,
}
with open("_demo_simulation_rl_viz_data.pkl", "wb") as f:
    pickle.dump(data_to_pickle, f)


######## DISPLAY - DOESNT WORK BECAUSE OF COMPATIBILITY ISSUES OF NUMPY, MATPLOTLIB, AND TORCH
# display_rl_reward_data(measurement_data_rl_reward, simulation_parameters)
# mean_travel_time = display_travel_time_mainline(measurement_data_traveltime)
# display_highway_observation_occupancy(measurement_data_highway_observation, sensor_info, simulation_parameters)
# display_highway_observation_speed(measurement_data_highway_observation, sensor_info, simulation_parameters)
