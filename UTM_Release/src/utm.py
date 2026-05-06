import tkinter as tk
from tkinter import ttk, filedialog
import serial
import tkinter.messagebox as messagebox
import serial.tools.list_ports
import matplotlib.pyplot as plt
from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg
import pandas as pd
from datetime import datetime
import threading
import time
import os
from PIL import Image, ImageTk
import sv_ttk  # Modern theme for tkinter
import re
import math
import statistics as stats
from speed_control import SpeedControlWidget

# Kelas untuk membuat tooltip pada elemen UI
class CreateToolTip(object):
    def __init__(self, widget, text='widget info'):
        self.waittime = 500     # miliseconds
        self.wraplength = 180   # pixels
        self.widget = widget
        self.text = text
        self.widget.bind("<Enter>", self.enter)
        self.widget.bind("<Leave>", self.leave)
        self.widget.bind("<ButtonPress>", self.leave)
        self.id = None
        self.tw = None

    def enter(self, event=None):
        self.schedule()

    def leave(self, event=None):
        self.unschedule()
        self.hidetip()

    def schedule(self):
        self.unschedule()
        self.id = self.widget.after(self.waittime, self.showtip)

    def unschedule(self):
        id = self.id
        self.id = None
        if id:
            self.widget.after_cancel(id)

    def showtip(self, event=None):
        x = y = 0
        x, y, cx, cy = self.widget.bbox("insert")
        x += self.widget.winfo_rootx() + 25
        y += self.widget.winfo_rooty() + 20
        # creates a toplevel window
        self.tw = tk.Toplevel(self.widget)
        # Leaves only the label and removes the app window
        self.tw.wm_overrideredirect(True)
        self.tw.wm_geometry("+%d+%d" % (x, y))
        label = ttk.Label(self.tw, text=self.text, justify='left',
                         background="#ffffff", relief='solid', borderwidth=1,
                         wraplength=self.wraplength)
        label.pack(ipadx=1)

    def hidetip(self):
        tw = self.tw
        self.tw= None
        if tw:
            tw.destroy()


class ReferenceWidget(ttk.LabelFrame):
    def __init__(self, parent, on_value_change=None):
        super().__init__(parent, text="Reference Value", padding=5)
        self.on_value_change = on_value_change
        
        # Variables
        self.value_var = tk.StringVar()
        self.value_var.trace_add("write", self._validate_input)
        
        # Main container
        content_frame = ttk.Frame(self)
        content_frame.pack(fill=tk.X, expand=True, padx=5, pady=5)
        
        # Input section
        input_frame = ttk.Frame(content_frame)
        input_frame.pack(fill=tk.X)
        
        self.entry = ttk.Entry(input_frame, textvariable=self.value_var, width=12)
        self.entry.pack(side=tk.LEFT, padx=(0, 5))
        
        self.unit_label = ttk.Label(input_frame, text="ohm")
        self.unit_label.pack(side=tk.LEFT)
        
        # Apply button
        self.apply_btn = ttk.Button(input_frame, text="Set", command=self._apply_value, width=6)
        self.apply_btn.pack(side=tk.RIGHT)

        # Range info (secondary color, smaller font)
        self.info_label = ttk.Label(content_frame, text="Range valid: 1k-2M ohm", 
                                   font=('Segoe UI', 8), foreground='gray')
        self.info_label.pack(anchor='w', pady=(2, 0))
        
        # Error message label
        self.error_label = ttk.Label(content_frame, text="", foreground="red",
                                    font=('Segoe UI', 8))
        self.error_label.pack(anchor='w')

        # Real-time Rref display
        self.rref_display_var = tk.StringVar(value="Current Rref: - Ω")
        self.rref_display_label = ttk.Label(content_frame, textvariable=self.rref_display_var,
                                           font=('Segoe UI', 11, 'bold'), foreground='white')
        self.rref_display_label.pack(anchor='w', pady=(2, 0))

        # Default value
        self.set_value(990000) # 10k default

    def update_rref_display(self, value):
        """Update the real-time Rref display label"""
        try:
            val_float = float(value)
            if val_float >= 1000000: # Jika 1 Juta atau lebih, tampilkan format M
                display_str = f"Current Rref: {val_float/1000000:.2f} MΩ"
            elif val_float >= 1000:
                display_str = f"Current Rref: {val_float/1000:.2f} kΩ"
            else:
                display_str = f"Current Rref: {val_float:.1f} Ω"
            self.rref_display_var.set(display_str)
        except ValueError:
            self.rref_display_var.set("Current Rref: - Ω")

    def _validate_input(self, *args):
        val = self.value_var.get().strip()
        if not val:
            self._set_error(None)
            return

        try:
            clean_val = val.lower().replace('ohm', '').strip()
            if 'k' in clean_val:
                num_part = float(clean_val.replace('k', '')) * 1000
            else:
                num_part = float(clean_val)
            
            if 1000 <= num_part <= 2000000:
                self._set_error(None)
                self.apply_btn.state(['!disabled'])
                self.entry.state(['!invalid'])
            else:
                self._set_error("Nilai harus antara 1k-2M ohm")
                self.apply_btn.state(['disabled'])
                self.entry.state(['invalid'])
        except ValueError:
            # Don't show error immediately while typing unless it's clearly wrong?
            # Or just show error if it can't be parsed
            self.apply_btn.state(['disabled'])

    def _set_error(self, msg):
        if msg:
            self.error_label.configure(text=msg)
            self.entry.state(['invalid'])
        else:
            self.error_label.configure(text="")
            self.entry.state(['!invalid'])

    def set_value(self, value):
        # Format to k if >= 1000
        try:
            val_float = float(value)
            if val_float >= 1000:
                # Use :g to avoid 10.0k if it's just 10k
                display_val = f"{val_float/1000:g}k"
            else:
                display_val = str(val_float)
            
            self.value_var.set(display_val)
            self._validate_input()
        except ValueError:
            pass

    def get_value(self):
        try:
            val_str = self.value_var.get().lower().replace('ohm', '').strip()
            if 'k' in val_str:
                return float(val_str.replace('k', '')) * 1000
            else:
                return float(val_str)
        except ValueError:
            return None

    def _apply_value(self):
        val = self.get_value()
        if val is not None and self.on_value_change:
            self.on_value_change(val)

