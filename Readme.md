# Replication study of [A Deeep Reinforcement Learning Approach for Ramp Metering based on Traffic Video Data]

## Authors
**Authors:** Kevin Riehl [1], Shaimaa El-Baklish [1], Anastasia Psarou [1,2], Anastasios Kouvelas [1], Michail A. Makridis [1]

[1] Traffic Engineering Group, Institute for Transportation Planning and Systems, ETH Zürich, Switzerland
.
[2] Jagiellonian University, Doctoral School of Exact and Natural Sciences, Kraków, Poland

## Introduction

This study replicates and evaluates the claims made by the original work *"A Deeep Reinforcement Learning Approach for Ramp Metering based on Traffic Video Data"* from Liu et al. 2021, that the proposed deep- and reinforcement-learning-based approach achieves a superior performance over conventional ramp metering algorithms in the context of intelligent transportation systems.
For this purpose, we created a simulation environment and source code implementation of the proposed algorithms from scratch.
Beyond the scope of replication, we further try to create stronger benchmarks to challenge the proposed learning-based approach.
This work addresses the replication crisis in the field of reinforcement-learning-based control and intelligent transportation systems, and the herewith developed and presented implementation of the original work enables systematic benchmarking and comparison with other controllers in future works. 

## The replicated study.
```
Liu, B., Tang, Y., Ji, Y., Shen, Y., & Du, Y. (2021). A deep reinforcement learning approach for ramp metering based on traffic video data. Journal of Advanced Transportation, 2021(1), 6669028.
DOI: 10.1155/2021/6669028
```

## What this repository includes
The repository contains of following components
```
./
├── 0_original_papers/
│   └── ...
├── 1_code_produce/
│   └── ...
├── 1_data_source/
│   └── ...
├── 2_data_produce/
│   └── ...
├── 3_code_visualization/
│   └── ...
├── 3_data_visualization/
│   └── ...
├── 4_others/
│   └── ...
└── requirements.txt
```

#### Item `./0_original_papers/`
This folder contains the original paper(s) that we aim to replicate.
Furthermore, an annotated version of the paper, and further notes were stored here.

#### Item `./1_code_produce/`
This folder contains scripts that produce some replication result data into the folder `./2_data_produce/`. 
Some source data is required for that, that is loaded from `./1_data_source/`.

#### Item `./1_data_source/`
This folder contains data that is used by the scripts in `./1_code_produce/`, required for the replication study.
The main component here is the sumo simulation, stored in `./1_code_produce/sumo_model`.
Besides, there are other folders that contain source code and attempts to designing the sumo model (many iterations, intermediate work products, not relevant for the final reproduction).

#### Item `./2_data_produce/`
This folder contains the results (replicated data, log files) produced by the scripts in `./1_code_produce/`.

#### Item `./3_code_visualization/`
This folder contians scripts to generate tables and figures and to store them in `./3_data_visualization/`, using the produced data from `./2_data_produce/`.

#### Item `./3_data_visualization/`
This folder contains produced numbers, figures, tables, that were claimed / presented in the original papers or created as part of this replication study.

#### Item `./4_others/`
This folder contains the figures that we generated for the manuscript in raw form (PowerPoint) and vector graphics (PDF).

#### Item `./requirements.txt`
This file contains the Python packages that are required for the replication (see installation instructions below).









## Installation Instructions

First, setup a Python (v3.10.11) environment, and install following requirements: 
```
pip install -r requirements.txt
```

## Replication Notes

### Building the Simulation Environment

<details>

We downloaded the Map from OpenStreetMap (`.\1_data_source\0_osm_download`):
```
https://overpass-api.de/api/map?bbox=120.27090,36.04376,120.30639,36.06364
```
and converted it to a SUMO network (`.\1_data_source\0_osm_download`):
```
python .\sumo-1.19.0\tools\osmBuild.py --osm-file .\map.osm
```
We manually edited the network (`.\1_data_source\1_manual_map_edits`) and modified the demand model and network several times to achieve a similar, calibrated congestion pattern as reported by the authors in ten interations (`.\1_data_source\2_sumo_simulation`). Running the there located script `Simulation_example_create_speed_heatmap.py` enables the production of heatmaps, to visualize the congestion pattern.
The final simulation used for futher steps can be found in (`.\1_data_source\3_final_sumo_simulation`).

<img src="1_data_source/2_sumo_simulation/Summary_Iterations.png" />

</details>

### Building the Benchmark Controller

<details>

The PI-ALINEA controller was implemented in (`.\1_data_produce\4_pi_alinea\Simulation_alinea.py`).
This simulation model also includes sensors on the highway and on the on-ramp, and the code enables measurement of merging area speed, travel time of mainline users, and queue length of on-ramp. 

We then ran many times the simulation in (`.\1_data_produce\5_pi_alinea_optimized`), to determine which parametrization of ALINEA probably works best using the script `Simulation_runner_gridsearch.py` that parallelized the grid search for following parameters: TARGET_OCCUPANCY, KR, KP, CYLCE_TYPE. For each parameter combination, 10 different random seeds were used, and average and std of the outcomes across the ten seeds were taken into account when determining the optimal parameter combination.

</details>

### Building the RL Agent

<details>

The RL-Agent was trained with the simulation in (`.\1_data_produce\6_rl_agent`).

</details>

### Notes on our Computational Facilities
We ran our simulations and optimizations on our institutes cluser `ivt_losap` with 32 CPU cores (no GPU), with our machine `Intel(R) Xeon(R) Gold 6134 CPU @ 3.20 GHZ, 255 GB RAM`.

