# #############################################################################
# Figure About Benchmark Algorithm Optimization. (FIXED CYCLE ALGORITHM)
# #############################################################################




############## IMPORTS
import pandas as pd
import matplotlib.pyplot as plt
from scipy.signal import savgol_filter




############## METHODS




############## LOAD DATA
df_alinea = pd.read_excel("../2_data_produce/gridsearch_alinea/results_complete.xlsx")
df_alinea = df_alinea[df_alinea["ALINEA_KR"]==110]
df_alinea = df_alinea[df_alinea["ALINEA_KP"]==60]
df_alinea = df_alinea[df_alinea["ALINEA_CYCLE_TIME"]==75]
df_alinea = df_alinea.groupby(['ALINEA_TARGET_OCCUPANCY', 'ALINEA_KR', 'ALINEA_KP', 'ALINEA_CYCLE_TIME']).mean().reset_index()
    
df_pialinea = pd.read_excel("../2_data_produce/gridsearch_pialinea/results_complete.xlsx")
df_pialinea = df_pialinea[df_pialinea["PIALINEA_KR"]==140]
df_pialinea = df_pialinea[df_pialinea["PIALINEA_KP"]==50]
df_pialinea = df_pialinea.groupby(['PIALINEA_TARGET_OCCUPANCY', 'PIALINEA_KR', 'PIALINEA_KP']).mean().reset_index()

df_alinea = df_alinea.sort_values(by="Travel Time")
df_pialinea = df_pialinea.sort_values(by="Travel Time")
df_alinea["Smoothed Reward"] = savgol_filter(df_alinea["Episode Reward"], window_length=11, polyorder=3)
df_pialinea["Smoothed Reward"] = savgol_filter(df_pialinea["Episode Reward"], window_length=11, polyorder=3)

############# FIGURE
plt.figure(figsize=(6,5))

plt.xlabel("Mean Travel Time [s]")
plt.ylabel("Episode Reward")
plt.plot(df_alinea["Travel Time"], df_alinea["Smoothed Reward"], label="ALINEA")
plt.plot(df_pialinea["Travel Time"], df_pialinea["Smoothed Reward"], label="PI-ALINEA")

plt.legend(loc="lower right")
plt.tight_layout()
plt.show()

plt.savefig("../3_data_visualization/Fig_B_Benchmark_TradeoffCurve.pdf")