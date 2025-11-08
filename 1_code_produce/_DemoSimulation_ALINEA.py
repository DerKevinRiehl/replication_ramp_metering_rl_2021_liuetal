# #############################################################################
# Simulation with ALINEA and various measurements necessary to reproduce paper.
# #############################################################################




############## IMPORTS
import traci
import json
from datetime import datetime
from simulation_tools import setup_variables_alinea, setup_variables_highway_observation, setup_variables_rl_reward_measurements, setup_variables_traveltime_measurements
from simulation_tools import display_rl_reward_data, display_travel_time_mainline, display_alinea_control_statistics, display_highway_observation_occupancy, display_highway_observation_speed
from simulation_tools import control_alinea, measurement_rl_reward, measurement_highway_observation, measurement_traveltime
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
SUMO_BINARY = "C:/Users/kriehl/AppData/Local/sumo-1.19.0/bin/sumo-gui.exe" # sumo.exe without GUI but faster # sumoBinary = "C:/Program Files (x86)/Eclipse/Sumo/bin/sumo-gui.exe"
SUMO_CMD = [SUMO_BINARY, "-c", simulation_parameters["sumo_config_file"], "--start", "--quit-on-end", "--time-to-teleport", "-1", "--seed", str(simulation_parameters["sumo_random_seed"])]
        # ALINEA 
alinea_parameters = {
    "target_occupancy": 2.5,
    "K_R" : 70,
    "K_P": 40,
    "cycle_time": 75,
    "measurement_period": int(75/0.5), #int(ALINEA_CYCLE_TIME / SIMULATION_TIME_PER_STEP)
    "min_rate": 5,
    "max_rate": 100, 
}

    


############## MAIN

######## SETUP VARIABLES
measurement_data_alinea = setup_variables_alinea()
measurement_data_highway_observation, sensor_info = setup_variables_highway_observation(simulation_parameters)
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
    measurement_data_highway_observation = measurement_highway_observation(current_time, measurement_data_highway_observation, sensor_info)
    measurement_data_traveltime = measurement_traveltime(measurement_data_traveltime, current_time)
# Stop Sumo
traci.close()

######## STORE RESULTS
with open("../2_data_produce/demonstration_results/alinea/measurement_data_rl_reward.json", "w") as file:
    json.dump(measurement_data_rl_reward, file, indent=4)
with open("../2_data_produce/demonstration_results/alinea/measurement_data_highway_observation.json", "w") as file:
    json.dump(measurement_data_highway_observation, file, indent=4)
with open("../2_data_produce/demonstration_results/alinea/measurement_data_traveltime.json", "w") as file:
    json.dump(measurement_data_traveltime, file, indent=4)
with open("../2_data_produce/demonstration_results/alinea/measurement_data_alinea.json", "w") as file:
    json.dump(measurement_data_alinea, file, indent=4)
with open("../2_data_produce/demonstration_results/alinea/sensor_info.json", "w") as file:
    json.dump(sensor_info, file, indent=4)  
        
######## DISPLAY
display_rl_reward_data(measurement_data_rl_reward, simulation_parameters)
mean_travel_time = display_travel_time_mainline(measurement_data_traveltime)
display_alinea_control_statistics(measurement_data_alinea, alinea_parameters, simulation_parameters)
display_highway_observation_occupancy(measurement_data_highway_observation, sensor_info, simulation_parameters)
display_highway_observation_speed(measurement_data_highway_observation, sensor_info, simulation_parameters)
