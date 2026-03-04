import tkinter as tk
from utm import UTMInterface

def verify_result_layout():
    print("Setting up dummy UTMInterface...")
    root = tk.Tk()
    root.withdraw() # Hide
    
    app = UTMInterface(root)
    
    # Verify Result Test Grid Layout
    print("Verifying 'Result Test' layout...")
    
    # Find the peak_frame
    control_frame = app.root.winfo_children()[0].winfo_children()[0]
    peak_frame = None
    for child in control_frame.winfo_children():
        if isinstance(child, tk.ttk.LabelFrame) and child.cget('text') == "Result Test":
            peak_frame = child
            break
            
    if not peak_frame:
        print("ERROR: 'Result Test' frame not found!")
        return

    # Check grid info of children
    labels = [w for w in peak_frame.winfo_children() if isinstance(w, tk.ttk.Label)]
    print(f"Found {len(labels)} labels in Result Test frame.")
    
    # Check Max Force (Expected: Label (0,0), Value (1,0))
    force_label = None
    force_value = None
    for lbl in labels:
        if lbl.cget('text') == "Max Force:":
            force_label = lbl
        elif lbl.cget('style') == 'DataValue.TLabel' and lbl.cget('textvariable') == str(app.peak_values['max_force']):
            force_value = lbl
            
    if force_label and force_value:
        grid_l = force_label.grid_info()
        grid_v = force_value.grid_info()
        print(f"Max Force Label Grid: row={grid_l['row']}, col={grid_l['column']}")
        print(f"Max Force Value Grid: row={grid_v['row']}, col={grid_v['column']}")
        
        if grid_l['column'] == grid_v['column'] and grid_v['row'] == grid_l['row'] + 1:
            print("SUCCESS: Max Force label and value are stacked vertically.")
        else:
            print("FAILURE: Max Force label and value are NOT stacked correctly.")
    else:
        print("WARNING: Could not find specific Max Force labels for verification.")

    root.destroy()

if __name__ == "__main__":
    verify_result_layout()
