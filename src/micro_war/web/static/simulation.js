/**
 * Micro-War Simulation Platform - Frontend JavaScript
 * Implements real-time visualization and parameter adjustment functionality
 */

class SimulationClient {
    constructor() {
        this.ws = null;
        this.canvas = document.getElementById('simulationCanvas');
        this.ctx = this.canvas.getContext('2d');
        this.isConnected = false;
        this.isInitialized = false;
        this.isRunning = false;
        
        // Simulation parameters
        this.currentParams = {
            D_T: 0.05, rho: 0.02, alpha: 0.3, beta: 0.4,
            D_I: 0.2, gamma: 0.1, delta: 0.01, chi: 0.0,
            D_C: 0.8, eta: 0.02, dose: 5.0
        };
        
        // Simulation state
        this.currentStep = 0;
        this.frameData = null;
        
        this.setupEventListeners();
        this.connectWebSocket();
        this.initializeParameterControls();
    }
    
    setupEventListeners() {
        // Control buttons
        document.getElementById('initBtn').addEventListener('click', () => this.initialize());
        document.getElementById('startBtn').addEventListener('click', () => this.start());
        document.getElementById('pauseBtn').addEventListener('click', () => this.pause());
        document.getElementById('stepBtn').addEventListener('click', () => this.step());
        document.getElementById('resetBtn').addEventListener('click', () => this.reset());
        
        // Parameter controls
        document.getElementById('applyParamsBtn').addEventListener('click', () => this.applyParameters());
        document.getElementById('injectDrugBtn').addEventListener('click', () => this.injectDrug());
        document.getElementById('resetParamsBtn').addEventListener('click', () => this.resetParameters());
        
        // Tab switching
        document.querySelectorAll('.tab-btn').forEach(btn => {
            btn.addEventListener('click', (e) => this.switchTab(e.target.dataset.tab));
        });
    }
    
    connectWebSocket() {
        const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
        const wsUrl = `${protocol}//${window.location.host}/ws`;
        
        console.log('Connecting to WebSocket:', wsUrl);
        this.ws = new WebSocket(wsUrl);
        
        this.ws.onopen = () => {
            this.isConnected = true;
            this.updateStatus();
            this.showNotification('WebSocket connected successfully', 'success');
        };
        
        this.ws.onmessage = (event) => {
            const message = JSON.parse(event.data);
            this.handleMessage(message);
        };
        
        this.ws.onclose = () => {
            this.isConnected = false;
            this.isRunning = false;
            this.updateStatus();
            this.showNotification('WebSocket connection lost', 'error');
            // Auto reconnect
            setTimeout(() => this.connectWebSocket(), 3000);
        };
        
        this.ws.onerror = (error) => {
            console.error('WebSocket error:', error);
            this.showNotification('WebSocket connection error', 'error');
        };
    }
    
    handleMessage(message) {
        console.log('Received message:', message);
        
        switch(message.action) {
            case 'initialized':
                this.isInitialized = true;
                this.frameData = message.frame;
                this.drawFrame();
                break;
                
            case 'started':
                this.isRunning = true;
                this.showNotification('Simulation started', 'success');
                break;
                
            case 'paused':
                this.isRunning = false;
                this.showNotification('Simulation paused', 'info');
                break;
                
            case 'stepped':
                this.frameData = message.frame;
                this.currentStep = message.step;
                this.drawFrame();
                this.updateStats(message.cell_counts, message.step);
                break;
                
            case 'frame_update':
                this.frameData = message.frame;
                this.currentStep = message.step;
                this.drawFrame();
                this.updateStats(message.cell_counts, message.step);
                break;
                
            case 'reset':
                this.isInitialized = false;
                this.isRunning = false;
                this.currentStep = 0;
                this.frameData = null;
                this.clearCanvas();
                this.showNotification('Simulation reset', 'info');
                break;
                
            case 'config_updated':
                this.showNotification('Parameters updated', 'success');
                break;
                
            case 'drug_injected':
                this.frameData = message.frame;
                this.currentStep = message.step;
                this.drawFrame();
                this.updateStats(message.cell_counts, message.step);
                this.showNotification('Drug injected successfully', 'success');
                break;
                
            case 'error':
                this.showNotification('Error: ' + message.error, 'error');
                break;
                
            case 'warning':
                this.showNotification('Warning: ' + message.warning, 'warning');
                break;
        }
        
        this.updateStatus();
        this.updateButtonStates();
    }
    
    send(action, data = {}) {
        if (!this.isConnected) {
            this.showNotification('WebSocket not connected', 'error');
            return;
        }
        
        const message = { action, ...data };
        this.ws.send(JSON.stringify(message));
        console.log('Sent message:', message);
    }
    
