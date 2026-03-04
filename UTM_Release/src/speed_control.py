import tkinter as tk
from tkinter import ttk
import tkinter.messagebox as messagebox

class SpeedControlWidget(ttk.LabelFrame):
    """
    A standalone widget for controlling speed levels.
    
    Features:
    - Visual display of speed options.
    - Input for custom speed values.
    - Validation of speed range (0-1500).
    - Callback mechanism for integration.
    """
    
    def __init__(self, parent, on_speed_change=None, **kwargs):
        """
        Initialize the SpeedControlWidget.
        
        Args:
            parent: The parent tkinter widget.
            on_speed_change: Callable that takes an integer speed value. 
                             Called when a valid speed is applied.
            **kwargs: Additional arguments for ttk.LabelFrame.
        """
        super().__init__(parent, text="Speed Control", padding=10, **kwargs)
        
        self.on_speed_change = on_speed_change
        
        # Default Presets
        self.presets = [
            {"label": "Level 1 (500)", "value": 500},
            {"label": "Level 2 (700)", "value": 700},
            {"label": "Level 3 (1000)", "value": 1000},
            {"label": "Level 4 (1500)", "value": 1500}
        ]
        
        self._setup_ui()
        
    def _setup_ui(self):
        """Setup the user interface elements."""
        # Layout configuration
        self.columnconfigure(1, weight=1)
        
        # Label
        ttk.Label(self, text="Target Speed:").grid(row=0, column=0, padx=5, pady=5, sticky="e")
        
        # Combobox for presets and manual input
        self.speed_var = tk.StringVar()
        self.combo = ttk.Combobox(self, textvariable=self.speed_var, width=20)
        self.combo['values'] = [p['label'] for p in self.presets]
        self.combo.grid(row=0, column=1, padx=5, pady=5, sticky="ew")
        
        # Tooltip/Help
        help_lbl = ttk.Label(self, text="(0 - 1500)", font=("Segoe UI", 8), foreground="gray")
        help_lbl.grid(row=1, column=1, padx=5, sticky="w")
        
        # Apply Button
        self.apply_btn = ttk.Button(self, text="Set Speed", command=self._on_apply)
        self.apply_btn.grid(row=0, column=2, padx=5, pady=5)
        
        # Bind events
        self.combo.bind('<<ComboboxSelected>>', self._on_combo_select)
        self.combo.bind('<Return>', lambda e: self._on_apply())

    def _on_combo_select(self, event):
        """Handle selection from the dropdown."""
        # When selecting a preset, we extract the value and set it
        selected_label = self.speed_var.get()
        for p in self.presets:
            if p['label'] == selected_label:
                # We keep the label in the box for display, but we know the value
                # For immediate action upon selection:
                self._apply_value(p['value'])
                return

    def _on_apply(self):
        """Handle Apply button click or Enter key."""
        raw_input = self.speed_var.get()
        
        # Check if it matches a preset label
        for p in self.presets:
            if p['label'] == raw_input:
                self._apply_value(p['value'])
                return
                
        # Otherwise try to parse as number
        try:
            value = int(raw_input)
            self._apply_value(value)
        except ValueError:
            messagebox.showerror("Invalid Input", "Please enter a valid integer number for speed.")

    def _apply_value(self, value):
        """Validate and execute callback."""
        if self._validate(value):
            if self.on_speed_change:
                try:
                    self.on_speed_change(value)
                    # Optional: Feedback could be handled here or by the parent
                except Exception as e:
                    messagebox.showerror("Execution Error", f"Failed to set speed: {e}")
        else:
            messagebox.showerror("Invalid Range", "Speed must be between 0 and 1500.")

    def _validate(self, value):
        """
        Validate the speed value.
        
        Rules:
        - Must be integer (handled by caller before calling this usually, but check type)
        - Range: 0 to 1500
        """
        if not isinstance(value, (int, float)):
            return False
        return 0 <= value <= 1500

    def get_current_speed(self):
        """Return the currently displayed/selected speed value (if valid), or None."""
        try:
            val = self.speed_var.get()
            for p in self.presets:
                if p['label'] == val:
                    return p['value']
            return int(val)
        except ValueError:
            return None
