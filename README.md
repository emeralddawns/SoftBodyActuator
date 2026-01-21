# Bellows Kinematics Simulator

A web-based simulation tool for analyzing pneumatic soft actuators (bellows) with forward and inverse kinematics capabilities. This tool enables the design, validation, and optimization of multi-segment pneumatic bellows for soft robotics applications.

## Features

### Kinematics Analysis
- **Forward Kinematics**: Calculate end-effector position from input pressures
- **Inverse Kinematics**: Determine required pressures to reach target positions using Newton-Raphson optimization
- Multi-segment bellows support with independent segment properties

### Material Models
- Three hyperelastic constitutive models:
  - **Neo-Hookean**: Simple, for small-to-medium strains
  - **Mooney-Rivlin**: More complex, but can handle a wider range of strains than Neo-Hookean
  - **Ogden (1-term)**: More complex, but can handle a wider range of strains than Neo-Hookean
- Pre-loaded materials: EcoFlex 0050, Dragon Skin 10, Sylgard 184
- Custom material library with save/load functionality

### Design Validation
Automatic checking of:
- **Perfect Incompressibility Assumption**: Validates Young's modulus approximation
- **Thin Wall Assumption**: Checks t/r < 0.2 for accurate beam theory
- **Arc Length Conservation**: Verifies geometric consistency
- **Segment Curvature Limits**: Checks for excessive curvature (>500 rad/m)
- **Adjacent Angle Constraints**: Detects excessive adjacent bellows curvature
- **Segment Self-Intersection**: Detects clipping in final configuration

### Visualization
- **Interactive 3D Visualization**: Real-time bellows shape display
- **Animated Motion**: Frame-by-frame actuation sequence with validation feedback
- **Workspace Analysis**: Reachable end-effector positions mapped to pressure differentials
- **Pressure-Position Curves**: Tip position vs. differential pressure plots

### Reporting
- Report generation in Microsoft Word format (.docx)
- Comprehensive documentation including:
  - Input parameters and material properties
  - Design validation results
  - End-effector position with uncertainty estimates
  - Transformation matrix
  - Segment analysis
  - Plots of final position, Workspace, and Pressure vs. Position

### Unit System
- Flexible metric unit selection (pico to tera) for length and pressure

## Installation

### Prerequisites
- Python 3.8+
- Node.js 14+ (for report generation)
- Modern web browser (tested on Chrome, Firefox, and Brave)

### Setup

1. **Copy the folder FinalProject to your local machine**

2. **Install Python dependencies**
```bash
pip install flask numpy pandas plotly matplotlib
```

3. **Install Node.js dependencies**
```bash
npm install docx
```

4. **Run the application FROM THE FOLDER CONTAINING app.py**
```bash
python app.py
```

5. **Open in browser**
```
http://localhost:5000
```

## Project Structure
```
bellows-kinematics-simulator/
├── app.py                      # Flask server and routing
├── class_bellows.py            # Core bellows kinematics class
├── fcns_equations.py           # Mathematical models and equations
├── fcn_metric.py               # Unit conversion utilities
├── gen_report.py               # Word document report generation
├── Resources/
│   └── custom_mats.json        # Material property database
├── static/
│   ├── css/
│   │   └── style_engr.css      # Application styling
│   └── js/
│       └── page_logic.js       # Frontend logic and interactions
└── templates/
    └── index.html              # Main application interface
```

## Usage Guide

### Basic Workflow

1. **Configure Material**
   - Select from pre-loaded materials or define custom properties
   - Choose constitutive model (Neo-Hookean, Mooney-Rivlin, or Ogden)

2. **Define Geometry**
   - Add/remove/reorder segments in the segment table
   - Set length, outer radius, and wall thickness for each segment
   - Specify channel radius and septum thickness

3. **Set Constraints**
   - Minimum adjacent angle (prevents adjacent segment self-collision)
   - Maximum total bending angle (prevents end effector / bellows self-collision)
   - Maximum chamber pressure (safety limit)

4. **Choose Analysis Mode**
   - **Forward Kinematics**: Input Channel A and B pressures
   - **Inverse Kinematics**: Input target X and Z positions, select priority coordinate

5. **Run Simulation**
   - Click "Run Simulation"
   - View results, validation checks, and visualizations
   - Generate report if needed

### Features

#### Custom Materials
1. Select "Custom Material" from material dropdown
2. Fill in material properties:
   - Axial pre-strain
   - Bulk modulus (K) and Poisson's ratio (ν)
   - Model-specific parameters (μ, C₁₀, C₀₁, μ₁, α₁)
3. Click "💾 SAVE MATERIAL TO LIBRARY" to save

#### Report Generation
1. Run simulation
2. Click "Download Report" button
3. Word document includes all inputs, results, and plots

---

![Bellows Kinematics Simulator](sample_demo.png)