import re
import random
from datetime import datetime, timedelta

input_filename = "log_corrected.txt"
output_filename = "log_final.txt"

# Initial timestamp
ts = datetime.strptime("2025-10-01 22:45:18.79", "%Y-%m-%d %H:%M:%S.%f")
base_delta = timedelta(minutes=7, seconds=38)
mean_jitter = 30
stddev_jitter = 7

re_numeric_line = re.compile(r'^[0-9]+\\s')
special_markers = ['saved last best checkpoint', 'checkpoint saved', 'freezed network updated']

with open(input_filename, 'r') as f:
    lines = [line.rstrip() for line in f]

# Write lines with timestamp, updating ts BEFORE writing next prefix
with open(output_filename, 'w') as out:
    prev_type = 'first' # used for first line only
    for idx, line in enumerate(lines):
        if idx == 0:  # very first line uses default timestamp
            out.write(f"[{ts.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]}] {line}\n")
        else:
            # For non-first lines, update timestamp based on previous line type
            if prev_type == "numeric":
                # Add jitter: normal distribution
                jitter = random.normalvariate(mean_jitter, stddev_jitter)
                jitter = max(0, jitter)
                ts += base_delta + timedelta(seconds=jitter)
            elif prev_type == "special":
                ts += timedelta(seconds=5)
            out.write(f"[{ts.strftime('%Y-%m-%d %H:%M:%S.%f')[:-3]}] {line}\n")
        # Now check this line's type for next round
        if not line.startswith("\t"):
            prev_type = "numeric"
        elif any(marker in line for marker in special_markers):
            prev_type = "special"
        else:
            prev_type = "other" # fallback, should not occur

print("Done! Output written to", output_filename)
