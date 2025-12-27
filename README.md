# Micro-War: Tumor-Immune-Drug Dynamics Simulation

A sophisticated spatiotemporal simulation platform for modeling the complex interactions between tumor growth, immune response, and drug therapy in cancer treatment.

## 🎯 Overview

Micro-War simulates the three-way biological warfare that occurs during cancer treatment:

- **Tumor Cells**: Proliferate and attempt to invade surrounding tissue
- **Immune System**: T-cells that are recruited to fight the tumor
- **Chemotherapy**: Drugs that target and kill tumor cells

The simulation uses coupled partial differential equations (PDEs) to model these interactions on a 2D grid, providing insights into optimal treatment strategies.

## 🚀 Quick Start

### Prerequisites

- Python 3.8+
- uv package manager

### Installation

```bash
# Clone the repository
git clone <repository-url>
cd micro_war

# Install dependencies with uv
uv sync

# Or with pip (alternative)
pip install -e .
```

### Running the Simulation

#### Web Interface (Recommended)

```bash
# Start web server
uv run micro-war --mode web --port 8000

# Open browser to http://localhost:8000
```

#### Command Line Interface

```bash
# FDM simulation
uv run micro-war --mode cli --method fdm --steps 500 --save-plot

# FEM simulation (using scikit-fem)
uv run micro-war --mode cli --method fem --steps 500 --save-plot

# Save animation
uv run micro-war --mode cli --steps 1000 --save-animation
```

## 📊 Mathematical Model

The simulation solves three coupled PDEs on a 2D domain Ω ⊂ ℝ²:

### Tumor Dynamics
```
∂T/∂t = D_T ∇²T + ρT(1-T) - αT·I - βT·C
```

**Terms:**
- `D_T ∇²T`: Tumor cell diffusion
- `ρT(1-T)`: Logistic growth with carrying capacity
- `αT·I`: Immune-mediated tumor cell death
- `βT·C`: Drug-induced tumor cell death

### Immune Dynamics
```
∂I/∂t = D_I ∇²I + γT·I - δI + χ∇·(I∇T)
```

**Terms:**
- `D_I ∇²I`: Immune cell random motility
- `γT·I`: Immune cell recruitment by tumor
- `δI`: Natural immune cell death
- `χ∇·(I∇T)`: Chemotaxis toward tumor (optional)

### Drug Dynamics
```
∂C/∂t = D_C ∇²C - ηC + S(x,y,t)
```

**Terms:**
- `D_C ∇²C`: Drug diffusion in tissue
- `ηC`: Drug metabolic decay
- `S(x,y,t)`: External drug source (injection function)

## 🎛️ Parameters

### Tumor Parameters
- **D_T (0.01-0.2)**: Diffusion coefficient
- **ρ (0.01-0.2)**: Growth rate
- **α (0.01-0.5)**: Immune kill rate
- **β (0.01-0.5)**: Drug kill rate

### Immune Parameters
- **D_I (0.05-1.0)**: Diffusion coefficient
- **γ (0.01-0.2)**: Recruitment rate
- **δ (0.001-0.1)**: Death rate
- **χ (0.0-0.1)**: Chemotaxis coefficient

### Drug Parameters
- **D_C (0.1-2.0)**: Diffusion coefficient
- **η (0.001-0.1)**: Decay rate
- **Dose (1-20)**: Injection dose

## 🖥️ Web Interface Features

### Real-time Control
- **Initialize**: Set up simulation environment
- **Start/Pause**: Control simulation execution
- **Step**: Single-step execution for precise analysis
- **Reset**: Clear and restart simulation

### Dynamic Parameter Adjustment
- **Tabbed Interface**: Organized parameter groups
- **Real-time Updates**: Parameters apply immediately
- **Visual Feedback**: See effects instantly
- **Reset Function**: Return to optimized defaults

### Drug Injection
- **Targeted Delivery**: Click to inject at specific locations
- **Custom Dosing**: Adjustable drug amounts
- **Immediate Effect**: Visual feedback of drug distribution
- **Multi-point Support**: Inject at multiple locations

### Live Visualization
- **RGB Composite**: Red=Tumor, Green=Immune, Blue=Drug
- **Real-time Statistics**: Cell population counts
- **Animated Transitions**: Smooth value updates
- **Connection Status**: WebSocket connection monitoring

## 🔧 Numerical Methods

### Finite Difference Method (FDM)
- **Algorithm**: Explicit time stepping with 5-point stencil
- **Stability**: CFL condition enforced for convergence
- **Performance**: Fast execution, suitable for real-time
- **Boundary**: No-flux boundary conditions