## Run Instructions

To run codes, please navigate your working directory into `.\1_code_produce\`.

### Demonstrations
For a quick demo of the different scenario controllers (uncontrolled, fixed cycle, ALINEA, PI-ALINEA, and the RL-agent) you can exectue following commands.
These commands will open the simulations with SUMO-GUI during runtime, and afterwards generate some figures and statistics about the control performance.
Running the demonstrations furthermore generates data that is used for visualization purposes.

<details>

#### Uncontrolled Scenario:
```
python _DemoSimulation_Uncontrolled.py
```
#### Fixed Cycle Controller:
```
python _DemoSimulation_FIXED_CYCLE.py
```
#### ALINEA Controller:
```
python _DemoSimulation_ALINEA.py
```
#### PI-ALINEA Controller:
```
python _DemoSimulation_PIALINEA.py
```
#### RL-Agent Controller:
```
python _DemoSimulation_RL.py
python _DemoSimulation_RL_viz.py
```
(for RL_Agent controller, first run the first line, which runs the simulation with GUI and produces data in `_demo_simulation_rl_viz_data.pkl`; the second command then generates the figures; the seperataion was made due to runtime incompatibilities of torch and numpy / matplotlib, therefore, seperate runs are necessary.  )

#### Ramp-Closure Scenario:
```
python _DemoSimulation_CLOSURE.py
```
</details>

### Benchmark Controll Optimization

We optimized the benchmark controllers (FIXED_CYCLE, ALINEA, and PI-ALINEA) through a grid search of the parameter space. For each parameter combination, for ten different random seeds, the performance of the controllers was evaluted.

This parameter search took around `6h` for ALINEA, `6h` for PI-ALINEA and `2h` for FIXED_CYCLE controller on our computational facilities.

The parameter search could be conducted faster (when compared to training of RL agent) as we could parallelize simulations (`num_workers = 25`, which means number of parallel, simultaneous simulations in the gridserach).

<details>

The following code executes the gridsearch:
```
python _GridSearch_Execution_FIXED_CYCLE.py
python _GridSearch_Execution_ALINEA.py
python _GridSearch_Execution_PIALINEA.py
```

The results of this gridsearch can be found in `.\2_data_produce\gridsearch_alinea\`, `.\2_data_produce\gridsearch_pialinea\` and `.\2_data_produce\gridsearch_fixed_cycle\`.

The FIXED_CYCLE controller has two major parameters: (i) CYCLE_DURATION, (ii) GREEN_SHARE.

The ALINEA controller has four major parameters: (i) CYCLE_DURATION, (ii) TARGET_OCCUPANCY, (iii) KR, (iv) KP.

The PI-ALINEA controller has three major parameters: (i) TARGET_OCCUPANCY, (ii) KR, (iii) KP.

</details>

### RL-Agent Training

We trained the RL-Agent with the learning algorithm and parameters as stated in the original work.
The implementation of the neural network architecture was conducted with Torch, and neural network model weights are stored as `.pt` files.
The training took around `7 days` on our computational facilities.

<details>

```
python _RL_Training_Pipeline.py
```

This training pipeline will setup a training bench folder at `.\2_data_produce\rl_training_bench\`, log the training progress to `rl_training.log`, and store checkpoints every 10 episodes (complete simulation runs) to `checkpoints` folder (including the replay buffer). 
Moreover, the latest, best known neural network model is stored as well to `qnetwork_checkpoint_lastbest.pth`.
The log of the training process contains reward, travel time, average speed, and other metrics, for the specific training episode.

As regular checkpoints are stored, the training process can be reliably resumed after interruption of the training due to limitations of computational facilities (all training process relevant variables are stored at regular checkpoints together with the replay buffer).

The results of our run are stored at `.\2_data_produce\rl_training_bench_20251010\`.
For further evaluation purposes we evaluated each of the checkpoints and the best found model from the training with ten random seeds:
```
python _TrainEval_RL_Execution_Best.py
python _TrainEval_RL_Execution_Checkpoints.py
```
which stored the results in `.\2_data_produce\rl_training_bench_20251030\results_eval_rl_checkpoints.txt` and `results_eval_rl_best.txt`.

</details>


### Creating Figures, Tables & Data

Run following scripts to generate visualizations and tables that are stored in `.\3_data_visualization\`.

<details>

Navigate your working directory into the folder `.\3_code_visualization\`.
Then execute the scripts as follows:

```
python Fig_A_Benchmark_Optimization_FIXED_CYCLE.py
python Fig_A_Benchmark_Optimization_ALINEA.py
python Fig_A_Benchmark_Optimization_PIALINEA.py
python Fig_B_TrainingCurve.py
python Fig_B_Benchmark_TradeoffCurve.py
python Fig_C_Evaluation_1_Rainfall.py
python Fig_C_Evaluation_2_TravelTime.py
python Fig_C_Evaluation_3_QueueOccSpd.py
python Table_D_Statistics.py
python Table_D_Statistics2.py
```

</details>

## Citation
If you find this repository, the replication study, and the implementation useful, please cite us: 

**Replication Study:**
```
Riehl, K., Kouvelas, A., & Makridis, M.A.. (2025). [RE] A deep reinforcement learning approach for ramp metering based on traffic video data. Rescience C, 2025(X).
DOI: XXX
```

**Original Paper:**
```
Liu, B., Tang, Y., Ji, Y., Shen, Y., & Du, Y. (2021). A deep reinforcement learning approach for ramp metering based on traffic video data. Journal of Advanced Transportation, 2021(1), 6669028.
DOI: 10.1155/2021/6669028
```
