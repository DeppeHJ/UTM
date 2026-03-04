import unittest
import tkinter as tk
from speed_control import SpeedControlWidget

class TestSpeedControlWidget(unittest.TestCase):
    
    @classmethod
    def setUpClass(cls):
        # Create a root window for testing tkinter widgets
        cls.root = tk.Tk()
    
    @classmethod
    def tearDownClass(cls):
        cls.root.destroy()
        
    def setUp(self):
        self.callback_value = None
        self.widget = SpeedControlWidget(self.root, on_speed_change=self.mock_callback)
        
    def mock_callback(self, value):
        self.callback_value = value
        
    def test_validation_valid(self):
        """Test valid values within range."""
        self.assertTrue(self.widget._validate(500))
        self.assertTrue(self.widget._validate(0))
        self.assertTrue(self.widget._validate(1500))
        
    def test_validation_invalid(self):
        """Test values out of range."""
        self.assertFalse(self.widget._validate(-1))
        self.assertFalse(self.widget._validate(1501))
        self.assertFalse(self.widget._validate("abc"))
        
    def test_apply_preset(self):
        """Test selecting a preset."""
        # Simulate selecting "Level 1 (500)"
        self.widget.speed_var.set("Level 1 (500)")
        self.widget._on_apply()
        self.assertEqual(self.callback_value, 500)
        
    def test_apply_manual_valid(self):
        """Test entering a valid manual number."""
        self.widget.speed_var.set("123")
        self.widget._on_apply()
        self.assertEqual(self.callback_value, 123)
        
    def test_apply_manual_invalid(self):
        """Test entering an invalid manual number."""
        self.callback_value = None # Reset
        
        # Out of range
        self.widget.speed_var.set("2000")
        # We expect an error messagebox, but we can't easily suppress it in standard unittest without mocking.
        # However, we can check validation directly or check if callback was NOT called.
        # To avoid the popup blocking the test, we can mock messagebox
        
        import tkinter.messagebox
        original_showerror = tkinter.messagebox.showerror
        tkinter.messagebox.showerror = lambda title, msg: None # Mock
        
        try:
            self.widget._on_apply()
            self.assertIsNone(self.callback_value)
            
            self.widget.speed_var.set("abc")
            self.widget._on_apply()
            self.assertIsNone(self.callback_value)
            
        finally:
            tkinter.messagebox.showerror = original_showerror

if __name__ == '__main__':
    unittest.main()
