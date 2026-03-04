import unittest
import math

class TestMaxStrainCalculation(unittest.TestCase):
    def setUp(self):
        # Mock data structure similar to the main application
        self.data = {
            'stress': [],
            'displacement': []
        }
        self.sample_length = 50.0 # mm
    
    def calculate_max_strain(self):
        """
        Logic extracted from the proposed implementation for testing.
        """
        try:
            # 1. Validation: Check for empty data
            if not self.data['stress'] or not self.data['displacement']:
                return "Error: No Data"
            
            # 5. Validation: Initial length > 0
            if self.sample_length <= 0:
                return "Error: Invalid Length"

            # 1. Identify peak stress
            # Using max() to find the peak positive stress
            peak_stress = max(self.data['stress'])
            
            # Handle case where all stress is negative (if that's considered invalid for peak search in this context)
            # or just accept it. The user mentioned "Nilai negatif yang tidak valid" (Invalid negative values)
            # which might refer to displacement or length, or stress itself if it's noise.
            # We will proceed with finding the index of the max value.
            
            peak_idx = self.data['stress'].index(peak_stress)
            
            # Validation: Ensure index is within displacement bounds
            if peak_idx >= len(self.data['displacement']):
                return "Error: Data Mismatch"

            # 2. Measure distance/extension at peak stress
            dist_at_peak = self.data['displacement'][peak_idx]
            
            # Validation: Negative displacement might be noise or setup error, 
            # but mathematically we can handle it. User said "Nilai negatif yang tidak valid".
            if dist_at_peak < 0:
                return "Error: Negative Displacement"

            # 4. Calculate max strain
            # Formula: (total_length_at_peak - initial_length) / initial_length
            # total_length_at_peak = initial_length + dist_at_peak
            # result = (initial_length + dist_at_peak - initial_length) / initial_length
            # result = dist_at_peak / initial_length
            
            max_strain = (dist_at_peak / self.sample_length) * 100 # as percentage
            return max_strain

        except Exception as e:
            return f"Error: {str(e)}"

    def test_normal_case(self):
        # Stress peaks at index 2
        self.data['stress'] = [10.0, 20.0, 50.0, 40.0, 30.0]
        self.data['displacement'] = [0.1, 0.2, 0.5, 0.6, 0.7]
        # Peak stress is 50.0 at idx 2. Disp is 0.5.
        # Strain = (0.5 / 50.0) * 100 = 1.0 %
        result = self.calculate_max_strain()
        self.assertAlmostEqual(result, 1.0)

    def test_peak_at_end(self):
        self.data['stress'] = [10.0, 20.0, 30.0]
        self.data['displacement'] = [0.1, 0.2, 0.3]
        # Peak at idx 2. Disp 0.3.
        # Strain = (0.3 / 50.0) * 100 = 0.6 %
        result = self.calculate_max_strain()
        self.assertAlmostEqual(result, 0.6)

    def test_noise_handling(self):
        # Spike in stress that is clearly noise? 
        # The simple max() logic picks the highest value. 
        # If we want to test "robustness", this test documents CURRENT behavior 
        # which depends on the implementation chosen (simple max).
        self.data['stress'] = [10.0, 100.0, 20.0] # 100.0 is noise?
        self.data['displacement'] = [0.1, 0.15, 0.2]
        # It will pick index 1.
        result = self.calculate_max_strain()
        self.assertAlmostEqual(result, (0.15/50.0)*100)

    def test_invalid_length(self):
        self.sample_length = 0
        self.data['stress'] = [10.0]
        self.data['displacement'] = [0.1]
        result = self.calculate_max_strain()
        self.assertEqual(result, "Error: Invalid Length")

    def test_empty_data(self):
        self.data['stress'] = []
        self.data['displacement'] = []
        result = self.calculate_max_strain()
        self.assertEqual(result, "Error: No Data")

    def test_negative_displacement(self):
        self.data['stress'] = [10.0]
        self.data['displacement'] = [-0.5]
        result = self.calculate_max_strain()
        self.assertEqual(result, "Error: Negative Displacement")

if __name__ == '__main__':
    unittest.main()