    initialize() {
        const method = document.getElementById('methodSelect').value;
        this.send('initialize', {
            method: method,
            grid_width: 100,
            grid_height: 100
        });
    }
    
    start() {
        this.send('start');
    }
    
    pause() {
        this.send('pause');
    }
    
    step() {
        this.send('step');
    }
    
    reset() {
        this.send('reset');
    }
    
    applyParameters() {
        this.collectCurrentParameters();
        this.send('update_config', {
            config: this.currentParams
        });
    }
    
    injectDrug() {
        this.send('inject_drug', {
            dose: this.currentParams.dose,
            positions: [
                {x: 25, y: 25, radius: 5},  // Top-left corner
                {x: 75, y: 75, radius: 5}   // Bottom-right corner
            ]
        });
        this.showNotification('Drug injection command sent', 'success');
    }
    
    resetParameters() {
        // Reset to default values
        this.currentParams = {
            D_T: 0.05, rho: 0.02, alpha: 0.3, beta: 0.4,
            D_I: 0.2, gamma: 0.1, delta: 0.01, chi: 0.0,
            D_C: 0.8, eta: 0.02, dose: 5.0
        };
        this.updateParameterDisplays();
        this.showNotification('Parameters reset to default values', 'info');
    }
    
    initializeParameterControls() {
        // Add event listeners for all sliders
        Object.keys(this.currentParams).forEach(param => {
            const slider = document.getElementById(param);
            const valueDisplay = document.getElementById(param + '_value');
            
            if (slider && valueDisplay) {
                slider.addEventListener('input', (e) => {
                    const value = parseFloat(e.target.value);
                    this.currentParams[param] = value;
                    valueDisplay.textContent = value.toFixed(3);
                });
            }
        });
    }
    
    collectCurrentParameters() {
        // Collect current values from all sliders
        Object.keys(this.currentParams).forEach(param => {
            const slider = document.getElementById(param);
            if (slider) {
                this.currentParams[param] = parseFloat(slider.value);
            }
        });
    }
    
    updateParameterDisplays() {
        // Update all parameter displays
        Object.keys(this.currentParams).forEach(param => {
            const valueDisplay = document.getElementById(param + '_value');
            const slider = document.getElementById(param);
            if (valueDisplay) {
                valueDisplay.textContent = this.currentParams[param].toFixed(3);
            }
            if (slider) {
                slider.value = this.currentParams[param];
            }
        });
    }
    
    switchTab(tabName) {
        // Switch parameter tabs
        document.querySelectorAll('.tab-btn').forEach(btn => {
            btn.classList.remove('active');
        });
        document.querySelectorAll('.tab-content').forEach(content => {
            content.classList.remove('active');
        });
        
        document.querySelector(`[data-tab="${tabName}"]`).classList.add('active');
        document.getElementById(`${tabName}-tab`).classList.add('active');
    }
    
    drawFrame() {
        if (!this.frameData) {
            console.log('No frame data to draw');
            this.clearCanvas();
            return;
        }
        
        console.log('Drawing frame, data length:', this.frameData.length);
        
        try {
            const imageData = this.ctx.createImageData(this.canvas.width, this.canvas.height);
            const data = imageData.data;
            
            const gridSize = 100; // Assume 100x100 grid
            
            // Clear canvas first
            this.ctx.fillStyle = '#000';
            this.ctx.fillRect(0, 0, this.canvas.width, this.canvas.height);
            
            // Calculate scaling factors
            const scaleX = this.canvas.width / gridSize;
            const scaleY = this.canvas.height / gridSize;
            
            // Draw each grid cell
            for (let row = 0; row < gridSize; row++) {
                for (let col = 0; col < gridSize; col++) {
                    const pixel = this.frameData[row][col];
                    const r = Math.floor(pixel[0] * 255);     // Red - Tumor
                    const g = Math.floor(pixel[1] * 255);     // Green - Immune
                    const b = Math.floor(pixel[2] * 255);     // Blue - Drug
                    
                    // Draw scaled pixels
                    for (let dy = 0; dy < scaleY; dy++) {
                        for (let dx = 0; dx < scaleX; dx++) {
                            const x = Math.floor(col * scaleX + dx);
                            const y = Math.floor(row * scaleY + dy);
                            
                            if (x < this.canvas.width && y < this.canvas.height) {
                                const idx = (y * this.canvas.width + x) * 4;
                                data[idx] = r;
                                data[idx + 1] = g;
                                data[idx + 2] = b;
                                data[idx + 3] = 255; // Alpha
                            }
                        }
                    }
                }
            }
            
            this.ctx.putImageData(imageData, 0, 0);
            console.log('Frame drawn successfully');
            
        } catch (error) {
            console.error('Error drawing frame:', error);
        }
    }
    
