"""
Simple script to generate sample test data for UTM testing
This creates mock data that simulates a tensile test
"""
import json

# Generate sample test data
test_data = {
    'displacement': [],
    'force': [],
    'stress': [],
    'strain': [],
    'resistance': []
}

# Simulate a tensile test with increasing force then declining
sample_area = 25.0  # mm²
sample_length = 100.0  # mm

for i in range(200):
    disp = i * 0.5  # Displacement in mm
    
    # Force increases then decreases (simulating material failure)
    if i < 150:
        force = (i ** 1.5) * 0.3  # Non-linear increase
    else:
        force = ((150 ** 1.5) * 0.3) - ((i - 150) ** 1.2) * 2  # Rapid decrease
    
    # Calculate stress and strain
    stress = (force / sample_area) * 1_000_000  # Pa
    strain = (disp / sample_length) * 100  # %
    
    # Simulate resistance change
    resistance = 100 + (disp * 2) + (i * 0.1)
    
    test_data['displacement'].append(disp)
    test_data['force'].append(max(0, force))  # Ensure no negative force
    test_data['stress'].append(max(0, stress))
    test_data['strain'].append(strain)
    test_data['resistance'].append(resistance)

# Save to JSON for easy loading
with open('test_data.json', 'w') as f:
    json.dump(test_data, f, indent=2)

print("Test data generated successfully!")
print(f"  - {len(test_data['displacement'])} data points")
print(f"  - Max Force: {max(test_data['force']):.2f} N")
print(f"  - Max Stress: {max(test_data['stress']):.2f} Pa")
print(f"  - Max Strain: {max(test_data['strain']):.2f} %")
