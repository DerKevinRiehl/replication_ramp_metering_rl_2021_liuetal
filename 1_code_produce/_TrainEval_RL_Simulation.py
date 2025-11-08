# #############################################################################
# Simulation with RL Agent controlling and learning as proposed in paper.
# #############################################################################




############## IMPORTS
import argparse
import json
import traci
from datetime import datetime
import torch
from simulation_tools import setup_variables_rl_reward_measurements
from simulation_tools import setup_variables_traveltime_measurements
from simulation_tools import measurement_rl_reward, measurement_traveltime
from simulation_tools import _update_ramp_signal_control_logic_RL
from simulation_tools_torch import determine_episode_statistics, calculate_rewards_rl, load_network_for_inference_checkpoint, generate_empty_state_series, observe_state, generate_RL_decision_epsilon, load_network_for_inference_best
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
SUMO_BINARY = "C:/Users/kriehl/AppData/Local/sumo-1.19.0/bin/sumo.exe" # sumo.exe without GUI but faster # sumoBinary = "C:/Program Files (x86)/Eclipse/Sumo/bin/sumo-gui.exe"
    # RL CONTROL
rl_parameters = {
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
        "MU": 0.5,
        "OMEGA": -0.1,
        "GAMMA": 0.99,
    }    
}




############## RETRIEVE RUN ARGUMENTS
parser = argparse.ArgumentParser()
parser.add_argument('--IS_CHECKPOINT', type=bool, required=True)
parser.add_argument('--QNETWORK_CHECKPOINT_PT', type=str, required=True)
parser.add_argument('--SUMO_RANDOM_SEED', type=int, required=True)
args = parser.parse_args()
    # overwrite sumo command
SUMO_CMD = [SUMO_BINARY, "-c", simulation_parameters["sumo_config_file"], "--start", "--quit-on-end", "--time-to-teleport", "-1", 
            "--seed", str(args.SUMO_RANDOM_SEED), '--no-warnings', '--no-step-log']
rl_parameters["network_path_pth"] = args.QNETWORK_CHECKPOINT_PT




############## MAIN
torch.manual_seed(42)
    # setup variables
state_series = generate_empty_state_series(rl_parameters)
measurement_data_rl_reward = setup_variables_rl_reward_measurements()
measurement_data_traveltime = setup_variables_traveltime_measurements()
if args.IS_CHECKPOINT:
    rl_agent_neural_network = load_network_for_inference_checkpoint(rl_parameters["network_path_pth"])
else:
    rl_agent_neural_network = load_network_for_inference_best(rl_parameters["network_path_pth"])

    # Simulation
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




######## RETURN RESULTS
rl_entities = {
    "episode_rewards_list": calculate_rewards_rl(rl_parameters, measurement_data_rl_reward)
}
episode_stats = determine_episode_statistics(rl_parameters, rl_entities, measurement_data_rl_reward, measurement_data_traveltime)
result = {
    "QNETWORK_CHECKPOINT_PT": args.QNETWORK_CHECKPOINT_PT,
    "SUMO_RANDOM_SEED": args.SUMO_RANDOM_SEED,
    "OUTCOMES": episode_stats
}
print(json.dumps(result))