# #############################################################################
# Generating optimal parameters for Benchmark Controller.
# #############################################################################




############## IMPORTS
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt




############## METHODS

def get_norm_goal(df_data):
    df_data["min_cleared_episode_reward"] = df_data["Episode Reward"] - df_data["Episode Reward"].min()
    df_data["normed_episode_reward"] = df_data["min_cleared_episode_reward"] / df_data["min_cleared_episode_reward"].max()
    df_data["min_cleared_travel_time"] = df_data["Travel Time"] - df_data["Travel Time"].min()
    df_data["normed_travel_time"] = 1- (df_data["min_cleared_travel_time"] / df_data["min_cleared_travel_time"].max())
    df_data["normed_goal"] = df_data["normed_episode_reward"] + df_data["normed_travel_time"]
    return df_data

def get_optimal_values(df_data, optim_goal, parameters, omax=True):
    performances = ["Episode Reward", "Travel Time", "Merge Occupancy", "Merge Speed", "Queue Length"]
    if omax:
        optimal_row = df_data.loc[df_data[optim_goal].idxmax()]    
    else:
        optimal_row = df_data.loc[df_data[optim_goal].idxmin()]    
    return {
        "goal": optim_goal,
        "parameters": optimal_row[[*parameters]].to_dict(),
        "performances": optimal_row[[*performances]].to_dict(),
    }




############## LOAD DATA
df_fixed_cycle = pd.read_excel("../2_data_produce/gridsearch_fixed_cycle/results_complete.xlsx")
df_fixed_cycle = df_fixed_cycle.groupby(['GREEN_SHARE', 'CYCLE_TIME']).mean().reset_index()

df_alinea = pd.read_excel("../2_data_produce/gridsearch_alinea/results_complete.xlsx")
df_alinea = df_alinea.groupby(['ALINEA_TARGET_OCCUPANCY', 'ALINEA_KR', 'ALINEA_KP', 'ALINEA_CYCLE_TIME']).mean().reset_index()

df_pialinea = pd.read_excel("../2_data_produce/gridsearch_pialinea/results_complete.xlsx")
df_pialinea = df_pialinea.groupby(['PIALINEA_TARGET_OCCUPANCY', 'PIALINEA_KR', 'PIALINEA_KP']).mean().reset_index()




############## Noramlization
df_fixed_cycle = get_norm_goal(df_fixed_cycle)
df_alinea = get_norm_goal(df_alinea)
df_pialinea = get_norm_goal(df_pialinea)

    


############## DETERMINE OPTIMUM
optim_goal = "Episode Reward"
parameters = ['GREEN_SHARE', 'CYCLE_TIME']

optim_fixed_cycle_rw = get_optimal_values(df_fixed_cycle, optim_goal="Episode Reward", parameters=["GREEN_SHARE", "CYCLE_TIME"])
optim_fixed_cycle_tt = get_optimal_values(df_fixed_cycle, optim_goal="Travel Time", parameters=["GREEN_SHARE", "CYCLE_TIME"], omax=False)
optim_fixed_cycle_ng = get_optimal_values(df_fixed_cycle, optim_goal="normed_goal", parameters=["GREEN_SHARE", "CYCLE_TIME"])

optim_alinea_rw = get_optimal_values(df_alinea, optim_goal="Episode Reward", parameters=['ALINEA_TARGET_OCCUPANCY', 'ALINEA_KR', 'ALINEA_KP', 'ALINEA_CYCLE_TIME'])
optim_alinea_tt = get_optimal_values(df_alinea, optim_goal="Travel Time", parameters=['ALINEA_TARGET_OCCUPANCY', 'ALINEA_KR', 'ALINEA_KP', 'ALINEA_CYCLE_TIME'], omax=False)
optim_alinea_ng = get_optimal_values(df_alinea, optim_goal="normed_goal", parameters=['ALINEA_TARGET_OCCUPANCY', 'ALINEA_KR', 'ALINEA_KP', 'ALINEA_CYCLE_TIME'])

optim_pialinea_rw = get_optimal_values(df_pialinea, optim_goal="Episode Reward", parameters=['PIALINEA_TARGET_OCCUPANCY', 'PIALINEA_KR', 'PIALINEA_KP'])
optim_pialinea_tt = get_optimal_values(df_pialinea, optim_goal="Travel Time", parameters=['PIALINEA_TARGET_OCCUPANCY', 'PIALINEA_KR', 'PIALINEA_KP'], omax=False)
optim_pialinea_ng = get_optimal_values(df_pialinea, optim_goal="normed_goal", parameters=['PIALINEA_TARGET_OCCUPANCY', 'PIALINEA_KR', 'PIALINEA_KP'])


def create_markdown_table(*optim_results):
    header = "| Controller Algorithm | Episode Reward (Performance) | Episode Reward (Parameters) | Travel Time (Performance) | Travel Time (Parameters) | Normed Goal (Performance) | Normed Goal (Parameters) |"
    header += "\n|----------------------|-----------------------------|----------------------------|---------------------------|--------------------------|---------------------------|--------------------------|"
    rows = []
    controllers = [
        ("Fixed Cycle", optim_fixed_cycle_rw, optim_fixed_cycle_tt, optim_fixed_cycle_ng),
        ("Alinea", optim_alinea_rw, optim_alinea_tt, optim_alinea_ng),
        ("PIAlinea", optim_pialinea_rw, optim_pialinea_tt, optim_pialinea_ng)
    ]
    performances = ["Episode Reward", "Travel Time", "Merge Occupancy", "Merge Speed", "Queue Length"]
    for controller, rw_result, tt_result, ng_result in controllers:
        rw_performance = ", ".join([f"{perf}: {rw_result['performances'][perf]:.2f}" for perf in performances])
        tt_performance = ", ".join([f"{perf}: {tt_result['performances'][perf]:.2f}" for perf in performances])
        ng_performance = ", ".join([f"{perf}: {ng_result['performances'][perf]:.2f}" for perf in performances])
        row = f"| {controller} | " \
              f"{rw_performance} | " \
              f"{', '.join([f'{k}: {v}' for k, v in rw_result['parameters'].items()])} | " \
              f"{tt_performance} | " \
              f"{', '.join([f'{k}: {v}' for k, v in tt_result['parameters'].items()])} | " \
              f"{ng_performance} | " \
              f"{', '.join([f'{k}: {v}' for k, v in ng_result['parameters'].items()])} |"
        rows.append(row)
    table = header + "\n" + "\n".join(rows)
    print(table)
    return table

markdown_table = create_markdown_table(
    optim_fixed_cycle_rw, optim_fixed_cycle_tt, optim_fixed_cycle_ng,
    optim_alinea_rw, optim_alinea_tt, optim_alinea_ng,
    optim_pialinea_rw, optim_pialinea_tt, optim_pialinea_ng
)

with open("../2_data_produce/demonstration_results/optimal_parameters_table.txt", "w") as file:
    file.write(markdown_table)