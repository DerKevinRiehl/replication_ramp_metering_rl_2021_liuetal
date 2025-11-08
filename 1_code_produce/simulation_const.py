# #############################################################################
# Set of constants for simulations.
# #############################################################################


    # CONTROL
control_parameters = {
    "merging_area_sensors": ["e1_15", "e1_16", "e1_17"],
    "metering_light_id": "2970177507",
}

    # MEASUREMENT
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

