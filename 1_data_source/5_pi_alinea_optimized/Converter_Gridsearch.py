# #############################################################################
# Script that converts the logs from gridsearch to excel sheet.
# #############################################################################




import json
import pandas as pd




# Path to input file and output Excel file
input_file = "grid_search_results_temp.txt"
output_file = "grid_search_results.xlsx"

# Storage for parsed rows
records = []

# Read each line from the text file
with open(input_file, "r", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        data = json.loads(line)
        
        # Separate outcomes dict and flatten it
        outcomes = data.pop("OUTCOMES", {})
        flat_record = {**data, **outcomes}
        records.append(flat_record)

# Create DataFrame
df = pd.DataFrame(records)

# Export to Excel
df.to_excel(output_file, index=False)

print(f"Data successfully written to {output_file}")