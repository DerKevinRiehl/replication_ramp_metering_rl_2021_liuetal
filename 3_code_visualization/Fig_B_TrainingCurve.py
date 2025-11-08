# #############################################################################
# Figure About Benchmark Algorithm Optimization. (FIXED CYCLE ALGORITHM)
# #############################################################################




############## IMPORTS
import pandas as pd
import matplotlib.pyplot as plt







############## LOAD DATA

df_checkpoints = pd.read_excel("../2_data_produce/rl_training_bench/rl_results_eval_rl_checkpoints_complete.xlsx")
# df_checkpoints = pd.read_excel("../2_data_produce/rl_training_bench_20251026/rl_results_eval_rl_checkpoints_complete.xlsx")
df_checkpoints["checkpoint"] = df_checkpoints["QNETWORK_CHECKPOINT_PT"].str.split("_").str[-1].str.split(".").str[0].astype(int)
del df_checkpoints["QNETWORK_CHECKPOINT_PT"]
df_checkpoints = df_checkpoints.groupby(['checkpoint']).mean().reset_index()


############## FIGURE
plt.figure(figsize=(12,3))

plt.subplot(1,3,1)
plt.xlabel("Training Episode")
plt.ylabel("Episode Reward")
# plt.ylim(6.25, 7.55)
plt.plot(df_checkpoints["checkpoint"], df_checkpoints["episode_reward"], "black")
plt.grid()

ax = plt.subplot(1,3,2)
ax.set_ylim(175, 225)
ax.set_xlabel("Training Episode")
line1, = ax.plot(df_checkpoints["checkpoint"], df_checkpoints["mean_traveltime"])
ax.set_ylabel("Av. Travel Time [s]", color=line1.get_color())
ax2 = ax.twinx()
line2, = ax2.plot(df_checkpoints["checkpoint"], df_checkpoints["av_queuelength"], color="orange")
ax2.set_ylabel("Queue Length [m]", color=line2.get_color())

ax3 = plt.subplot(1,3,3)
ax3.set_xlabel("Training Episode")
line3, = ax3.plot(df_checkpoints["checkpoint"], df_checkpoints["av_speed"])
ax3.set_ylabel("Av. Speed [m/s]", color=line3.get_color())
ax4 = ax3.twinx()
line4, = ax4.plot(df_checkpoints["checkpoint"], df_checkpoints["av_occupancy"], color="orange")
ax4.set_ylabel("Av. Occupancy [%]", color=line4.get_color())

# plt.subplot(2,3,4)
# plt.xlabel("Training Episode")
# plt.ylabel("Episode Reward")
# plt.ylim(6.25, 7.5)
# plt.plot(df_checkpoints["checkpoint"], df_checkpoints["episode_reward"].rolling(window=6, center=True, min_periods=1).mean(), "black")

# ax = plt.subplot(2,3,5)
# ax.set_ylim(175, 225)
# ax.set_xlabel("Training Episode")
# line1, = ax.plot(df_checkpoints["checkpoint"], df_checkpoints["mean_traveltime"].rolling(window=6, center=True, min_periods=1).mean())
# ax.set_ylabel("Av. Travel Time [s]", color=line1.get_color())
# ax2 = ax.twinx()
# line2, = ax2.plot(df_checkpoints["checkpoint"], df_checkpoints["av_queuelength"].rolling(window=6, center=True, min_periods=1).mean(), color="orange")
# ax2.set_ylabel("Queue Length [m]", color=line2.get_color())

# ax3 = plt.subplot(2,3,6)
# ax3.set_xlabel("Training Episode")
# line3, = ax3.plot(df_checkpoints["checkpoint"], df_checkpoints["av_speed"].rolling(window=6, center=True, min_periods=1).mean())
# ax3.set_ylabel("Av. Speed [m/s]", color=line3.get_color())
# ax4 = ax3.twinx()
# line4, = ax4.plot(df_checkpoints["checkpoint"], df_checkpoints["av_occupancy"].rolling(window=6, center=True, min_periods=1).mean(), color="orange")
# ax4.set_ylabel("Av. Occupancy [%]", color=line4.get_color())

plt.tight_layout()
plt.show()

plt.savefig("../3_data_visualization/Fig_B_TRAINING_CURVE.pdf")