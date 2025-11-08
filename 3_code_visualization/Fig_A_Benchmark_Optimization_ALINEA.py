# #############################################################################
# Figure About Benchmark Algorithm Optimization. (FIXED CYCLE ALGORITHM)
# #############################################################################




############## IMPORTS
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt



############## METHODS
def visualize_heatmap(heatmap_data, xlabel, ylabel, cblabel, y_multiplicator, cbar_min=None, cbar_max=None):
    cax = plt.gca().imshow(heatmap_data.T, cmap='Blues', aspect='auto', vmin=cbar_min, vmax=cbar_max)
    plt.gca().set_yticks(np.arange(len(heatmap_data.columns)))
    plt.gca().set_xticks(np.arange(len(heatmap_data.index)))
    plt.gca().set_yticklabels(heatmap_data.columns)
    yticks_labels_multiplied = [str(int(label * y_multiplicator)) for label in heatmap_data.index]
    plt.gca().set_xticklabels(yticks_labels_multiplied)
    plt.xlabel(ylabel)
    plt.ylabel(xlabel)
    plt.colorbar(cax, orientation='vertical', pad=0.02)
    



############## LOAD DATA
df_alinea = pd.read_excel("../2_data_produce/gridsearch_alinea/results_complete.xlsx")
df_alinea = df_alinea.groupby(['ALINEA_TARGET_OCCUPANCY', 'ALINEA_KR', 'ALINEA_KP', 'ALINEA_CYCLE_TIME']).mean().reset_index()
heatmap_data_1 = df_alinea.pivot_table(columns='ALINEA_TARGET_OCCUPANCY', index='ALINEA_CYCLE_TIME', values='Episode Reward')
heatmap_data_2 = df_alinea.pivot_table(columns='ALINEA_TARGET_OCCUPANCY', index='ALINEA_CYCLE_TIME', values='Travel Time')
heatmap_data_3 = df_alinea.pivot_table(columns='ALINEA_TARGET_OCCUPANCY', index='ALINEA_CYCLE_TIME', values='Merge Speed')
heatmap_data_4 = df_alinea.pivot_table(columns='ALINEA_TARGET_OCCUPANCY', index='ALINEA_CYCLE_TIME', values='Queue Length')

# df_alinea = df_alinea[df_alinea["ALINEA_CYCLE_TIME"]==75]
# df_alinea = df_alinea[df_alinea["ALINEA_TARGET_OCCUPANCY"]==1]
heatmap_data_5 = df_alinea.pivot_table(index='ALINEA_KR', columns='ALINEA_KP', values='Episode Reward')
heatmap_data_6 = df_alinea.pivot_table(index='ALINEA_KR', columns='ALINEA_KP', values='Travel Time')
heatmap_data_7 = df_alinea.pivot_table(index='ALINEA_KR', columns='ALINEA_KP', values='Merge Speed')
heatmap_data_8 = df_alinea.pivot_table(index='ALINEA_KR', columns='ALINEA_KP', values='Queue Length')



############# FIGURE
plt.figure(figsize=(12,5))
# plt.suptitle("ALINEA Controller", fontweight="bold")

plt.subplot(2,4,1)
plt.title("Episode Reward")
visualize_heatmap(heatmap_data=heatmap_data_1, 
                  xlabel="Target Occupancy [%]", 
                  ylabel="Cycle Time [s]", 
                  cblabel="Reward",
                  y_multiplicator=1)
plt.subplot(2,4,2)
plt.title("Av. Travel Time [s]")
visualize_heatmap(heatmap_data=heatmap_data_2, 
                  xlabel="Target Occupancy [%]", 
                  ylabel="Cycle Time [s]", 
                  cblabel="Av. Travel Time [s]",
                  y_multiplicator=1)
plt.subplot(2,4,3)
plt.title("Av. Speed [m/s]")
visualize_heatmap(heatmap_data=heatmap_data_3, 
                  xlabel="Target Occupancy [%]", 
                  ylabel="Cycle Time [s]", 
                  cblabel="Av. Speed [m/s]",
                  y_multiplicator=1)
plt.subplot(2,4,4)
plt.title("Queue Lenght [m]")
visualize_heatmap(heatmap_data=heatmap_data_4, 
                  xlabel="Target Occupancy [%]", 
                  ylabel="Cycle Time [s]", 
                  cblabel="Queue Lenght [m]",
                  y_multiplicator=1)

plt.subplot(2,4,5)
# plt.title("Reward")
visualize_heatmap(heatmap_data=heatmap_data_5, 
                  xlabel="K_R", 
                  ylabel="K_P", 
                  cblabel="Reward",
                  y_multiplicator=1,
                  cbar_min=heatmap_data_1.min().min(),
                  cbar_max=heatmap_data_1.max().max(),)
plt.subplot(2,4,6)
# plt.title("Av. Travel Time [s]")
visualize_heatmap(heatmap_data=heatmap_data_6, 
                  xlabel="K_R", 
                  ylabel="K_P", 
                  cblabel="Av. Travel Time [s]",
                  y_multiplicator=1,
                  cbar_min=heatmap_data_2.min().min(),
                  cbar_max=heatmap_data_2.max().max(),)
plt.subplot(2,4,7)
# plt.title("Av. Speed [m/s]")
visualize_heatmap(heatmap_data=heatmap_data_7, 
                  xlabel="K_R", 
                  ylabel="K_P", 
                  cblabel="Av. Speed [m/s]",
                  y_multiplicator=1,
                  cbar_min=heatmap_data_3.min().min(),
                  cbar_max=heatmap_data_3.max().max(),)
plt.subplot(2,4,8)
# plt.title("Queue Lenght [m]")
visualize_heatmap(heatmap_data=heatmap_data_8, 
                  xlabel="K_R", 
                  ylabel="K_P", 
                  cblabel="Queue Lenght [m]",
                  y_multiplicator=1,
                  cbar_min=heatmap_data_4.min().min(),
                  cbar_max=heatmap_data_4.max().max(),)

plt.tight_layout()
plt.show()

plt.savefig("../3_data_visualization/Fig_A_Benchmark_Optim_ALINEA.pdf")