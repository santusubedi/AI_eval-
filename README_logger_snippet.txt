# Action Graph Python Node: minimal logger
# Add a Python Script node and paste this into the on_tick() function area:
#
# import csv, os, math
# path = os.environ.get("CUTTING_LOG","results/raw_events.csv")
# os.makedirs(os.path.dirname(path), exist_ok=True)
# header = ['episode_id','step','t_s','contact_force_N','knife_board_contact','slice_separated','slice_thickness_mm','done']
# if 'writer' not in locals():
#     init = not os.path.exists(path)
#     f = open(path,'a',newline='')
#     writer = csv.writer(f)
#     if init:
#         writer.writerow(header)
# # Replace the following with wires from your graph:
# episode_id = int(inputs['episode_id'])     # e.g., from a counter node
# step       = int(inputs['step'])
# t_s        = float(inputs['sim_time'])
# F          = float(inputs['knife_contact_force'])
# board_hit  = int(inputs['knife_board_contact'])
# separated  = int(inputs['slice_separated'])
# thick_mm   = float(inputs['slice_thickness_mm']) if inputs['slice_thickness_mm']>=0 else ''
# done       = int(inputs['done'])
# writer.writerow([episode_id,step,t_s,F,board_hit,separated,thick_mm,done])
