# #############################################################################
# Simulation with RL Agent controlling and learning as proposed in paper.
# #############################################################################




############## IMPORTS
import pickle
from simulation_tools import display_rl_reward_data, display_travel_time_mainline, display_highway_observation_occupancy, display_highway_observation_speed
# Ignore warnings
import warnings
warnings.filterwarnings("ignore")




######## STORE RESULTS
with open("_demo_simulation_rl_viz_data.pkl", "rb") as f:
    loaded_data = pickle.load(f)

measurement_data_rl_reward = loaded_data["measurement_data_rl_reward"]
simulation_parameters = loaded_data["simulation_parameters"]
measurement_data_traveltime = loaded_data["measurement_data_traveltime"]
measurement_data_highway_observation = loaded_data["measurement_data_highway_observation"]
sensor_info = loaded_data["sensor_info"]

# ######## DISPLAY - DOESNT WORK BECAUSE OF COMPATIBILITY ISSUES OF NUMPY, MATPLOTLIB, AND TORCH
display_rl_reward_data(measurement_data_rl_reward, simulation_parameters)
mean_travel_time = display_travel_time_mainline(measurement_data_traveltime)
display_highway_observation_occupancy(measurement_data_highway_observation, sensor_info, simulation_parameters)
display_highway_observation_speed(measurement_data_highway_observation, sensor_info, simulation_parameters)
