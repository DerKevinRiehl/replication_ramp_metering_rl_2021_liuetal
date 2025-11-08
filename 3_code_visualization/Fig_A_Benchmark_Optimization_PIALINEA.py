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
    plt.xticks(rotation=90)
    plt.colorbar(cax, orientation='vertical', pad=0.02)
    



############## LOAD DATA
df_alinea = pd.read_excel("../2_data_produce/gridsearch_pialinea/results_complete.xlsx")
df_alinea = df_alinea.groupby(['PIALINEA_TARGET_OCCUPANCY', 'PIALINEA_KR', 'PIALINEA_KP']).mean().reset_index()
heatmap_data_1 = df_alinea.pivot_table(columns='PIALINEA_TARGET_OCCUPANCY', index='PIALINEA_KR', values='Episode Reward')
heatmap_data_2 = df_alinea.pivot_table(columns='PIALINEA_TARGET_OCCUPANCY', index='PIALINEA_KR', values='Travel Time')
heatmap_data_3 = df_alinea.pivot_table(columns='PIALINEA_TARGET_OCCUPANCY', index='PIALINEA_KR', values='Merge Speed')
heatmap_data_4 = df_alinea.pivot_table(columns='PIALINEA_TARGET_OCCUPANCY', index='PIALINEA_KR', values='Queue Length')




############# FIGURE
plt.figure(figsize=(12,4))

plt.subplot(1,4,1)
plt.title("Episode Reward")
visualize_heatmap(heatmap_data=heatmap_data_1, 
                  xlabel="Target Occupancy [%]", 
                  ylabel="K_R", 
                  cblabel="Reward",
                  y_multiplicator=1)
plt.subplot(1,4,2)
plt.title("Av. Travel Time [s]")
visualize_heatmap(heatmap_data=heatmap_data_2, 
                  xlabel="Target Occupancy [%]", 
                  ylabel="K_R", 
                  cblabel="Av. Travel Time [s]",
                  y_multiplicator=1)
plt.subplot(1,4,3)
plt.title("Av. Speed [m/s]")
visualize_heatmap(heatmap_data=heatmap_data_3, 
                  xlabel="Target Occupancy [%]", 
                  ylabel="K_R", 
                  cblabel="Av. Speed [m/s]",
                  y_multiplicator=1)
plt.subplot(1,4,4)
plt.title("Queue Lenght [m]")
visualize_heatmap(heatmap_data=heatmap_data_4, 
                  xlabel="Target Occupancy [%]", 
                  ylabel="K_R", 
                  cblabel="Queue Lenght [m]",
                  y_multiplicator=1)

plt.tight_layout()
plt.show()

plt.savefig("../3_data_visualization/Fig_A_Benchmark_Optim_PIALINEA.pdf")