class UTMInterface:
    def __init__(self, root):
        self.root = root
        self.root.title("Universal Testing Machine Interface")
        self.root.geometry("1280x800")
        self.root.minsize(1024, 768)
        
        # Apply modern theme
        sv_ttk.set_theme("dark")
        
        # Configure style
        self.style = ttk.Style()
        self.style.configure('TButton', font=('Segoe UI', 10))
        self.style.configure('TLabel', font=('Segoe UI', 10))
        self.style.configure('TLabelframe', font=('Segoe UI', 11, 'bold'))
        self.style.configure('TLabelframe.Label', font=('Segoe UI', 11, 'bold'))
        
        # Define colors
        self.colors = {
            'primary': '#007bff',
            'success': '#28a745',
            'danger': '#dc3545',
            'warning': '#ffc107',
            'info': '#17a2b8',
            'light': '#f8f9fa',
            'dark': '#343a40',
            'graph1': '#007bff',
            'graph2': '#28a745',
            'graph3': '#dc3545'
        }
        
        # Tidak menggunakan ikon
        
        # Serial Communication
        self.serial_port = None
        self.is_collecting = False
        self.data = {
            'time': [],
            'mass': [],
            'displacement': [],
            'voltage': [],
            'resistance': [],
            'force': [],
            'stress': [],
            'strain': []
        }
        
        # Sample parameters
        self.sample_area = 100.0  # mm² (cross-sectional area)
        self.sample_length = 50.0  # mm (initial length)
        
        self.setup_gui()
        self.setup_plots()
        self.root.after(200, self.periodic_ui_update)
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
    
    def periodic_ui_update(self):
        """Update grafik setiap 200ms di jalur utama (Main Thread)"""
        if self.is_collecting:
            self.update_plots()
        self.root.after(200, self.periodic_ui_update)

    def format_resistance(self, resistance_value):
        """Format resistance value with appropriate unit (Ω or kΩ)"""
        if resistance_value >= 1000.0:
            return f"{resistance_value / 1000.0:.2f} kΩ"
        else:
            return f"{resistance_value:.1f} Ω"


    def on_closing(self):
        if self.serial_port and self.serial_port.is_open:
            self.serial_port.close()
            print("Serial port closed.")
        self.root.destroy()
        
    def setup_gui(self):
        # Main container
        main_container = ttk.Frame(self.root)
        main_container.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        main_container.columnconfigure(0, weight=1)
        main_container.columnconfigure(1, weight=3)
        main_container.rowconfigure(0, weight=10)
        main_container.rowconfigure(1, weight=1)
        
        # Control Frame
        control_frame = ttk.LabelFrame(main_container, text="Control Panel", padding=10)
        control_frame.grid(row=0, column=0, padx=10, pady=5, sticky="nsew")
        
        # Configure control frame grid
        for i in range(4):
            control_frame.columnconfigure(i, weight=1)
        for i in range(9):  # Increased to 9 for additional frames
            control_frame.rowconfigure(i, weight=1)
        
        # Store references to buttons for state control
        self.control_buttons = {}
        
        # Connection Section
        conn_frame = ttk.LabelFrame(control_frame, text="Connection", padding=5)
        conn_frame.grid(row=0, column=0, columnspan=4, padx=5, pady=5, sticky="ew")
        
        ttk.Label(conn_frame, text="Baud:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        self.baud_var = tk.StringVar(value="9600")
        self.baud_combo = ttk.Combobox(conn_frame, textvariable=self.baud_var, width=10, values=["9600","115200","230400","460800"], state="readonly")
        self.baud_combo.grid(row=0, column=1, padx=5, pady=5, sticky="w")
        ttk.Label(conn_frame, text="→").grid(row=0, column=2, padx=5, pady=5)
        ttk.Label(conn_frame, text="Port:").grid(row=0, column=3, padx=5, pady=5, sticky="e")
        self.port_var = tk.StringVar()
        self.port_combo = ttk.Combobox(conn_frame, textvariable=self.port_var, width=15)
        self.port_combo.grid(row=0, column=4, padx=5, pady=5, sticky="w")
        self.refresh_ports()
        
        # Connect Button
        self.connect_btn = ttk.Button(conn_frame, text="Connect", command=self.toggle_connection, width=10)
        self.connect_btn.grid(row=0, column=5, padx=5, pady=5)
        
        # Add refresh button next to port selection
        self.control_buttons['refresh_ports'] = ttk.Button(conn_frame, text="Refresh Ports", 
                                                           command=self.refresh_ports, width=12)
        self.control_buttons['refresh_ports'].grid(row=0, column=6, padx=5, pady=5)
        
        # Mode Selection
        mode_frame = ttk.LabelFrame(control_frame, text="Test Mode", padding=5)
        mode_frame.grid(row=1, column=0, columnspan=4, padx=5, pady=5, sticky="ew")
        
        mode_buttons_frame = ttk.Frame(mode_frame)
        mode_buttons_frame.pack(fill=tk.X, expand=True, padx=5, pady=5)
        
        self.mode_var = tk.StringVar()
        self.control_buttons['compression_mode'] = ttk.Button(mode_buttons_frame, text="Compression", 
                                                             command=lambda: self.set_mode("Compression"), width=15)
        self.control_buttons['compression_mode'].pack(side=tk.LEFT, padx=10, expand=True)
        
        self.control_buttons['tension_mode'] = ttk.Button(mode_buttons_frame, text="Tension", 
                                                         command=lambda: self.set_mode("Tension"), width=15)
        self.control_buttons['tension_mode'].pack(side=tk.LEFT, padx=10, expand=True)
        
        # Speed Control (New Component)
        self.speed_control = SpeedControlWidget(control_frame, on_speed_change=self.set_speed_from_widget)
        self.speed_control.grid(row=2, column=0, columnspan=4, padx=5, pady=5, sticky="ew")
        
        # Sample Parameters Frame
        sample_frame = ttk.LabelFrame(control_frame, text="Sample Parameters", padding=5)
        sample_frame.grid(row=3, column=0, columnspan=2, padx=5, pady=5, sticky="ew")

        # Reference Widget
        self.reference_widget = ReferenceWidget(control_frame, on_value_change=self.set_reference_from_widget)
        self.reference_widget.grid(row=3, column=2, columnspan=2, padx=5, pady=5, sticky="ew")
        
        sample_content = ttk.Frame(sample_frame)
        sample_content.pack(fill=tk.X, expand=True, padx=5, pady=5)
        
        # Geometry Selection
        ttk.Label(sample_content, text="Geometry:").grid(row=0, column=0, padx=5, pady=2, sticky="e")
        self.geo_var = tk.StringVar(value="Manual Area")
        self.geo_combo = ttk.Combobox(sample_content, textvariable=self.geo_var, 
                                     values=["Manual Area", "Cylinder (Round)", "Rectangular (Flat)"],
                                     state="readonly", width=15)
        self.geo_combo.grid(row=0, column=1, padx=5, pady=2, sticky="w")
        self.geo_combo.bind('<<ComboboxSelected>>', self._update_geo_inputs)
        
        # Dynamic Input Frame
        self.geo_input_frame = ttk.Frame(sample_content)
        self.geo_input_frame.grid(row=1, column=0, columnspan=2, sticky="ew")
        
        # Variables for geometry inputs
        self.diameter_var = tk.StringVar(value="11.28") # ~100mm2
        self.width_var = tk.StringVar(value="10.0")
        self.thickness_var = tk.StringVar(value="10.0")
        
        # Container for different inputs
        self.manual_frame = ttk.Frame(self.geo_input_frame)
        self.cylinder_frame = ttk.Frame(self.geo_input_frame)
        self.rect_frame = ttk.Frame(self.geo_input_frame)
        
        # Manual Inputs
        area_label = ttk.Label(self.manual_frame, text="Area (mm²):")
        area_label.pack(side=tk.LEFT, padx=(5,2))
        CreateToolTip(area_label, "Luas penampang spesimen (mm²)")
        self.area_var = tk.StringVar(value=str(self.sample_area))
        self.control_buttons['area_entry'] = ttk.Entry(self.manual_frame, textvariable=self.area_var, width=10)
        self.control_buttons['area_entry'].pack(side=tk.LEFT, padx=2)
        
        # Cylinder Inputs
        d_label = ttk.Label(self.cylinder_frame, text="Diameter (mm):")
        d_label.pack(side=tk.LEFT, padx=(5,2))
        CreateToolTip(d_label, "Diameter pada bagian terkecil (Gauge Section)\nJangan gunakan diameter grip!")
        ttk.Entry(self.cylinder_frame, textvariable=self.diameter_var, width=10).pack(side=tk.LEFT, padx=2)
        
        # Rectangular Inputs
        w_label = ttk.Label(self.rect_frame, text="Width (mm):")
        w_label.pack(side=tk.LEFT, padx=(5,2))
        CreateToolTip(w_label, "Lebar pada bagian terkecil (Gauge Section)\nJangan gunakan lebar grip!")
        ttk.Entry(self.rect_frame, textvariable=self.width_var, width=8).pack(side=tk.LEFT, padx=2)
        
        t_label = ttk.Label(self.rect_frame, text="Thick (mm):")
        t_label.pack(side=tk.LEFT, padx=(5,2))
        CreateToolTip(t_label, "Ketebalan spesimen")
        ttk.Entry(self.rect_frame, textvariable=self.thickness_var, width=8).pack(side=tk.LEFT, padx=2)
        
        # Initial Length (Always visible)
        length_frame = ttk.Frame(sample_content)
        length_frame.grid(row=2, column=0, columnspan=2, sticky="ew", pady=(5,0))
        
        length_label = ttk.Label(length_frame, text="Initial Length (mm):")
        length_label.pack(side=tk.LEFT, padx=(25,2)) # Align roughly with above
        CreateToolTip(length_label, "Panjang awal spesimen (mm)\nJarak antara dua titik pengukuran")
        
        self.length_var = tk.StringVar(value=str(self.sample_length))
        self.control_buttons['length_entry'] = ttk.Entry(length_frame, textvariable=self.length_var, width=10)
        self.control_buttons['length_entry'].pack(side=tk.LEFT, padx=2)
        
        # Update Button
        self.control_buttons['update_sample'] = ttk.Button(sample_content, text="Update Params", 
                                                          command=self.update_sample_parameters, width=15)
        self.control_buttons['update_sample'].grid(row=3, column=0, columnspan=2, pady=10)

        # Initialize visibility
        self._update_geo_inputs()
        
        # Calibration Frame
        calib_frame = ttk.LabelFrame(control_frame, text="Calibration", padding=5)
        calib_frame.grid(row=4, column=0, columnspan=4, padx=5, pady=5, sticky="ew")
        
        calib_content = ttk.Frame(calib_frame)
        calib_content.pack(fill=tk.X, expand=True, padx=5, pady=5)
        
        ttk.Label(calib_content, text="Known Weight (g):").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        self.weight_var = tk.StringVar()
        self.control_buttons['weight_entry'] = ttk.Entry(calib_content, textvariable=self.weight_var, width=10)
        self.control_buttons['weight_entry'].grid(row=0, column=1, padx=5, pady=5, sticky="w")
        
        calib_buttons = ttk.Frame(calib_content)
        calib_buttons.grid(row=0, column=2, columnspan=2, padx=5, pady=5)
        
        self.control_buttons['calibrate'] = ttk.Button(calib_buttons, text="Calibrate", command=self.calibrate, width=10)
        self.control_buttons['calibrate'].pack(side=tk.LEFT, padx=5)
        
        self.control_buttons['tare'] = ttk.Button(calib_buttons, text="Tare", command=self.tare, width=10)
        self.control_buttons['tare'].pack(side=tk.LEFT, padx=5)
        
        # Test Control Frame
        test_control_frame = ttk.LabelFrame(control_frame, text="Test Controls", padding=5)
        test_control_frame.grid(row=5, column=0, columnspan=4, padx=5, pady=5, sticky="ew")
        
        control_btns = ttk.Frame(test_control_frame)
        control_btns.pack(fill=tk.X, expand=True, padx=5, pady=10)
        
        self.control_buttons['start'] = ttk.Button(control_btns, text="Start Test", command=self.start_test, width=10)
        self.control_buttons['start'].pack(side=tk.LEFT, padx=5, expand=True)
        
        self.control_buttons['stop'] = ttk.Button(control_btns, text="Stop Test", command=self.stop_test, width=10)
        self.control_buttons['stop'].pack(side=tk.LEFT, padx=5, expand=True)
        
        self.control_buttons['reset'] = ttk.Button(control_btns, text="Reset Test", command=self.reset_test, width=10)
        self.control_buttons['reset'].pack(side=tk.LEFT, padx=5, expand=True)
        
        self.control_buttons['save'] = ttk.Button(control_btns, text="Save Data", command=self.save_data, width=10)
        self.control_buttons['save'].pack(side=tk.LEFT, padx=5, expand=True)
        
        # Data Display Frame
        data_frame = ttk.LabelFrame(control_frame, text="Current Data", padding=5)
        data_frame.grid(row=6, column=0, columnspan=4, padx=5, pady=5, sticky="ew")
        
        # Current values display
        self.current_values = {
            'force': tk.StringVar(value="0.00 N"),
            'displacement': tk.StringVar(value="0.00 mm"),
            'stress': tk.StringVar(value="0.00 MPa"),
            'strain': tk.StringVar(value="0.00 %"),
            'voltage': tk.StringVar(value="0.00 V"),
            'resistance': tk.StringVar(value="0.00 Ω"),
            'weight': tk.StringVar(value="0.00 g")
        }
        
        # Configure style for larger font
        self.style.configure('Data.TLabel', font=('Segoe UI', 10))
        self.style.configure('DataValue.TLabel', font=('Segoe UI', 11, 'bold'))
        
        # Configure columns to share width
        for i in range(4):
            data_frame.columnconfigure(i, weight=1)

        # Force
        ttk.Label(data_frame, text="Force:", style='Data.TLabel').grid(row=0, column=0, padx=5, pady=(5,0), sticky="n")
        ttk.Label(data_frame, textvariable=self.current_values['force'], style='DataValue.TLabel').grid(row=1, column=0, padx=5, pady=(0,5), sticky="n")
        
        # Displacement
        ttk.Label(data_frame, text="Displacement:", style='Data.TLabel').grid(row=0, column=1, padx=5, pady=(5,0), sticky="n")
        ttk.Label(data_frame, textvariable=self.current_values['displacement'], style='DataValue.TLabel').grid(row=1, column=1, padx=5, pady=(0,5), sticky="n")
        
        # Voltage
        ttk.Label(data_frame, text="Voltage:", style='Data.TLabel').grid(row=0, column=2, padx=5, pady=(5,0), sticky="n")
        ttk.Label(data_frame, textvariable=self.current_values['voltage'], style='DataValue.TLabel').grid(row=1, column=2, padx=5, pady=(0,5), sticky="n")
        
        # Weight
        ttk.Label(data_frame, text="Weight:", style='Data.TLabel').grid(row=0, column=3, padx=5, pady=(5,0), sticky="n")
        ttk.Label(data_frame, textvariable=self.current_values['weight'], style='DataValue.TLabel').grid(row=1, column=3, padx=5, pady=(0,5), sticky="n")
        
        # Resistance
        ttk.Label(data_frame, text="Resistance:", style='Data.TLabel').grid(row=2, column=0, padx=5, pady=(5,0), sticky="n")
        ttk.Label(data_frame, textvariable=self.current_values['resistance'], style='DataValue.TLabel').grid(row=3, column=0, padx=5, pady=(0,5), sticky="n")
        
        # Stress
        ttk.Label(data_frame, text="Stress:", style='Data.TLabel').grid(row=2, column=1, padx=5, pady=(5,0), sticky="n")
        ttk.Label(data_frame, textvariable=self.current_values['stress'], style='DataValue.TLabel').grid(row=3, column=1, padx=5, pady=(0,5), sticky="n")
        
        # Strain
        ttk.Label(data_frame, text="Strain:", style='Data.TLabel').grid(row=2, column=2, padx=5, pady=(5,0), sticky="n")
        ttk.Label(data_frame, textvariable=self.current_values['strain'], style='DataValue.TLabel').grid(row=3, column=2, padx=5, pady=(0,5), sticky="n")
        
        # Peak Values Frame
        peak_frame = ttk.LabelFrame(control_frame, text="Result Test", padding=5)
        peak_frame.grid(row=7, column=0, columnspan=4, padx=5, pady=5, sticky="ew")
        
        # Configure columns to share width
        for i in range(3):
            peak_frame.columnconfigure(i, weight=1)
            
        self.peak_values = {
            'max_force': tk.StringVar(value="0.00 N"),
            'max_displacement': tk.StringVar(value="0.00 mm"),
            'max_resistance': tk.StringVar(value="0.00 Ω"),
            'max_stress': tk.StringVar(value="0.00 MPa"),
            'max_strain': tk.StringVar(value="0.00 %"),
            'max_weight': tk.StringVar(value="0.00 g"),
        }
        
        # Max Force
        ttk.Label(peak_frame, text="Max Force:", style='Data.TLabel').grid(row=0, column=0, padx=5, pady=(5,0), sticky="n")
        ttk.Label(peak_frame, textvariable=self.peak_values['max_force'], style='DataValue.TLabel').grid(row=1, column=0, padx=5, pady=(0,5), sticky="n")
        
        # Displacement On Peak Force
        ttk.Label(peak_frame, text="Displacement On Peak Force:", style='Data.TLabel').grid(row=0, column=1, padx=5, pady=(5,0), sticky="n")
        ttk.Label(peak_frame, textvariable=self.peak_values['max_displacement'], style='DataValue.TLabel').grid(row=1, column=1, padx=5, pady=(0,5), sticky="n")
        
        # Max Weight
        ttk.Label(peak_frame, text="Max Weight:", style='Data.TLabel').grid(row=0, column=2, padx=5, pady=(5,0), sticky="n")
        ttk.Label(peak_frame, textvariable=self.peak_values['max_weight'], style='DataValue.TLabel').grid(row=1, column=2, padx=5, pady=(0,5), sticky="n")
        
        # Max Stress
        ttk.Label(peak_frame, text="Max Stress:", style='Data.TLabel').grid(row=2, column=0, padx=5, pady=(5,0), sticky="n")
        ttk.Label(peak_frame, textvariable=self.peak_values['max_stress'], style='DataValue.TLabel').grid(row=3, column=0, padx=5, pady=(0,5), sticky="n")
        
        # Max Strain
        ttk.Label(peak_frame, text="Max Strain:", style='Data.TLabel').grid(row=2, column=1, padx=5, pady=(5,0), sticky="n")
        ttk.Label(peak_frame, textvariable=self.peak_values['max_strain'], style='DataValue.TLabel').grid(row=3, column=1, padx=5, pady=(0,5), sticky="n")
        
        # Max Resistance
        ttk.Label(peak_frame, text="Max Resistance:", style='Data.TLabel').grid(row=2, column=2, padx=5, pady=(5,0), sticky="n")
        ttk.Label(peak_frame, textvariable=self.peak_values['max_resistance'], style='DataValue.TLabel').grid(row=3, column=2, padx=5, pady=(0,5), sticky="n")
        
        # Chart Save Frame
        chart_frame = ttk.LabelFrame(control_frame, text="Export Data", padding=10)
        chart_frame.grid(row=8, column=0, columnspan=4, padx=5, pady=5, sticky="ew")
        
        # Configure grid columns for chart_frame
        chart_frame.columnconfigure(1, weight=1)
        
        # Row 0: Title & Page Settings
        settings_frame = ttk.Frame(chart_frame)
        settings_frame.grid(row=0, column=0, columnspan=3, sticky="ew", pady=(0, 5))
        settings_frame.columnconfigure(1, weight=1)
        
        ttk.Label(settings_frame, text="Title:").pack(side=tk.LEFT, padx=(0, 5))
        self.export_title_var = tk.StringVar(value="UTM Test Report")
        ttk.Entry(settings_frame, textvariable=self.export_title_var, width=20).pack(side=tk.LEFT, padx=(0, 10), fill=tk.X, expand=True)
        
        ttk.Label(settings_frame, text="Size:").pack(side=tk.LEFT, padx=(0, 5))
        self.export_page_size_var = tk.StringVar(value="A4")
        ttk.Combobox(settings_frame, textvariable=self.export_page_size_var, values=["A4", "Letter"], width=8, state="readonly").pack(side=tk.LEFT, padx=(0, 10))
        
        ttk.Label(settings_frame, text="Format:").pack(side=tk.LEFT, padx=(0, 5))
        self.export_orientation_var = tk.StringVar(value="Landscape")
        ttk.Combobox(settings_frame, textvariable=self.export_orientation_var, values=["Portrait", "Landscape"], width=10, state="readonly").pack(side=tk.LEFT)

        # Row 1: Folder Selection
        folder_frame = ttk.Frame(chart_frame)
        folder_frame.grid(row=1, column=0, columnspan=3, sticky="ew", pady=5)
        folder_frame.columnconfigure(1, weight=1)
        
        ttk.Label(folder_frame, text="Folder:").pack(side=tk.LEFT, padx=(0, 5))
        self.export_dir_var = tk.StringVar(value=os.getcwd())
        ttk.Entry(folder_frame, textvariable=self.export_dir_var).pack(side=tk.LEFT, padx=(0, 5), fill=tk.X, expand=True)
        ttk.Button(folder_frame, text="Browse", command=self.browse_export_dir, width=8).pack(side=tk.LEFT)
        
        # Row 2: Actions
        action_frame = ttk.Frame(chart_frame)
        action_frame.grid(row=2, column=0, columnspan=3, sticky="ew", pady=(5, 0))
        
        self.export_auto_save_var = tk.BooleanVar(value=False)
        ttk.Checkbutton(action_frame, text="Auto save after test", variable=self.export_auto_save_var).pack(side=tk.LEFT)
        
        ttk.Button(action_frame, text="Save Analysis PDF", command=lambda: self.save_analysis_pdf(use_dialog=not self.export_auto_save_var.get()), width=20).pack(side=tk.RIGHT)
        
        self.toggle_buttons_state(False)
        
    def setup_plots(self):
        # Get the main container (parent of control_frame)
        main_container = self.root.winfo_children()[0]
        
        # Create plot frame
        plot_frame = ttk.LabelFrame(main_container, text="Test Results", padding=10)
        plot_frame.grid(row=0, column=1, padx=10, pady=5, sticky="nsew")
        
        # Create matplotlib figure with improved styling
        plt.style.use('ggplot')
        self.fig, (self.ax1, self.ax2, self.ax3) = plt.subplots(3, 1, figsize=(10, 10), dpi=100, facecolor='#2e2e2e')
        self.fig.tight_layout(pad=3.0)
        
        # Configure plots with better styling
        self.ax1.set_title('Force vs Displacement', color='white', fontsize=12, fontweight='bold')
        self.ax1.set_xlabel('Displacement (mm)', color='white', fontsize=10)
        self.ax1.set_ylabel('Force (N)', color='white', fontsize=10)
        self.ax1.tick_params(colors='white')
        self.ax1.grid(True, linestyle='--', alpha=0.7)
        
        self.ax2.set_title('Stress vs Strain', color='white', fontsize=12, fontweight='bold')
        self.ax2.set_xlabel('Strain (%)', color='white', fontsize=10)
        self.ax2.set_ylabel('Stress (MPa)', color='white', fontsize=10)
        self.ax2.tick_params(colors='white')
        self.ax2.grid(True, linestyle='--', alpha=0.7)
        
        self.ax3.set_title('Resistance vs Strain', color='white', fontsize=12, fontweight='bold')
        self.ax3.set_xlabel('Strain (%)', color='white', fontsize=10)
        self.ax3.set_ylabel('Resistance (Ω)', color='white', fontsize=10)
        self.ax3.tick_params(colors='white')
        self.ax3.grid(True, linestyle='--', alpha=0.7)
        
        # Set white edge color for all plots
        for ax in [self.ax1, self.ax2, self.ax3]:
            for spine in ax.spines.values():
                spine.set_edgecolor('white')
        
        # Create lines with better colors
        self.line1, = self.ax1.plot([], [], lw=2, color=self.colors['graph1'])
        self.line2, = self.ax2.plot([], [], lw=2, color=self.colors['graph3'])
        self.line3, = self.ax3.plot([], [], lw=2, color=self.colors['graph2'])
        
        # Add canvas to plot frame
        self.canvas = FigureCanvasTkAgg(self.fig, master=plot_frame)
        self.canvas.get_tk_widget().pack(fill=tk.BOTH, expand=True)
        
        # Add status bar
        self.setup_status_bar(main_container)
        
    def refresh_ports(self):
        time.sleep(1)  # Tambah delay 1 detik
        ports = [port.device for port in serial.tools.list_ports.comports()]
        print("Available ports:")
        for port in serial.tools.list_ports.comports():
            print(f"Port: {port.device}, Desc: {port.description}, HW ID: {port.hwid}")
    
        self.port_combo['values'] = ports
        if ports:
            self.port_combo.set(ports[0])
            
    def set_speed_from_widget(self, value):
        """Callback for SpeedControlWidget"""
        cmd = f"d{value}"
        
        if self.serial_port and self.serial_port.is_open:
            try:
                self.serial_port.write(f"{cmd}\n".encode())
                print(f"Sent speed command: {cmd}")
                # Update status immediately (will be overwritten by serial response)
                self.status_vars['speed'].set(f"Speed: {value}")
            except Exception as e:
                tk.messagebox.showerror("Error", f"Failed to send speed command: {e}")
        else:
            tk.messagebox.showinfo("Info", f"Speed set to {value}. Connect serial to send.")

    def set_reference_from_widget(self, value):
        """Callback from ReferenceWidget"""
        # Format value to remove .0 if integer
        if value == int(value):
             val_str = str(int(value))
        else:
             val_str = str(value)
             
        cmd = f"rref {val_str}"
        
        if self.serial_port and self.serial_port.is_open:
            try:
                self.serial_port.write(f"{cmd}\n".encode())
                print(f"Sent reference command: {cmd}")
                self.reference_widget.update_rref_display(value)
            except Exception as e:
                tk.messagebox.showerror("Error", f"Failed to send reference command: {e}")
        else:
             # Just for feedback if not connected
             if value >= 1000:
                display_val = f"{value/1000:g}k"
             else:
                display_val = str(value)
             tk.messagebox.showinfo("Info", f"Reference set to {display_val} ohm. Connect serial to send.")

    def toggle_connection(self):
        if self.serial_port is None:
            try:
                self.serial_port = serial.Serial(
                    port=self.port_var.get(),
                    baudrate=int(self.baud_var.get()),
                    timeout=1,
                    write_timeout=1
                )
                self.connect_btn.config(text="Disconnect")
                self.toggle_buttons_state(True)
                self.status_vars['connection'].set("Connected")
                self.connection_label.configure(foreground=self.colors['success'])
                
                # Start Serial Monitor Thread
                threading.Thread(target=self.serial_read_loop, daemon=True).start()
                
            except Exception as e:
                tk.messagebox.showerror("Error", f"Failed to connect to port: {str(e)}")
                self.status_vars['connection'].set("Connection Failed")
                self.connection_label.configure(foreground=self.colors['danger'])
        else:
            self.serial_port.close()
            self.serial_port = None
            self.connect_btn.config(text="Connect")
            self.toggle_buttons_state(False)
            self.status_vars['connection'].set("Not Connected")
            self.connection_label.configure(foreground="")  # Reset to default color
            
    def set_mode(self, mode):
        if self.serial_port:
            command = 'b' if mode == "Compression" else 'f'
            self.serial_port.write(f"{command}\n".encode())
            tk.messagebox.showinfo("Mode Set", f"Mode set to {mode}")
            self.test_mode = mode
            self.status_vars['mode'].set(mode)
            self.mode_label.configure(foreground=self.colors['info'])
            
    def calibrate(self):
        if self.serial_port:
            calibration_value_str = self.weight_var.get()
            if not calibration_value_str:
                tk.messagebox.showwarning("Warning", "Calibration input cannot be empty.")
                return
            try:
                value = float(calibration_value_str)
                command = f"w {value}\n"
                self.serial_port.write(command.encode())
                tk.messagebox.showinfo("Calibration", f"Sent calibration value: {value}")
                # Tidak menonaktifkan tombol mode
            except ValueError:
                tk.messagebox.showerror("Error", "Invalid calibration value. Please enter a number.")
            
    def tare(self):
        if self.serial_port:
            self.serial_port.write(b"t\n")
            # Tidak menonaktifkan tombol mode

            
    def start_test(self):
        if not hasattr(self, 'test_mode') or not self.test_mode:
            messagebox.showwarning("Test Mode Error", "Please select a test mode (Tension or Compression) before starting.")
            return
            
        if self.serial_port:
            self.is_collecting = True
            self.serial_port.write(b"1\n")
            # Disable other buttons during test
            self.toggle_buttons_state(False)
            # Enable stop and reset buttons when test starts
            if 'stop' in self.control_buttons:
                self.control_buttons['stop'].config(state=tk.NORMAL)
            if 'reset' in self.control_buttons:
                self.control_buttons['reset'].config(state=tk.NORMAL)
            
            # Update status
            self.status_vars['test_status'].set("Running")
            self.status_label.configure(foreground=self.colors['success'])
            
            # Thread is already running from connection
            # threading.Thread(target=self.collect_data, daemon=True).start()

    def stop_test(self):
        if self.serial_port:
            self.is_collecting = False
            self.serial_port.write(b"s\n")
            self.toggle_buttons_state(True)
            if 'reset' in self.control_buttons:
                self.control_buttons['reset'].config(state=tk.NORMAL)
            if 'start' in self.control_buttons:
                self.control_buttons['start'].config(state=tk.NORMAL)
            if 'compression_mode' in self.control_buttons:
                self.control_buttons['compression_mode'].config(state=tk.NORMAL)
            if 'tension_mode' in self.control_buttons:
                self.control_buttons['tension_mode'].config(state=tk.NORMAL)
            if 'calibrate' in self.control_buttons:
                self.control_buttons['calibrate'].config(state=tk.NORMAL)
            if 'tare' in self.control_buttons:
                self.control_buttons['tare'].config(state=tk.NORMAL)
            if 'weight_entry' in self.control_buttons:
                self.control_buttons['weight_entry'].config(state=tk.NORMAL)
            # Update status
            self.status_vars['test_status'].set("Stopped")
            self.status_label.configure(foreground=self.colors['warning'])

            
    def toggle_buttons_state(self, enabled):
        """Enable/disable control buttons based on connection status"""
        for name, button in self.control_buttons.items():
            if name not in ['connect', 'refresh_ports']:
                button.config(state=tk.NORMAL if enabled else tk.DISABLED)
        
        # Special handling for connect and refresh_ports buttons
        self.connect_btn.config(state=tk.NORMAL)
        self.control_buttons['refresh_ports'].config(state=tk.NORMAL)
        
        # Always disable stop button until test is started
        if 'stop' in self.control_buttons:
            self.control_buttons['stop'].config(state=tk.DISABLED)

        # Disable mode selection buttons if not enabled
        if not enabled:
            if 'compression_mode' in self.control_buttons:
                self.control_buttons['compression_mode'].config(state=tk.DISABLED)
            if 'tension_mode' in self.control_buttons:
                self.control_buttons['tension_mode'].config(state=tk.DISABLED)
                
    def reset_test(self):
        if self.serial_port:
            if self.is_collecting:
                self.serial_port.write(b"s\n")
                self.is_collecting = False
            self.serial_port.write(b"r\n")
            time.sleep(0.1)
            
        # Clear data for new test
        self.data = {
            'time': [],
            'mass': [],
            'displacement': [],
            'voltage': [],
            'resistance': [],
            'force': [],
            'stress': [],
            'strain': []
        }
        self.update_plots() # Update plots to clear them
        
        # Reset current values display
        self.current_values['force'].set("0.00 N")
        self.current_values['displacement'].set("0.00 mm")
        self.current_values['stress'].set("0.00 MPa")
        self.current_values['strain'].set("0.00 %")
        self.current_values['voltage'].set("0.00 V")
        self.current_values['resistance'].set("0.00 Ω")
        self.current_values['weight'].set("0.00 g")
        
        # Reset peak values display
        self.peak_values['max_force'].set("0.00 N")
        self.peak_values['max_displacement'].set("0.00 mm")
        self.peak_values['max_stress'].set("0.00 MPa")
        self.peak_values['max_strain'].set("0.00 %")
        self.peak_values['max_weight'].set("0.00 g")
        self.peak_values['max_resistance'].set("0.00 Ω")
        
        # Reset sample count
        self.status_vars['samples'].set("Samples: 0")

        if 'start' in self.control_buttons:
            self.control_buttons['start'].config(state=tk.NORMAL)
        # Re-enable mode selection buttons
        if 'compression_mode' in self.control_buttons:
            self.control_buttons['compression_mode'].config(state=tk.NORMAL)
        if 'tension_mode' in self.control_buttons:
            self.control_buttons['tension_mode'].config(state=tk.NORMAL)
        if 'calibrate' in self.control_buttons:
            self.control_buttons['calibrate'].config(state=tk.NORMAL)
        if 'tare' in self.control_buttons:
            self.control_buttons['tare'].config(state=tk.NORMAL)
        if 'weight_entry' in self.control_buttons:
            self.control_buttons['weight_entry'].config(state=tk.NORMAL)
            
        # Update status
        self.status_vars['test_status'].set("Ready")
        self.status_label.configure(foreground="")  # Reset to default color
            
    def setup_status_bar(self, parent):
        # Create status bar frame
        status_frame = ttk.Frame(parent)
        status_frame.grid(row=1, column=0, columnspan=2, sticky="ew", padx=10, pady=5)
        
        # Status indicators
        self.status_vars = {
            'connection': tk.StringVar(value="Not Connected"),
            'mode': tk.StringVar(value="No Mode Selected"),
            'test_status': tk.StringVar(value="Ready"),
            'samples': tk.StringVar(value="Samples: 0")
        }
        
        # Create status indicators
        ttk.Label(status_frame, text="Connection:").pack(side=tk.LEFT, padx=(5, 0))
        self.connection_label = ttk.Label(status_frame, textvariable=self.status_vars['connection'])
        self.connection_label.pack(side=tk.LEFT, padx=(2, 10))
        
        ttk.Label(status_frame, text="Mode:").pack(side=tk.LEFT, padx=(5, 0))
        self.mode_label = ttk.Label(status_frame, textvariable=self.status_vars['mode'])
        self.mode_label.pack(side=tk.LEFT, padx=(2, 10))
        
        ttk.Label(status_frame, text="Status:").pack(side=tk.LEFT, padx=(5, 0))
        self.status_label = ttk.Label(status_frame, textvariable=self.status_vars['test_status'])
        self.status_label.pack(side=tk.LEFT, padx=(2, 10))
        
        # Speed Info
        self.status_vars['speed'] = tk.StringVar(value="Speed: 0")
        ttk.Label(status_frame, textvariable=self.status_vars['speed']).pack(side=tk.LEFT, padx=(10, 10))

        ttk.Label(status_frame, textvariable=self.status_vars['samples']).pack(side=tk.RIGHT, padx=10)

    # ==========================================
    # DOCUMENTATION: SERIAL INPUT PARSER
    # ==========================================
    # Format input: "d[000-1500]"
    # Range nilai: 0-1500
    # Level Kecepatan:
    # - Level 1: 500
    # - Level 2: 700
    # - Level 3: 1000
    # - Level 4: 1500
    #
    # Contoh valid: "d700", "d1000", "d1500"
    # Respon valid: "Kecepatan diatur ke: [nilai]"
    # Respon error: "Format tidak valid. Gunakan: d[000-1500]"
    #
    # Batasan sistem:
    # - Input 4-5 karakter (d + 3-4 digit)
    # - Case sensitive ('d' kecil)
    # - Tidak boleh mengganggu proses data collecting
    # ==========================================
    def process_serial_input(self, line):
        """
        Memproses input serial untuk pengaturan kecepatan dan reference.
        """
        if not line:
            return False

        # Handle Speed Command (d...)
        if line.startswith('d'):
            # Validasi Panjang (d + 3 sampai 4 digit)
            if len(line) < 4 or len(line) > 5:
                self.send_serial_error("Format tidak valid. Gunakan: d[000-1500]")
                return True

            # Validasi Numerik
            try:
                speed_val = int(line[1:])
            except ValueError:
                self.send_serial_error("Format tidak valid. Gunakan: d[000-1500]")
                return True

            # Validasi Range
            if 0 <= speed_val <= 1500:
                self.set_speed(speed_val)
            else:
                self.send_serial_error("Format tidak valid. Gunakan: d[000-1500]")
            return True
            
        # Handle Reference Command (rref ...)
        elif line.startswith('rref'):
            parts = line.split()
            if len(parts) != 2:
                self.send_serial_error("Format tidak valid. Gunakan: rref <nilai>")
                return True
                
            try:
                # Parse 'k' if present
                val_str = parts[1].lower()
                if 'k' in val_str:
                    val = float(val_str.replace('k', '')) * 1000
                else:
                    val = float(val_str)
                    
                if 1000 <= val <= 2000000: # Batas dinaikkan ke 2 Juta Ohm
                    # Update GUI widget
                    self.reference_widget.set_value(val)
                    
                    # Send confirmation back to serial
                    if val >= 1000000:
                        display_val = f"{val/1000000:g}M" # Format untuk Mega Ohm
                    elif val >= 1000:
                        display_val = f"{val/1000:g}k"
                    else:
                        display_val = str(val)
                        
                    msg = f"Reference Value set to: {display_val} ohm"
                    if self.serial_port and self.serial_port.is_open:
                        self.serial_port.write(f"{msg}\n".encode())
                        print(msg)
                else:
                    self.send_serial_error("Nilai harus antara 1k-2M oh")
                    
            except ValueError:
                self.send_serial_error("Nilai reference tidak valid")
            return True
            
        return False

    def send_serial_error(self, msg):
        if self.serial_port and self.serial_port.is_open:
            try:
                self.serial_port.write(f"{msg}\n".encode())
            except Exception as e:
                print(f"Serial write error: {e}")

    def set_speed(self, value):
        """
        Mengatur kecepatan sistem dan update UI.
        """
        # Update UI (Real-time)
        self.status_vars['speed'].set(f"Kecepatan: {value}")
        
        # Kirim konfirmasi
        if self.serial_port and self.serial_port.is_open:
            try:
                msg = f"Kecepatan diatur ke: {value}"
                self.serial_port.write(f"{msg}\n".encode())
                print(msg) # Log to console
            except Exception as e:
                print(f"Serial write error: {e}")

    def serial_read_loop(self):
        """
        Main loop for reading serial data. 
        
        Data Display Logic:
        1. Live Monitoring (Always Active):
           - Parses serial data immediately when available.
           - Updates 'Current Data' (numerical values) in real-time.
           - Allows user to monitor sensors before starting test (e.g. for taring).
           
        2. Test Recording (Active only when is_collecting=True):
           - Triggered by 'Start Test' button.
           - Appends data to history arrays.
           - Updates Charts and Peak Values.
           - Stops updating charts/history when 'Stop Test' is clicked.
        """
        print("Serial monitor thread started")
        while self.serial_port and self.serial_port.is_open:
            try:
                if self.serial_port.in_waiting:
                    line = self.serial_port.readline().decode(errors='ignore').strip()
                    
                    # 1. Cek Command Kecepatan/Reference
                    if self.process_serial_input(line):
                        continue
                        
                    # 2. Parse Data (Always parse to enable live monitoring)
                    mass_val = disp_val = volt_val = res_val = rref_val = None
                    
                    if line.startswith(';'):  # Standard format
                        try:
                            parts = line.split(';')
                            if len(parts) >= 5: 
                                _, mass, disp, volt, res = parts[:5]
                                mass_val = float(mass)
                                disp_val = float(disp)
                                volt_val = float(volt)
                                res_val = float(res)
                        except Exception as e:
                            print(f"Error parsing standard format data: {e}")
                                
                    elif "Pos:" in line or line.startswith("P:"): # ESP32 format
                        try:
                            parsed = self._parse_esp32_line(line)
                            if parsed.get('disp') is not None:
                                mass_val = parsed.get('mass', 0.0)
                                disp_val = parsed.get('disp', 0.0)
                                volt_val = parsed.get('volt', 0.0)
                                res_val = parsed.get('res', 0.0)
                                rref_val = parsed.get('rref') # Can be None
                        except Exception as e:
                            print(f"Error parsing new ESP32 format data: {e}")

                    # 3. Process Valid Data
                    if mass_val is not None:
                        # Calculate physical values
                        force_val = (mass_val / 1000.0) * 9.80665
                        stress_val = (force_val / self.sample_area)  # Result in MPa (N/mm^2)
                        strain_val = (disp_val / self.sample_length) * 100
                        
                        # Update Live Display (ALWAYS)
                        self.update_live_readings(mass_val, disp_val, volt_val, res_val, force_val, stress_val, strain_val)
                        
                        # Update Rref Display if available
                        if rref_val is not None:
                            self.reference_widget.update_rref_display(rref_val)

                        # Record Data (ONLY IF COLLECTING)
                        if self.is_collecting:
                            self.record_test_data(mass_val, disp_val, volt_val, res_val, force_val, stress_val, strain_val)
                            
            except Exception as e:
                print(f"Error reading serial port: {e}")
                time.sleep(0.1)
            
            # Prevent CPU hogging
            time.sleep(0.001)
        print("Serial monitor thread stopped")

    def collect_data(self):
        # Deprecated: use serial_read_loop instead
        pass
                
    def update_live_readings(self, mass_val, disp_val, volt_val, res_val, force_val, stress_val, strain_val):
        """
        Updates the numerical display with current values.
        This runs continuously regardless of test state.
        """
        self.current_values['force'].set(f"{force_val:.2f} N")
        self.current_values['displacement'].set(f"{disp_val:.2f} mm")
        self.current_values['stress'].set(f"{stress_val:.2f} MPa")
        self.current_values['strain'].set(f"{strain_val:.2f} %")
        self.current_values['voltage'].set(f"{volt_val:.3f} V")
        self.current_values['resistance'].set(self.format_resistance(res_val))
        self.current_values['weight'].set(f"{mass_val:.1f} g")

    def record_test_data(self, mass_val, disp_val, volt_val, res_val, force_val, stress_val, strain_val):
        """
        Records data to arrays and updates plots/peaks.
        This runs only during active testing.
        """
        # Store all data
        self.data['time'].append(time.time())
        self.data['mass'].append(mass_val)
        self.data['displacement'].append(disp_val)
        self.data['voltage'].append(volt_val)
        self.data['resistance'].append(res_val)
        self.data['force'].append(force_val)
        self.data['stress'].append(stress_val)
        self.data['strain'].append(strain_val)
        
        # Update peak values
        if len(self.data['force']) > 0:
            peak_force = max(self.data['force'])
            idx = self.data['force'].index(peak_force)
            peak_disp = self.data['displacement'][idx] if idx < len(self.data['displacement']) else 0.0
            peak_weight = self.data['mass'][idx] if idx < len(self.data['mass']) else 0.0
            self.peak_time = (self.data['time'][idx] - self.data['time'][0]) if len(self.data['time']) > 0 else 0.0
            self.peak_values['max_force'].set(f"{peak_force:.2f} N")
            self.peak_values['max_displacement'].set(f"{peak_disp:.2f} mm")
            self.peak_values['max_weight'].set(f"{peak_weight:.1f} g")
            self.peak_values['max_resistance'].set(self.format_resistance(max(self.data['resistance'])))
            self.peak_values['max_stress'].set(f"{max(self.data['stress']):.2f} MPa")
            
            # --- New Max Strain Calculation ---
            try:
                # 1. Identifikasi titik peak stress
                if not self.data['stress']:
                     raise ValueError("No stress data")
                
                peak_stress = max(self.data['stress'])
                peak_stress_idx = self.data['stress'].index(peak_stress)
                
                # 2. Ukur jarak/perpanjangan material saat mencapai peak stress
                if peak_stress_idx < len(self.data['displacement']):
                    dist_at_peak = self.data['displacement'][peak_stress_idx]
                else:
                    dist_at_peak = 0.0
                    
                # 3. Ambil nilai panjang awal material
                initial_len = self.sample_length
                
                # 5. Validasi data
                if initial_len <= 0:
                    calc_strain = 0.0
                elif dist_at_peak < 0:
                    # Handle negative displacement (noise?)
                    calc_strain = 0.0
                else:
                    # 4. Hitung max strain: (dist_at_peak / initial_len) * 100
                    # Note: dist_at_peak is extension (delta L), so strain = delta L / L0
                    calc_strain = (dist_at_peak / initial_len) * 100
                    
                self.peak_values['max_strain'].set(f"{calc_strain:.2f} %")
                
            except Exception as e:
                # 6. Error handling
                print(f"Error calculating max strain: {e}")
                self.peak_values['max_strain'].set("Error")
            # ----------------------------------
        
        # Update sample count
        self.status_vars['samples'].set(f"Samples: {len(self.data['time'])}")
        
        #self.update_plots()
        
    def process_data(self, mass_val, disp_val, volt_val, res_val):
        # Legacy wrapper for backward compatibility if needed
        # Calculate force, stress, and strain
        force_val = (mass_val / 1000.0) * 9.80665
        stress_val = (force_val / self.sample_area) * 1_000_000
        strain_val = (disp_val / self.sample_length) * 100
        
        self.update_live_readings(mass_val, disp_val, volt_val, res_val, force_val, stress_val, strain_val)
        self.record_test_data(mass_val, disp_val, volt_val, res_val, force_val, stress_val, strain_val)
        
    def update_plots(self):
        # Update Force vs Displacement plot
        self.line1.set_data(self.data['displacement'], self.data['force'])
        self.ax1.relim()
        self.ax1.autoscale_view()
        
        # Update Stress vs Strain plot
        self.line2.set_data(self.data['strain'], self.data['stress'])
        self.ax2.relim()
        self.ax2.autoscale_view()
        
        # Update Resistance vs Strain plot
        self.line3.set_data(self.data['strain'], self.data['resistance'])
        self.ax3.relim()
        self.ax3.autoscale_view()
        
        self.canvas.draw()
    
    def _parse_esp32_line(self, line):
        result = {}
        # Displacement: Matches P: or Pos:
        m = re.search(r"(?:Pos|P):\s*([-+]?\d*\.?\d+)", line)
        if m:
            result['disp'] = float(m.group(1))
            
        # Weight/Mass: Matches W:
        m = re.search(r"W:\s*([-+]?\d*\.?\d+)", line)
        if m:
            result['mass'] = float(m.group(1))
            
        # Voltage: Matches V:
        m = re.search(r"V:\s*([-+]?\d*\.?\d+)", line)
        if m:
            result['volt'] = float(m.group(1))
            
        # Resistance: Matches Rx: or R:
        m = re.search(r"(?:Rx|R):\s*([-+]?\d*\.?\d+)", line)
        if m:
            result['res'] = float(m.group(1))
            
        # Rref: Matches Rref:
        m = re.search(r"Rref:\s*([-+]?\d*\.?\d+)", line)
        if m:
            result['rref'] = float(m.group(1))

        return result
        
    
    def save_data(self):
        if len(self.data['time']) > 0:
            # Create DataFrame with all data including stress and strain
            df = pd.DataFrame({
                'Time': self.data['time'],
                'Mass (g)': self.data['mass'],
                'Displacement (mm)': self.data['displacement'],
                'Force (N)': self.data['force'],
                'Stress (MPa)': self.data['stress'],
                'Strain (%)': self.data['strain'],
                'Voltage (V)': self.data['voltage'],
                'Resistance (Ω)': self.data['resistance']
            })
            
            # Ask for save location and filename
            filename = tk.filedialog.asksaveasfilename(
                defaultextension=".csv",
                filetypes=[("CSV files", "*.csv"), ("All files", "*.*")],
                initialfile=f"utm_test_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            )
            
            if filename:  # If user didn't cancel
                # Simpan data dengan setiap parameter dalam kolom terpisah
                df.to_csv(filename, index=False)
                tk.messagebox.showinfo("Success", f"Data saved to {filename}\n\nData disimpan dengan format kolom terpisah untuk setiap parameter (Mass, Displacement, Force, Stress, Strain, Voltage, Resistance).")

    # Fungsi ikon dihapus

    def _update_geo_inputs(self, event=None):
        """Update visibility of geometry inputs based on selection"""
        mode = self.geo_var.get()
        
        # Hide all first
        self.manual_frame.pack_forget()
        self.cylinder_frame.pack_forget()
        self.rect_frame.pack_forget()
        
        if mode == "Manual Area":
            self.manual_frame.pack(fill=tk.X, pady=2)
        elif mode == "Cylinder (Round)":
            self.cylinder_frame.pack(fill=tk.X, pady=2)
        elif mode == "Rectangular (Flat)":
            self.rect_frame.pack(fill=tk.X, pady=2)

    def update_sample_parameters(self):
        try:
            # 1. Calculate Area based on Geometry Mode
            mode = self.geo_var.get()
            calculated_area = 0.0
            
            if mode == "Manual Area":
                calculated_area = float(self.area_var.get())
                
            elif mode == "Cylinder (Round)":
                d = float(self.diameter_var.get())
                if d <= 0: raise ValueError("Diameter must be positive")
                # Area = pi * r^2 = pi * (d/2)^2
                calculated_area = math.pi * ((d / 2.0) ** 2)
                # Update the manual area var for display/reference
                self.area_var.set(f"{calculated_area:.2f}")
                
            elif mode == "Rectangular (Flat)":
                w = float(self.width_var.get())
                t = float(self.thickness_var.get())
                if w <= 0 or t <= 0: raise ValueError("Width/Thickness must be positive")
                calculated_area = w * t
                self.area_var.set(f"{calculated_area:.2f}")
            
            new_area = calculated_area
            new_length = float(self.length_var.get())
            
            if new_area <= 0: raise ValueError("Area must be positive")
            if new_length <= 0: raise ValueError("Length must be positive")

            # Update sample parameters
            self.sample_area = new_area
            self.sample_length = new_length
            
            # Show confirmation message
            geo_info = f"Geometry: {mode}\n"
            if mode == "Cylinder (Round)":
                geo_info += f"Diameter: {self.diameter_var.get()} mm\n"
            elif mode == "Rectangular (Flat)":
                geo_info += f"Size: {self.width_var.get()} x {self.thickness_var.get()} mm\n"
                
            tk.messagebox.showinfo("Parameters Updated", 
                                  f"{geo_info}\nCross-sectional Area: {new_area:.2f} mm²\nInitial Length: {new_length} mm\n\nNote: Stress = Force / Area")
            
            # If there's data, recalculate stress and strain
            if len(self.data['force']) > 0:
                # Recalculate stress and strain with new parameters
                # Stress (MPa) = Force (N) / Area (mm^2)
                self.data['stress'] = [(force / self.sample_area) for force in self.data['force']]
                self.data['strain'] = [(disp / self.sample_length) * 100 for disp in self.data['displacement']]
                
                # Update plots with new calculations
                self.update_plots()
                tk.messagebox.showinfo("Recalculation Complete", "Stress and strain values have been recalculated.")
        except ValueError as e:
            tk.messagebox.showerror("Input Error", f"Invalid input: {str(e)}\nPlease check your numeric values.")


    def save_chart_pdf(self, use_dialog=None):
        if len(self.data['time']) == 0:
            tk.messagebox.showwarning("Warning", "No data to save. Please run a test first.")
            return
        try:
            from reportlab.lib.pagesizes import A4, LETTER, landscape, portrait
            from reportlab.lib.units import inch
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib import colors
        except ImportError:
            import subprocess
            import sys
            subprocess.check_call([sys.executable, "-m", "pip", "install", "reportlab"])
            from reportlab.lib.pagesizes import A4, LETTER, landscape, portrait
            from reportlab.lib.units import inch
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib import colors
        title = self.export_title_var.get() if hasattr(self, 'export_title_var') else "UTM Test Report"
        page_size_name = self.export_page_size_var.get() if hasattr(self, 'export_page_size_var') else "A4"
        orientation_name = self.export_orientation_var.get() if hasattr(self, 'export_orientation_var') else "Landscape"
        base_size = A4 if page_size_name == "A4" else LETTER
        pagesize = landscape(base_size) if orientation_name == "Landscape" else portrait(base_size)
        left_margin = 0.75*inch
        right_margin = 0.75*inch
        top_margin = 0.75*inch
        bottom_margin = 0.75*inch
        timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        if use_dialog is None:
            use_dialog = not (hasattr(self, 'export_auto_save_var') and self.export_auto_save_var.get())
        if use_dialog:
            filename = tk.filedialog.asksaveasfilename(
                defaultextension=".pdf",
                filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
                initialfile=f"utm_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
            )
            if not filename:
                return
        else:
            base_dir = self.export_dir_var.get() if hasattr(self, 'export_dir_var') else os.getcwd()
            if not base_dir:
                base_dir = os.getcwd()
            os.makedirs(base_dir, exist_ok=True)
            filename = os.path.join(base_dir, f"utm_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf")
        doc = SimpleDocTemplate(
            filename,
            pagesize=pagesize,
            leftMargin=left_margin,
            rightMargin=right_margin,
            topMargin=top_margin,
            bottomMargin=bottom_margin
        )
        story = []
        styles = getSampleStyleSheet()
        title_style = ParagraphStyle(
            'CustomTitle',
            parent=styles['Heading1'],
            fontSize=22,
            textColor=colors.HexColor('#007bff'),
            alignment=1
        )
        meta_style = ParagraphStyle(
            'Meta',
            parent=styles['Normal'],
            fontSize=10,
            textColor=colors.black,
            alignment=1
        )
        story.append(Paragraph(title, title_style))
        story.append(Paragraph(f"Generated: {timestamp}", meta_style))
        story.append(Spacer(1, 0.2*inch))
        page_w, page_h = pagesize
        usable_w = page_w - left_margin - right_margin
        usable_h = page_h - top_margin - bottom_margin
        fig_h_in = max((usable_h/inch)*0.8, 6)
        fig_w_in = usable_w/inch
        img_path = f"{os.path.splitext(filename)[0]}_chart.png"
        self._save_export_figure(img_path, fig_w_in, fig_h_in*1.5, dpi=300)
        img = Image(img_path, width=usable_w, height=fig_h_in*inch)
        story.append(img)
        story.append(Spacer(1, 0.25*inch))
        peak_data = [
            ['Parameter', 'Value'],
            ['Max Force', self.peak_values['max_force'].get()],
            ['Displacement @ Peak Force', self.peak_values['max_displacement'].get()],
            ['Max Resistance', self.peak_values['max_resistance'].get()],
            ['Max Stress', self.peak_values['max_stress'].get()],
            ['Max Strain', self.peak_values['max_strain'].get()],
        ]
        peak_table = Table(peak_data)
        peak_table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#007bff')),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 12),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 10),
            ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#f2f2f2')),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#cccccc')),
            ('FONTSIZE', (0, 1), (-1, -1), 10),
        ]))
        story.append(peak_table)
        def on_page(canvas, doc):
            canvas.setTitle(title)
        doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
        if os.path.exists(img_path):
            os.remove(img_path)
        tk.messagebox.showinfo("Success", f"Chart saved to {filename}")

    def browse_export_dir(self):
        d = filedialog.askdirectory(initialdir=self.export_dir_var.get() if hasattr(self, 'export_dir_var') else os.getcwd())
        if d:
            self.export_dir_var.set(d)

    def _save_export_figure(self, img_path, width_in, height_in, dpi=300):
        from matplotlib.figure import Figure
        from matplotlib.backends.backend_agg import FigureCanvasAgg as FigureCanvas
        fig = Figure(figsize=(width_in, height_in), dpi=dpi, facecolor='white')
        ax1 = fig.add_subplot(3, 1, 1)
        ax2 = fig.add_subplot(3, 1, 2)
        ax3 = fig.add_subplot(3, 1, 3)
        ax1.plot(self.data['displacement'], self.data['force'], lw=2, color=self.colors['graph1'], label='Force vs Displacement')
        ax2.plot(self.data['strain'], self.data['stress'], lw=2, color=self.colors['graph3'], label='Stress vs Strain')
        ax3.plot(self.data['strain'], self.data['resistance'], lw=2, color=self.colors['graph2'], label='Resistance vs Strain')
        ax1.set_title('Force vs Displacement', fontsize=12)
        ax1.set_xlabel('Displacement (mm)', fontsize=10)
        ax1.set_ylabel('Force (N)', fontsize=10)
        ax2.set_title('Stress vs Strain', fontsize=12)
        ax2.set_xlabel('Strain (%)', fontsize=10)
        ax2.set_ylabel('Stress (Pa)', fontsize=10)
        ax3.set_title('Resistance vs Strain', fontsize=12)
        ax3.set_xlabel('Strain (%)', fontsize=10)
        ax3.set_ylabel('Resistance (Ω)', fontsize=10)
        for ax in [ax1, ax2, ax3]:
            ax.grid(True, linestyle='--', alpha=0.5)
            ax.legend(loc='best', fontsize=9)
        if len(self.data['force']) > 0:
            peak_force = max(self.data['force'])
            idx = self.data['force'].index(peak_force)
            peak_disp = self.data['displacement'][idx] if idx < len(self.data['displacement']) else 0.0
            t0 = self.data['time'][0] if len(self.data['time'])>0 else 0.0
            peak_t = (self.data['time'][idx]-t0) if idx < len(self.data['time']) else 0.0
            ax1.axhline(peak_force, linestyle='--', color='gray', linewidth=1)
            ax1.axvline(peak_disp, linestyle='--', color='gray', linewidth=1)
            ax1.plot([peak_disp], [peak_force], marker='o', color='black')
            ax1.text(peak_disp, peak_force, f"t={peak_t:.2f}s\nF={peak_force:.2f} N", fontsize=9, ha='left', va='bottom')
        fig.tight_layout(pad=1.2)
        canvas = FigureCanvas(fig)
        fig.savefig(img_path, dpi=dpi, bbox_inches='tight')

    def save_analysis_pdf(self, use_dialog=None):
        """
        Save analysis PDF with specific test data:
        - Cross-sectional area (mm²)
        - Initial length (mm)
        - Displacement at peak force (mm)
        - Maximum force (N)
        - Maximum stress (MPa)
        - Maximum strain (unitless)
        """
        if len(self.data['time']) == 0:
            tk.messagebox.showwarning("Warning", "No data to save. Please run a test first.")
            return
        
        try:
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.units import cm
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageBreak
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib import colors
        except ImportError:
            import subprocess
            import sys
            subprocess.check_call([sys.executable, "-m", "pip", "install", "reportlab"])
            from reportlab.lib.pagesizes import A4
            from reportlab.lib.units import cm
            from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer, Image, PageBreak
            from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
            from reportlab.lib import colors
        
        
        try:
            # Get title and timestamp
            title = self.export_title_var.get() if hasattr(self, 'export_title_var') else "UTM Test Analysis Report"
            timestamp = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            
            # Determine filename
            if use_dialog is None:
                use_dialog = not (hasattr(self, 'export_auto_save_var') and self.export_auto_save_var.get())
            
            if use_dialog:
                filename = tk.filedialog.asksaveasfilename(
                    defaultextension=".pdf",
                    filetypes=[("PDF files", "*.pdf"), ("All files", "*.*")],
                    initialfile=f"utm_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
                )
                if not filename:
                    return
            else:
                base_dir = self.export_dir_var.get() if hasattr(self, 'export_dir_var') else os.getcwd()
                os.makedirs(base_dir, exist_ok=True)
                filename = os.path.join(base_dir, f"utm_analysis_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf")
            
            # Calculate required values
            if len(self.data['force']) > 0 and len(self.data['stress']) > 0:
                # Use Peak Stress as requested
                max_stress_val = max(self.data['stress'])
                max_stress_idx = self.data['stress'].index(max_stress_val)
                
                max_force = self.data['force'][max_stress_idx] if max_stress_idx < len(self.data['force']) else 0.0
                
                # Displacement at Peak Stress
                displacement_at_peak = self.data['displacement'][max_stress_idx] if max_stress_idx < len(self.data['displacement']) else 0.0
                
                # Calculate Maximum Stress in MPa
                # Stress = Force (N) / Area (mm²) = MPa
                max_stress_mpa = max_stress_val
                
                # Calculate Maximum Strain (percentage)
                # Strain = Displacement / Length * 100
                if self.sample_length > 0:
                     max_strain = (displacement_at_peak / self.sample_length) * 100
                else:
                     max_strain = 0.0
            else:
                max_force = 0.0
                displacement_at_peak = 0.0
                max_stress_mpa = 0.0
                max_strain = 0.0
            
            # Setup PDF document
            left_margin = right_margin = top_margin = bottom_margin = 2*cm
            doc = SimpleDocTemplate(
                filename,
                pagesize=A4,
                leftMargin=left_margin,
                rightMargin=right_margin,
                topMargin=top_margin,
                bottomMargin=bottom_margin
            )
            
            # Setup styles
            styles = getSampleStyleSheet()
            title_style = ParagraphStyle(
                'CustomTitle',
                parent=styles['Heading1'],
                fontSize=18,
                textColor=colors.HexColor('#1a1a1a'),
                alignment=1,
                spaceAfter=12
            )
            heading_style = ParagraphStyle(
                'CustomHeading',
                parent=styles['Heading2'],
                fontSize=14,
                textColor=colors.HexColor('#333333'),
                spaceAfter=8,
                spaceBefore=12
            )
            normal_style = ParagraphStyle(
                'CustomNormal',
                parent=styles['Normal'],
                fontSize=11,
                textColor=colors.HexColor('#444444')
            )
            
            # Build story
            story = []
            
            # Title
            story.append(Paragraph(title, title_style))
            story.append(Paragraph(f"Generated: {timestamp}", normal_style))
            story.append(Spacer(1, 0.5*cm))
            
            # Test Parameters Table
            story.append(Paragraph("Test Results Summary", heading_style))
            story.append(Spacer(1, 0.3*cm))
            
            # Create data table with 6 required parameters
            # Prepare dimension string based on geometry
            geo_mode = self.geo_var.get()
            
            # Base table data
            table_data = [['Parameter', 'Value', 'Unit']]
            
            # Add geometry specific rows
            if geo_mode == "Cylinder (Round)":
                 d_val = self.diameter_var.get()
                 table_data.append(['Diameter Spesimen', d_val, 'mm'])
            elif geo_mode == "Rectangular (Flat)":
                 w_val = self.width_var.get()
                 t_val = self.thickness_var.get()
                 table_data.append(['Lebar Spesimen', w_val, 'mm'])
                 table_data.append(['Tebal Spesimen', t_val, 'mm'])
            else:
                 table_data.append(['Dimensi Spesimen', 'Manual Area Input', '-'])

            # Add standard parameters
            table_data.extend([
                ['Luas Penampang Spesimen', f'{self.sample_area:.3f}', 'mm²'],
                ['Panjang Awal Spesimen', f'{self.sample_length:.3f}', 'mm'],
                ['Displacement', f'{displacement_at_peak:.3f}', 'mm'],
                ['Maximum Force', f'{max_force:.3f}', 'N'],
                ['Maximum Stress', f'{max_stress_mpa:.2f}', 'MPa'],
                ['Maximum Strain', f'{max_strain:.6f}', '%']
            ])
            
            # Create table with professional styling
            # Reset to original balanced widths since values are now split
            test_table = Table(table_data, colWidths=[doc.width*0.5, doc.width*0.3, doc.width*0.2])
            test_table.setStyle(TableStyle([
                # Header row styling
                ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#2c3e50')),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
                ('ALIGN', (0, 0), (-1, 0), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 12),
                ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
                ('TOPPADDING', (0, 0), (-1, 0), 12),
                
                # Data rows styling
                ('BACKGROUND', (0, 1), (-1, -1), colors.HexColor('#ecf0f1')),
                ('TEXTCOLOR', (0, 1), (-1, -1), colors.HexColor('#2c3e50')),
                ('ALIGN', (0, 1), (0, -1), 'LEFT'),
                ('ALIGN', (1, 1), (-1, -1), 'RIGHT'),
                ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
                ('FONTSIZE', (0, 1), (-1, -1), 11),
                ('TOPPADDING', (0, 1), (-1, -1), 8),
                ('BOTTOMPADDING', (0, 1), (-1, -1), 8),
                ('LEFTPADDING', (0, 1), (-1, -1), 10),
                ('RIGHTPADDING', (0, 1), (-1, -1), 10),
                
                # Grid
                ('GRID', (0, 0), (-1, -1), 1, colors.HexColor('#bdc3c7')),
                ('LINEBELOW', (0, 0), (-1, 0), 2, colors.HexColor('#34495e')),
                
                # Alternate row colors for better readability
                ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.HexColor('#ecf0f1'), colors.HexColor('#d5dbdb')])
            ]))
            
            story.append(test_table)
            story.append(PageBreak())
            
            # Charts Section
            story.append(Paragraph("Test Charts", heading_style))
            story.append(Spacer(1, 0.3*cm))
            
            # Generate high-quality charts with enhanced styling
            def create_chart(path, x_data, y_data, xlabel, ylabel, title_text, color):
                from matplotlib.figure import Figure
                from matplotlib.backends.backend_agg import FigureCanvasAgg as FigureCanvas
                
                # Higher DPI for better quality
                fig = Figure(figsize=(16, 9), dpi=400, facecolor='white')
                ax = fig.add_subplot(1, 1, 1)
                
                # Check if this is a resistance chart and convert if needed
                is_resistance_chart = 'Resistance' in ylabel or 'Ω' in ylabel
                y_data_plot = list(y_data)  # Make a copy
                
                if is_resistance_chart and len(y_data) > 0 and max(y_data) >= 1000.0:
                    # Convert to kΩ
                    y_data_plot = [y / 1000.0 for y in y_data]
                    if 'kΩ' not in ylabel:
                        ylabel = ylabel.replace('Ω', 'kΩ')
                
                # Calculate statistics
                y_max = max(y_data_plot) if len(y_data_plot) > 0 else 0
                y_max_idx = y_data_plot.index(y_max) if len(y_data_plot) > 0 else 0
                x_at_max = x_data[y_max_idx] if len(x_data) > y_max_idx else 0
                
                # Extract units from labels (text in parentheses)
                import re
                y_unit_match = re.search(r'\(([^)]+)\)', ylabel)
                x_unit_match = re.search(r'\(([^)]+)\)', xlabel)
                y_unit = y_unit_match.group(1) if y_unit_match else ''
                x_unit = x_unit_match.group(1) if x_unit_match else ''
                
                # Plot main data with enhanced styling
                ax.plot(x_data, y_data_plot, lw=3.5, color=color, alpha=0.85, label=f'{ylabel} Data')
                
                # Mark maximum point with dashed lines and red marker
                ax.axhline(y_max, linestyle='--', color='red', linewidth=1.5, alpha=0.7)
                ax.axvline(x_at_max, linestyle='--', color='red', linewidth=1.5, alpha=0.7)
                ax.plot([x_at_max], [y_max], marker='o', markersize=10, color='red', zorder=5)
                
                # Format text with units at the end
                max_text = f'  Max\n  {y_max:.2f} {y_unit}\n  {x_at_max:.2f} {x_unit}'
                ax.text(x_at_max, y_max, max_text, 
                       fontsize=13, ha='left', va='bottom', color='red', fontweight='bold',
                       bbox=dict(boxstyle='round,pad=0.6', facecolor='white', alpha=0.9, edgecolor='red', linewidth=2))
                
                # Enhanced title and labels with better styling
                ax.set_title(title_text, fontsize=22, fontweight='bold', pad=20)
                ax.set_xlabel(xlabel, fontsize=17, fontweight='semibold')
                ax.set_ylabel(ylabel, fontsize=17, fontweight='semibold')
                ax.grid(True, alpha=0.4, linestyle='-', linewidth=0.6)
                ax.legend(loc='upper left', fontsize=15, framealpha=0.95, edgecolor='gray')
                ax.tick_params(labelsize=15, width=1.5, length=6)
                
                # Improve spine (border) visibility
                for spine in ax.spines.values():
                    spine.set_linewidth(1.5)
                
                fig.tight_layout(pad=1.5)
                canvas = FigureCanvas(fig)
                fig.savefig(path, dpi=400, bbox_inches='tight', facecolor='white')
                plt.close(fig)
            
            # Create temporary chart files
            temp_files = []
            
            # Chart 1: Force vs Displacement
            chart1_path = os.path.splitext(filename)[0] + "_chart_fd.png"
            create_chart(chart1_path, self.data['displacement'], self.data['force'], 
                        'Displacement (mm)', 'Force (N)', 'Force vs Displacement', self.colors['graph1'])
            story.append(Image(chart1_path, width=doc.width, height=doc.width*0.75))
            story.append(PageBreak())
            temp_files.append(chart1_path)
            
            # Chart 2: Stress vs Strain
            chart2_path = os.path.splitext(filename)[0] + "_chart_ss.png"
            create_chart(chart2_path, self.data['strain'], self.data['stress'], 
                        'Strain (%)', 'Stress (MPa)', 'Stress vs Strain', self.colors['graph3'])
            story.append(Image(chart2_path, width=doc.width, height=doc.width*0.75))
            story.append(PageBreak())
            temp_files.append(chart2_path)
            
            # Chart 3: Resistance vs Strain
            chart3_path = os.path.splitext(filename)[0] + "_chart_rs.png"
            create_chart(chart3_path, self.data['strain'], self.data['resistance'], 
                        'Strain (%)', 'Resistance (Ω)', 'Resistance vs Strain', self.colors['graph2'])
            story.append(Image(chart3_path, width=doc.width, height=doc.width*0.75))
            temp_files.append(chart3_path)
            
            # Page template with header/footer
            def on_page(canvas, doc):
                canvas.saveState()
                canvas.setTitle(title)
                canvas.setAuthor('UTM System')
                
                # Header
                canvas.setFont('Helvetica', 9)
                canvas.setFillColor(colors.HexColor('#666666'))
                canvas.drawString(left_margin, A4[1] - top_margin + 15, title)
                
                # Footer
                canvas.drawString(left_margin, bottom_margin - 25, f"Generated: {timestamp}")
                canvas.drawRightString(A4[0] - right_margin, bottom_margin - 25, f"Page {doc.page}")
                
                canvas.restoreState()
            
            # Build PDF
            doc.build(story, onFirstPage=on_page, onLaterPages=on_page)
            
            # Clean up temporary chart files
            for temp_file in temp_files:
                if os.path.exists(temp_file):
                    try:
                        os.remove(temp_file)
                    except:
                        pass  # Ignore errors if file is locked
            
            tk.messagebox.showinfo("Success", f"Analysis PDF saved to:\n{filename}")
            
        except Exception as e:
            tk.messagebox.showerror("Export Error", f"Failed to save PDF:\n{str(e)}")
            import traceback
            traceback.print_exc()


if __name__ == "__main__":
    # Check if sv_ttk is installed, if not, install it
    try:
        import sv_ttk
    except ImportError:
        import subprocess
        import sys
        print("Installing sv_ttk theme...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "sv-ttk"])
        import sv_ttk
    
    # Check if PIL is installed, if not, install it
    try:
        from PIL import Image, ImageTk
    except ImportError:
        import subprocess
        import sys
        print("Installing Pillow...")
        subprocess.check_call([sys.executable, "-m", "pip", "install", "Pillow"])
        from PIL import Image, ImageTk
    
    root = tk.Tk()
    app = UTMInterface(root)
    root.mainloop()
