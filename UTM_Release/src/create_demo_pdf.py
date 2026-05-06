"""
Create a demo PDF with enhanced charts to demonstrate the new styling
"""
import json
import sys
import os

# Mock the UTMInterface to access its chart generation
sys.path.insert(0, os.path.dirname(__file__))

# Import necessary libraries
import matplotlib.pyplot as plt
from matplotlib.figure import Figure
from matplotlib.backends.backend_agg import FigureCanvasAgg as FigureCanvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import cm
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from datetime import datetime

# Load test data
with open('test_data.json', 'r') as f:
    data = json.load(f)

# Setup color scheme (matching UTM colors)
colors_scheme = {
    'graph1': '#3498db',  # Blue for Force
    'graph2': '#e74c3c',  # Red for Resistance
    'graph3': '#2ecc71'   # Green for Stress
}

def create_enhanced_chart(path, x_data, y_data, xlabel, ylabel, title_text, color):
    """Create chart with enhanced styling matching the matplotlib example"""
    fig = Figure(figsize=(16, 9), dpi=300, facecolor='white')
    ax = fig.add_subplot(1, 1, 1)
    
    # Calculate statistics
    y_avg = sum(y_data) / len(y_data) if len(y_data) > 0 else 0
    y_max = max(y_data) if len(y_data) > 0 else 0
    y_min = min(y_data) if len(y_data) > 0 else 0
    y_max_idx = y_data.index(y_max) if len(y_data) > 0 else 0
    y_min_idx = y_data.index(y_min) if len(y_data) > 0 else 0
    x_at_max = x_data[y_max_idx] if len(x_data) > y_max_idx else 0
    x_at_min = x_data[y_min_idx] if len(x_data) > y_min_idx else 0
    
    # Plot main data
    ax.plot(x_data, y_data, lw=2, color=color, alpha=0.7, label=f'{ylabel} Data')
    
    # Add average line
    ax.axhline(y=y_avg, color=color, linestyle='--', alpha=0.6, linewidth=2,
              label=f'Average: {y_avg:.2f}')
    
    # Determine marker colors based on chart type
    if 'Force' in title_text or 'blue' in color.lower():
        marker_edge = 'darkblue'
        marker_face = 'lightblue'
    else:
        marker_edge = 'darkred'
        marker_face = 'lightcoral'
    
    # Mark maximum point
    ax.plot(x_at_max, y_max, 'o', markersize=10,
           markeredgecolor=marker_edge,
           markerfacecolor=marker_face,
           zorder=5)
    
    ax.annotate(f'Max: {y_max:.2f}\\n{xlabel}: {x_at_max:.2f}',
               xy=(x_at_max, y_max),
               xytext=(20, 20), textcoords='offset points',
               arrowprops=dict(arrowstyle='->', color=marker_edge, lw=1.5),
               bbox=dict(boxstyle='round,pad=0.5',
                       facecolor=marker_face,
                       alpha=0.7,
                       edgecolor=marker_edge),
               fontsize=9,
               fontweight='bold')
    
    # Mark minimum point
    ax.plot(x_at_min, y_min, 'o', markersize=10,
           markeredgecolor=marker_edge,
           markerfacecolor=marker_face,
           zorder=5)
    
    ax.annotate(f'Min: {y_min:.2f}\\n{xlabel}: {x_at_min:.2f}',
               xy=(x_at_min, y_min),
               xytext=(20, -30), textcoords='offset points',
               arrowprops=dict(arrowstyle='->', color=marker_edge, lw=1.5),
               bbox=dict(boxstyle='round,pad=0.5',
                       facecolor=marker_face,
                       alpha=0.7,
                       edgecolor=marker_edge),
               fontsize=9,
               fontweight='bold')
    
    # Enhanced styling
    ax.set_title(title_text, fontsize=16, fontweight='bold', pad=20)
    ax.set_xlabel(xlabel, fontsize=12)
    ax.set_ylabel(ylabel, fontsize=12)
    ax.grid(True, alpha=0.3, linestyle='-', linewidth=0.5)
    ax.legend(loc='upper left', fontsize=10, framealpha=0.9)
    ax.tick_params(labelsize=10)
    
    fig.tight_layout(pad=1.5)
    canvas = FigureCanvas(fig)
    fig.savefig(path, dpi=300, bbox_inches='tight', facecolor='white')
    plt.close(fig)

# Create PDF
filename = f"utm_demo_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
doc = SimpleDocTemplate(
    filename,
    pagesize=A4,
    leftMargin=2*cm,
    rightMargin=2*cm,
    topMargin=2*cm,
    bottomMargin=2*cm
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

story = []

# Title
story.append(Paragraph("UTM Enhanced Chart Demonstration", title_style))
story.append(Paragraph(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
story.append(Spacer(1, 0.5*cm))

# Description
story.append(Paragraph("Enhanced Chart Features", heading_style))
story.append(Paragraph(
    "The charts below demonstrate the new enhanced styling inspired by professional matplotlib visualizations. "
    "Features include max/min annotations with arrows, average lines, professional markers, and improved visual hierarchy.",
    styles['Normal']
))
story.append(Spacer(1, 0.5*cm))

# Generate charts
temp_files = []

# Chart 1: Force vs Displacement
chart1_path = f"{os.path.splitext(filename)[0]}_chart_fd.png"
create_enhanced_chart(chart1_path, data['displacement'], data['force'],
                     'Displacement (mm)', 'Force (N)', 'Force vs Displacement', colors_scheme['graph1'])
story.append(Paragraph("Force vs Displacement", heading_style))
story.append(Image(chart1_path, width=doc.width, height=doc.width*0.55))
story.append(Spacer(1, 0.4*cm))
temp_files.append(chart1_path)

# Add page break
story.append(Spacer(1, 1*cm))

# Chart 2: Stress vs Strain
chart2_path = f"{os.path.splitext(filename)[0]}_chart_ss.png"
create_enhanced_chart(chart2_path, data['strain'], data['stress'],
                     'Strain (%)', 'Stress (Pa)', 'Stress vs Strain', colors_scheme['graph3'])
story.append(Paragraph("Stress vs Strain", heading_style))
story.append(Image(chart2_path, width=doc.width, height=doc.width*0.55))
story.append(Spacer(1, 0.4*cm))
temp_files.append(chart2_path)

# Build PDF
doc.build(story)

# Clean up temp files
for temp_file in temp_files:
    if os.path.exists(temp_file):
        try:
            os.remove(temp_file)
        except:
            pass

print(f"Demo PDF created successfully: {filename}")
print(f"File size: {os.path.getsize(filename) / 1024:.1f} KB")
print("\\nThe charts feature:")
print("  - Max/min annotations with arrows and rounded boxes")
print("  - Average lines (dashed) with labels")
print("  - Professional color scheme (blue/green)")
print("  - Large figure size (16x9) for clarity")
print("  - Enhanced grid and typography")
