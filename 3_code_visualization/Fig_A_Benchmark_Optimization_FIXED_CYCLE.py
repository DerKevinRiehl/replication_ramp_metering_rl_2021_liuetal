# #############################################################################
# Figure About Benchmark Algorithm Optimization. (FIXED CYCLE ALGORITHM)
# #############################################################################




############## IMPORTS
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt



############## METHODS
def visualize_heatmap(heatmap_data, xlabel, ylabel, cblabel, y_multiplicator):
    cax = plt.gca().imshow(heatmap_data.T, cmap='Blues', aspect='auto')
    plt.gca().set_yticks(np.arange(len(heatmap_data.columns)))
    plt.gca().set_xticks(np.arange(len(heatmap_data.index)))
    plt.gca().set_yticklabels(heatmap_data.columns)
    yticks_labels_multiplied = [str(int(label * y_multiplicator)) for label in heatmap_data.index]
    plt.gca().set_xticklabels(yticks_labels_multiplied)
    plt.xlabel(ylabel)
    plt.ylabel(xlabel)
    plt.colorbar(cax, orientation='vertical', pad=0.02)
    



############## LOAD DATA
df_fixed_cycle = pd.read_excel("../2_data_produce/gridsearch_fixed_cycle/results_complete.xlsx")
df_fixed_cycle = df_fixed_cycle.groupby(['GREEN_SHARE', 'CYCLE_TIME']).mean().reset_index()
heatmap_data_1 = df_fixed_cycle.pivot_table(index='GREEN_SHARE', columns='CYCLE_TIME', values='Episode Reward')
heatmap_data_2 = df_fixed_cycle.pivot_table(index='GREEN_SHARE', columns='CYCLE_TIME', values='Travel Time')
heatmap_data_3 = df_fixed_cycle.pivot_table(index='GREEN_SHARE', columns='CYCLE_TIME', values='Merge Speed')
heatmap_data_4 = df_fixed_cycle.pivot_table(index='GREEN_SHARE', columns='CYCLE_TIME', values='Queue Length')




############## FIGURE
plt.figure(figsize=(12,3))

plt.subplot(1,4,1)
plt.title("Episode Reward")
visualize_heatmap(heatmap_data=heatmap_data_1, 
                  xlabel="Cycle Time [s]", 
                  ylabel="Green Share [%]", 
                  cblabel="Episode Reward",
                  y_multiplicator=100)
plt.subplot(1,4,2)
plt.title("Av. Travel Time [s]")
visualize_heatmap(heatmap_data=heatmap_data_2, 
                  xlabel="Cycle Time [s]", 
                  ylabel="Green Share [%]", 
                  cblabel="Av. Travel Time [s]",
                  y_multiplicator=100)
plt.subplot(1,4,3)
plt.title("Av. Speed [m/s]")
visualize_heatmap(heatmap_data=heatmap_data_3, 
                  xlabel="Cycle Time [s]", 
                  ylabel="Green Share [%]", 
                  cblabel="Av. Speed [m/s]",
                  y_multiplicator=100)
plt.subplot(1,4,4)
plt.title("Queue Lenght [m]")
visualize_heatmap(heatmap_data=heatmap_data_4, 
                  xlabel="Cycle Time [s]", 
                  ylabel="Green Share [%]", 
                  cblabel="Queue Lenght [m]",
                  y_multiplicator=100)

plt.tight_layout()
plt.show()

plt.savefig("../3_data_visualization/Fig_A_Benchmark_Optim_FIXED_CYCLE.pdf")