    clearCanvas() {
        this.ctx.fillStyle = '#000';
        this.ctx.fillRect(0, 0, this.canvas.width, this.canvas.height);
    }
    
    updateStats(cellCounts, step) {
        if (cellCounts) {
            const tumorCount = cellCounts.tumor[cellCounts.tumor.length - 1] || 0;
            const immuneCount = cellCounts.immune[cellCounts.immune.length - 1] || 0;
            const drugCount = cellCounts.drug[cellCounts.drug.length - 1] || 0;
            
            this.animateValue('tumorCount', Math.round(tumorCount));
            this.animateValue('immuneCount', Math.round(immuneCount));
            this.animateValue('drugCount', Math.round(drugCount));
        }
        
        if (step !== undefined) {
            this.animateValue('timeStep', step);
        }
    }
    
    animateValue(elementId, targetValue) {
        const element = document.getElementById(elementId);
        if (!element) return;
        
        const currentValue = parseFloat(element.textContent) || 0;
        const difference = targetValue - currentValue;
        const duration = 300; // Animation duration (ms)
        const steps = 20;
        const stepValue = difference / steps;
        let currentStep = 0;
        
        const animation = setInterval(() => {
            currentStep++;
            const newValue = currentValue + (stepValue * currentStep);
            element.textContent = Math.round(newValue);
            
            if (currentStep >= steps) {
                clearInterval(animation);
                element.textContent = targetValue;
            }
        }, duration / steps);
    }
    
    updateStatus() {
        const statusText = `Status: ${this.isInitialized ? 'Initialized' : 'Not Initialized'} | ` +
                          `Running: ${this.isRunning ? 'Yes' : 'No'} | ` +
                          `Connected: ${this.isConnected ? 'Yes' : 'No'}`;
        
        document.getElementById('simStatus').textContent = 
            `${this.isInitialized ? 'Initialized' : 'Not Initialized'} | ${this.isRunning ? 'Running' : 'Stopped'}`;
        document.getElementById('wsStatus').textContent = 
            this.isConnected ? 'Connected' : 'Disconnected';
        
        // Update connection status style
        const wsStatusElement = document.getElementById('wsStatus');
        if (this.isConnected) {
            wsStatusElement.classList.add('connected');
            wsStatusElement.classList.remove('disconnected');
        } else {
            wsStatusElement.classList.add('disconnected');
            wsStatusElement.classList.remove('connected');
        }
    }
    
    updateButtonStates() {
        document.getElementById('initBtn').disabled = this.isInitialized;
        document.getElementById('startBtn').disabled = !this.isInitialized || this.isRunning;
        document.getElementById('pauseBtn').disabled = !this.isInitialized || !this.isRunning;
        document.getElementById('stepBtn').disabled = !this.isInitialized || this.isRunning;
        document.getElementById('applyParamsBtn').disabled = !this.isInitialized;
        document.getElementById('injectDrugBtn').disabled = !this.isInitialized;
    }
    
    showNotification(message, type = 'info') {
        // Create notification element
        const notification = document.createElement('div');
        notification.className = `notification notification-${type}`;
        notification.textContent = message;
        
        // Add styles
        Object.assign(notification.style, {
            position: 'fixed',
            top: '20px',
            right: '20px',
            padding: '12px 20px',
            borderRadius: '8px',
            color: 'white',
            fontWeight: '600',
            zIndex: '1000',
            opacity: '0',
            transform: 'translateX(100%)',
            transition: 'all 0.3s ease',
            maxWidth: '300px',
            wordWrap: 'break-word'
        });
        
        // Set colors
        const colors = {
            success: 'rgba(34, 197, 94, 0.9)',
            error: 'rgba(239, 68, 68, 0.9)',
            warning: 'rgba(234, 179, 8, 0.9)',
            info: 'rgba(59, 130, 246, 0.9)'
        };
        notification.style.background = colors[type] || colors.info;
        
        // Add to page
        document.body.appendChild(notification);
        
        // Show animation
        setTimeout(() => {
            notification.style.opacity = '1';
            notification.style.transform = 'translateX(0)';
        }, 100);
        
        // Auto remove
        setTimeout(() => {
            notification.style.opacity = '0';
            notification.style.transform = 'translateX(100%)';
            setTimeout(() => {
                if (notification.parentNode) {
                    notification.parentNode.removeChild(notification);
                }
            }, 300);
        }, 3000);
    }
}

// Add notification styles
const style = document.createElement('style');
style.textContent = `
    .notification {
        font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
        box-shadow: 0 4px 12px rgba(0, 0, 0, 0.2);
        backdrop-filter: blur(10px);
    }
`;
document.head.appendChild(style);

// Initialize client when DOM is loaded
document.addEventListener('DOMContentLoaded', () => {
    const client = new SimulationClient();
    window.simulationClient = client; // Global access
});