### Finite Element Method (FEM)
- **Implementation**: scikit-fem library (easier installation)
- **Advantages**: Better handling of complex geometries
- **Fallback**: Automatic switch to FDM if unavailable
- **Compatibility**: Same interface as FDM

## 📈 Optimization Features

### Tumor Control Strategy
The default parameters are optimized for effective tumor reduction:

- **Reduced Growth**: Lower tumor proliferation rate (ρ = 0.02)
- **Enhanced Immunity**: Stronger immune response (α = 0.3, γ = 0.1)
- **Potent Drugs**: Higher drug efficacy (β = 0.4)
- **Balance**: Maintains biological realism

### Treatment Scenarios
1. **Immune-Only**: Natural immune response
2. **Drug-Only**: Chemotherapy without immune support
3. **Combined**: Synergistic immune + drug therapy
4. **Adaptive**: Real-time parameter adjustment

## 🧪 Installation Details

### Package Dependencies
```toml
[project]
dependencies = [
    "numpy>=1.21.0",
    "matplotlib>=3.5.0",
    "fastapi>=0.68.0",
    "uvicorn>=0.15.0",
    "scikit-fem>=8.0.0",  # Optional FEM library
    "websockets>=10.0"
]
```

### Optional FEM Libraries
- **scikit-fem**: Default, easy installation via pip
- **FEniCS**: Advanced, requires compilation
- **Automatic Fallback**: Uses FDM if FEM unavailable

## 📁 Project Structure

```
micro_war/
├── src/micro_war/
│   ├── main.py              # Main entry point
│   ├── config.py            # Configuration parameters
│   ├── entities/            # Biological entities
│   │   ├── tumor.py       # Tumor cell logic
│   │   ├── immune.py      # Immune cell logic
│   │   └── drug.py        # Drug concentration logic
│   ├── solvers/            # Numerical methods
│   │   ├── fdm_solver.py  # FDM implementation
│   │   ├── fem_solver.py  # FEM implementation
│   │   └── scikit_fem_solver.py  # scikit-fem wrapper
│   ├── web/               # Web interface
│   │   ├── app.py        # FastAPI backend
│   │   ├── templates/     # HTML templates
│   │   └── static/       # CSS/JavaScript
│   └── utils/              # Utilities
├── output/                # Generated images
├── pyproject.toml          # Project configuration
└── README.md              # This file
```

## 🔬 Scientific Applications

### Research Use Cases
- **Treatment Optimization**: Find optimal drug timing and dosage
- **Parameter Sensitivity**: Test biological assumptions
- **Comparative Studies**: FDM vs FEM method comparison
- **Educational Demo**: Visual teaching of cancer dynamics

### Clinical Insights
- **Drug Scheduling**: When to administer chemotherapy
- **Combination Therapy**: Synergy between treatments
- **Resistance Development**: Tumor adaptation over time
- **Personalized Medicine**: Parameter tuning for patient cases

## 🛠️ Development

### Adding New Features
1. **New Parameters**: Add to config.py and web interface
2. **Different PDEs**: Modify entity update equations
3. **Visualization**: Extend RGB mapping for new components
4. **Export Options**: Add data saving capabilities

### Testing
```bash
# Run test suite
uv run python -m pytest tests/

# Validate installation
uv run micro-war --mode cli --steps 10 --verbose
```

## 📊 Performance

### Benchmarks
- **FDM**: ~0.1ms per time step (100×100 grid)
- **FEM**: ~0.5ms per time step (scikit-fem)
- **Memory**: ~50MB for full simulation
- **Web**: 20fps real-time visualization

### Optimization Tips
- Use FDM for real-time interaction
- Use FEM for accuracy-critical studies
- Adjust grid size for performance/memory trade-off
- Use web interface for parameter exploration

## 🤝 Contributing

### Code Standards
- **Python**: Follow PEP 8 style guidelines
- **Documentation**: English comments and docstrings
- **Testing**: Include unit tests for new features
- **Git**: Use descriptive commit messages

### Submitting Changes
1. Fork the repository
2. Create feature branch
3. Make changes with tests
4. Submit pull request with description

## 📄 License

This project is open source and available under the MIT License. See LICENSE file for details.

## 🙏 Acknowledgments

- **scikit-fem**: For accessible finite element methods
- **FastAPI**: For modern web framework
- **Mathematical Biology**: Research community for PDE models

## 📞 Support

For issues, questions, or contributions:
- **Documentation**: Check this README and code comments
- **Issues**: Submit via GitHub issue tracker
- **Discussions**: Use GitHub Discussions for questions

---

**Micro-War**: Where mathematics meets medicine in the fight against cancer. 🎗✊
