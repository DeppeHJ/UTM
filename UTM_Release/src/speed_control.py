import tkinter as tk
from tkinter import ttk
import tkinter.messagebox as messagebox

class SpeedControlWidget(ttk.LabelFrame):
    def __init__(self, parent, on_speed_change=None, **kwargs):
        super().__init__(parent, text="Speed Control (mm/s)", padding=10, **kwargs)
        self.on_speed_change = on_speed_change
        
        # Preset diubah menjadi satuan mm/s
        self.presets = [
            {"label": "0.1 mm/s (Sangat Lambat)", "value": 0.1},
            {"label": "0.33 mm/s (Standar UTM)", "value": 0.33},
            {"label": "0.5 mm/s (Sedang)", "value": 0.5},
            {"label": "1.0 mm/s (Cepat)", "value": 1.0},
            {"label": "5.0 mm/s (Sangat Cepat)", "value": 5.0}
        ]
        
        self.steps_per_mm = 3200 # Spesifikasi mesin Anda
        self._setup_ui()
        
    def _setup_ui(self):
        self.columnconfigure(1, weight=1)
        ttk.Label(self, text="Target Speed:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        
        self.speed_var = tk.StringVar()
        self.combo = ttk.Combobox(self, textvariable=self.speed_var, width=25)
        self.combo['values'] = [p['label'] for p in self.presets]
        self.combo.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        
        help_lbl = ttk.Label(self, text="Input angka (contoh: 0.5)", font=("Segoe UI", 8), foreground="gray")
        help_lbl.grid(row=1, column=1, padx=5, sticky="w")
        
        self.apply_btn = ttk.Button(self, text="Set Speed", command=self._on_apply)
        self.apply_btn.grid(row=0, column=2, padx=5, pady=5)
        
        self.combo.bind('<<ComboboxSelected>>', self._on_combo_select)
        self.combo.bind('<Return>', lambda e: self._on_apply())

    def _on_combo_select(self, event):
        selected_label = self.speed_var.get()
        for p in self.presets:
            if p['label'] == selected_label:
                self._apply_value(p['value'])
                return

    def _on_apply(self):
        raw_input = self.speed_var.get()
        for p in self.presets:
            if p['label'] == raw_input:
                self._apply_value(p['value'])
                return
        try:
            value = float(raw_input) # Sekarang menerima angka desimal (float)
            self._apply_value(value)
        except ValueError:
            messagebox.showerror("Invalid Input", "Masukkan angka kecepatan yang valid (contoh: 0.5).")

    def _apply_value(self, speed_mm_s):
        if speed_mm_s <= 0 or speed_mm_s > 10: # Batas aman maksimal 10 mm/s
            messagebox.showerror("Invalid Range", "Kecepatan harus antara > 0 hingga 10 mm/s.")
            return

        # --- LOGIKA KONVERSI ---
        # Rumus: delay = 1.000.000 / (2 * speed * steps_per_mm)
        freq = speed_mm_s * self.steps_per_mm
        delay_us = int(1000000 / (2 * freq))

        if self.on_speed_change:
            try:
                # Yang dikirim ke utm.py (dan Arduino) adalah delay_us, bukan speed_mm_s
                self.on_speed_change(delay_us) 
                print(f"Set Speed: {speed_mm_s} mm/s -> Calculated Delay: {delay_us} us")
            except Exception as e:
                messagebox.showerror("Execution Error", f"Failed to set speed: {e}")