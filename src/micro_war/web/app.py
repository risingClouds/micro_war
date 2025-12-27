"""
Web应用程序
提供基于FastAPI和WebSocket的实时仿真Web界面
"""

import asyncio
import json
import logging
from pathlib import Path
from typing import Dict, Any, List

import numpy as np
import uvicorn
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.staticfiles import StaticFiles
from fastapi.responses import HTMLResponse
from fastapi.middleware.cors import CORSMiddleware

from micro_war.main import MicroWarSimulator

logger = logging.getLogger(__name__)

app = FastAPI(title="Micro-War Simulation Platform", version="2.0.0")

# CORS中间件
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 静态文件服务
web_dir = Path(__file__).parent
static_dir = web_dir / "static"
templates_dir = web_dir / "templates"
static_dir.mkdir(exist_ok=True)
templates_dir.mkdir(exist_ok=True)

app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

# WebSocket连接管理器
class ConnectionManager:
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.simulator = None
        self.simulation_task = None
        self.is_running = False

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        logger.info(f"WebSocket连接已建立，当前连接数: {len(self.active_connections)}")

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        logger.info(f"WebSocket连接已断开，当前连接数: {len(self.active_connections)}")

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections[:]:  # 创建副本避免迭代时修改
            try:
                await connection.send_text(message)
            except:
                self.active_connections.remove(connection)

manager = ConnectionManager()

@app.get("/", response_class=HTMLResponse)
async def get_web_interface():
    """返回Web界面"""
    html_file = Path(__file__).parent / "templates" / "index.html"
    if html_file.exists():
        return HTMLResponse(content=html_file.read_text(encoding='utf-8'))
    else:
        return HTMLResponse(content=get_default_html())

@app.get("/api/status")
async def get_status():
    """获取仿真状态"""
    return {
        "status": "running" if manager.is_running else "stopped",
        "connections": len(manager.active_connections),
        "simulator_initialized": manager.simulator is not None
    }

@app.get("/api/config")
async def get_config():
    """获取仿真配置"""
    from micro_war.config import (
        GRID_H, GRID_W, D_TUMOR, RHO_T, ALPHA, BETA,
        D_IMMUNE, GAMMA, DELTA, D_DRUG, ETA, DOSE_RATE, INJECT_STEP,
        DT, TOTAL_STEPS, PLOT_INTERVAL
    )
    return {
        "grid_size": {"height": GRID_H, "width": GRID_W},
        "parameters": {
            "tumor": {
                "diffusion": D_TUMOR,
                "growth_rate": RHO_T,
                "immune_kill": ALPHA,
                "drug_kill": BETA
            },
            "immune": {
                "diffusion": D_IMMUNE,
                "recruitment": GAMMA,
                "death_rate": DELTA
            },
            "drug": {
                "diffusion": D_DRUG,
                "decay": ETA,
                "dose_rate": DOSE_RATE,
                "inject_step": INJECT_STEP
            }
        },
        "simulation": {
            "dt": DT,
            "total_steps": TOTAL_STEPS,
            "plot_interval": PLOT_INTERVAL
        }
    }

@app.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    """WebSocket端点"""
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            message = json.loads(data)
            
            await handle_websocket_message(message, websocket)
            
    except WebSocketDisconnect:
        manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket错误: {e}")
        manager.disconnect(websocket)

async def handle_websocket_message(message: Dict[str, Any], websocket: WebSocket):
    """处理WebSocket消息"""
    action = message.get("action")
    
    if action == "initialize":
        await handle_initialize(message, websocket)
    elif action == "start":
        await handle_start(websocket)
    elif action == "pause":
        await handle_pause(websocket)
    elif action == "reset":
        await handle_reset(websocket)
    elif action == "step":
        await handle_step(websocket)
    elif action == "update_config":
        await handle_update_config(message, websocket)
    elif action == "inject_drug":
        await handle_inject_drug(message, websocket)
    else:
        await manager.send_personal_message(
            json.dumps({"error": f"未知操作: {action}"}), websocket
        )

async def handle_initialize(message: Dict[str, Any], websocket: WebSocket):
    """初始化仿真器"""
    try:
        method = message.get("method", "fdm")
        nx = message.get("grid_width", 100)
        ny = message.get("grid_height", 100)
        
        manager.simulator = MicroWarSimulator(method=method, nx=nx, ny=ny)
        manager.simulator.initialize()
        
        # 发送初始状态
        initial_frame = manager.simulator.get_rgb_frame()
        
        response = {
            "action": "initialized",
            "success": True,
            "frame": initial_frame.tolist(),
            "shape": initial_frame.shape
        }
        
        await manager.send_personal_message(json.dumps(response), websocket)
        
    except Exception as e:
        await manager.send_personal_message(
            json.dumps({"error": f"初始化失败: {str(e)}"}), websocket
        )

async def handle_start(websocket: WebSocket):
    """开始仿真"""
    if not manager.simulator:
        await manager.send_personal_message(
            json.dumps({"error": "请先初始化仿真器"}), websocket
        )
        return
    
    if manager.is_running:
        await manager.send_personal_message(
            json.dumps({"warning": "仿真已在运行中"}), websocket
        )
        return
    
    manager.is_running = True
    manager.simulation_task = asyncio.create_task(run_simulation_loop())
    
    await manager.send_personal_message(
        json.dumps({"action": "started", "success": True}), websocket
    )

async def handle_pause(websocket: WebSocket):
    """暂停仿真"""
    manager.is_running = False
    
    if manager.simulation_task:
        manager.simulation_task.cancel()
        manager.simulation_task = None
    
    await manager.send_personal_message(
        json.dumps({"action": "paused", "success": True}), websocket
    )

async def handle_reset(websocket: WebSocket):
    """重置仿真"""
    await handle_pause(websocket)
    manager.simulator = None
    
    await manager.send_personal_message(
        json.dumps({"action": "reset", "success": True}), websocket
    )

async def handle_step(websocket: WebSocket):
    """单步仿真"""
    if not manager.simulator:
        await manager.send_personal_message(
            json.dumps({"error": "请先初始化仿真器"}), websocket
        )
        return
    
    try:
        # 执行单步
        step = len(manager.simulator.history['time'])
        manager.simulator.step(step)
        manager.simulator.save_state(step)
        
        # 发送新帧
        frame = manager.simulator.get_rgb_frame()
        response = {
            "action": "stepped",
            "success": True,
            "step": step,
            "frame": frame.tolist(),
            "cell_counts": manager.simulator.history['cell_counts']
        }
        
        await manager.send_personal_message(json.dumps(response), websocket)
        
    except Exception as e:
        await manager.send_personal_message(
            json.dumps({"error": f"单步执行失败: {str(e)}"}), websocket
        )

async def handle_update_config(message: Dict[str, Any], websocket: WebSocket):
    """更新配置参数"""
    try:
        config = message.get("config", {})
        
        # 更新全局配置
        from micro_war import config as cfg
        for key, value in config.items():
            if hasattr(cfg, key):
                setattr(cfg, key, value)
        
        # 更新仿真器参数（如果仿真器已初始化）
        if manager.simulator:
            # 更新实体参数
            param_mapping = {
                'D_T': ('D_TUMOR', 'D_I', 'D_C'),
                'rho': 'RHO_T',
                'alpha': 'ALPHA', 
                'beta': 'BETA',
                'D_I': ('D_IMMUNE', 'D_T', 'D_C'),
                'gamma': 'GAMMA',
                'delta': 'DELTA',
                'chi': None,  # 趋化性系数，特殊处理
                'D_C': ('D_DRUG', 'D_T', 'D_I'),
                'eta': 'ETA',
                'dose': 'DOSE_RATE'
            }
            
            for param_name, value in config.items():
                if param_name in param_mapping:
                    cfg_names = param_mapping[param_name]
                    if isinstance(cfg_names, tuple):
                        # 更新多个相关参数
                        for cfg_name in cfg_names:
                            if hasattr(cfg, cfg_name):
                                setattr(cfg, cfg_name, value)
                    elif cfg_names and hasattr(cfg, cfg_names):
                        setattr(cfg, cfg_names, value)
            
            logger.info(f"Parameters updated: {config}")
        
        await manager.send_personal_message(
            json.dumps({"action": "config_updated", "success": True, "config": config}), websocket
        )
        
    except Exception as e:
        await manager.send_personal_message(
            json.dumps({"error": f"Configuration update failed: {str(e)}"}), websocket
        )

async def handle_inject_drug(message: Dict[str, Any], websocket: WebSocket):
    """处理药物注射"""
    try:
        if not manager.simulator:
            await manager.send_personal_message(
                json.dumps({"error": "请先初始化仿真器"}), websocket
            )
            return
        
        dose = message.get("dose", 5.0)
        positions = message.get("positions", [])
        
        # 获取当前药物网格
        current_drug = manager.simulator.drug.grid.copy()
        
        # 在指定位置添加药物
        for pos in positions:
            x, y = pos.get("x", 0), pos.get("y", 0)
            radius = pos.get("radius", 3)
            
            # 在指定区域内添加药物
            for i in range(max(0, y - radius), min(manager.simulator.ny, y + radius + 1)):
                for j in range(max(0, x - radius), min(manager.simulator.nx, x + radius + 1)):
                    distance = ((i - y) ** 2 + (j - x) ** 2) ** 0.5
                    if distance <= radius:
                        current_drug[i, j] += dose / (radius ** 2 * 3.14159)
        
        # 更新药物浓度
        manager.simulator.drug.grid = np.clip(current_drug, 0.0, 1.0)
        
        # 保存当前状态
        current_step = len(manager.simulator.history['time'])
        manager.simulator.save_state(current_step)
        
        # 发送更新帧
        frame = manager.simulator.get_rgb_frame()
        response = {
            "action": "drug_injected",
            "success": True,
            "frame": frame.tolist(),
            "cell_counts": manager.simulator.history['cell_counts'],
            "step": current_step
        }
        
        await manager.send_personal_message(json.dumps(response), websocket)
        
    except Exception as e:
        await manager.send_personal_message(
            json.dumps({"error": f"药物注射失败: {str(e)}"}), websocket
        )

async def run_simulation_loop():
    """运行仿真循环"""
    step = 0
    max_steps = 2000
    
    while manager.is_running and step < max_steps:
        try:
            # 执行仿真步
            manager.simulator.step(step)
            manager.simulator.save_state(step)
            
            # 发送新帧
            frame = manager.simulator.get_rgb_frame()
            response = {
                "action": "frame_update",
                "step": step,
                "frame": frame.tolist(),
                "cell_counts": manager.simulator.history['cell_counts']
            }
            
            await manager.broadcast(json.dumps(response))
            
            step += 1
            
            # 控制仿真速度
            await asyncio.sleep(0.05)  # 50ms延迟
            
        except Exception as e:
            logger.error(f"仿真循环出错: {e}")
            break
    
    manager.is_running = False

def get_default_html() -> str:
    """获取默认HTML界面"""
    return """
<!DOCTYPE html>
<html lang="zh-CN">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>微观战争仿真平台</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            margin: 0;
            padding: 20px;
            background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
            color: white;
        }
        .container {
            max-width: 1200px;
            margin: 0 auto;
        }
        .header {
            text-align: center;
            margin-bottom: 30px;
        }
        .controls {
            background: rgba(255,255,255,0.1);
            padding: 20px;
            border-radius: 10px;
            margin-bottom: 20px;
            backdrop-filter: blur(10px);
        }
        .visualization {
            background: rgba(255,255,255,0.1);
            padding: 20px;
            border-radius: 10px;
            text-align: center;
            backdrop-filter: blur(10px);
        }
        canvas {
            border: 2px solid rgba(255,255,255,0.3);
            border-radius: 5px;
            max-width: 100%;
        }
        button {
            background: rgba(255,255,255,0.2);
            color: white;
            border: 1px solid rgba(255,255,255,0.3);
            padding: 10px 20px;
            margin: 5px;
            border-radius: 5px;
            cursor: pointer;
            font-size: 14px;
            transition: all 0.3s;
        }
        button:hover {
            background: rgba(255,255,255,0.3);
            transform: translateY(-2px);
        }
        button:disabled {
            opacity: 0.5;
            cursor: not-allowed;
        }
        .status {
            background: rgba(0,0,0,0.2);
            padding: 10px;
            border-radius: 5px;
            margin: 10px 0;
        }
        .stats {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(200px, 1fr));
            gap: 15px;
            margin-top: 20px;
        }
        .stat-card {
            background: rgba(255,255,255,0.1);
            padding: 15px;
            border-radius: 8px;
            text-align: center;
        }
        .stat-value {
            font-size: 24px;
            font-weight: bold;
            margin: 5px 0;
        }
    </style>
</head>
<body>
    <div class="container">
        <div class="header">
            <h1>🔬 微观战争：肿瘤-免疫-药物动态交互仿真</h1>
            <p>实时观察肿瘤生长、免疫反应和药物治疗的三方博弈</p>
        </div>
        
        <div class="controls">
            <h3>🎮 仿真控制</h3>
            <button id="initBtn">初始化</button>
            <button id="startBtn" disabled>开始</button>
            <button id="pauseBtn" disabled>暂停</button>
            <button id="stepBtn" disabled>单步</button>
            <button id="resetBtn">重置</button>
            
            <div class="status" id="status">
                状态: 未初始化 | 连接: 断开
            </div>
        </div>
        
        <div class="visualization">
            <h3>🎨 实时可视化</h3>
            <canvas id="simulationCanvas" width="600" height="600"></canvas>
            
            <div class="stats">
                <div class="stat-card">
                    <div>🔴 肿瘤细胞</div>
                    <div class="stat-value" id="tumorCount">0</div>
                </div>
                <div class="stat-card">
                    <div>🟢 免疫细胞</div>
                    <div class="stat-value" id="immuneCount">0</div>
                </div>
                <div class="stat-card">
                    <div>🔵 药物浓度</div>
                    <div class="stat-value" id="drugCount">0</div>
                </div>
                <div class="stat-card">
                    <div>⏱️ 时间步</div>
                    <div class="stat-value" id="timeStep">0</div>
                </div>
            </div>
        </div>
    </div>
    
    <script>
        class SimulationClient {
            constructor() {
                this.ws = null;
                this.canvas = document.getElementById('simulationCanvas');
                this.ctx = this.canvas.getContext('2d');
                this.isConnected = false;
                this.isInitialized = false;
                this.isRunning = false;
                
                this.setupEventListeners();
                this.connectWebSocket();
            }
            
            setupEventListeners() {
                document.getElementById('initBtn').addEventListener('click', () => this.initialize());
                document.getElementById('startBtn').addEventListener('click', () => this.start());
                document.getElementById('pauseBtn').addEventListener('click', () => this.pause());
                document.getElementById('stepBtn').addEventListener('click', () => this.step());
                document.getElementById('resetBtn').addEventListener('click', () => this.reset());
            }
            
            connectWebSocket() {
                const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:';
                const wsUrl = `${protocol}//${window.location.host}/ws`;
                
                this.ws = new WebSocket(wsUrl);
                
                this.ws.onopen = () => {
                    this.isConnected = true;
                    this.updateStatus();
                };
                
                this.ws.onmessage = (event) => {
                    const message = JSON.parse(event.data);
                    this.handleMessage(message);
                };
                
                this.ws.onclose = () => {
                    this.isConnected = false;
                    this.isRunning = false;
                    this.updateStatus();
                    // 自动重连
                    setTimeout(() => this.connectWebSocket(), 3000);
                };
                
                this.ws.onerror = (error) => {
                    console.error('WebSocket错误:', error);
                };
            }
            
            handleMessage(message) {
                console.log('收到消息:', message);
                
                switch(message.action) {
                    case 'initialized':
                        this.isInitialized = true;
                        this.drawFrame(message.frame);
                        break;
                    case 'started':
                        this.isRunning = true;
                        break;
                    case 'paused':
                        this.isRunning = false;
                        break;
                    case 'stepped':
                    case 'frame_update':
                        this.drawFrame(message.frame);
                        this.updateStats(message.cell_counts, message.step);
                        break;
                    case 'reset':
                        this.isInitialized = false;
                        this.isRunning = false;
                        this.ctx.clearRect(0, 0, this.canvas.width, this.canvas.height);
                        break;
                    case 'error':
                        alert('错误: ' + message.error);
                        break;
                }
                
                this.updateStatus();
            }
            
            send(action, data = {}) {
                if (!this.isConnected) return;
                
                const message = { action, ...data };
                this.ws.send(JSON.stringify(message));
            }
            
            initialize() {
                this.send('initialize', {
                    method: 'fdm',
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
            
            drawFrame(frameData) {
                const imageData = this.ctx.createImageData(this.canvas.width, this.canvas.height);
                const data = imageData.data;
                
                for (let i = 0; i < frameData.length; i++) {
                    const row = Math.floor(i / 100);
                    const col = i % 100;
                    
                    // 缩放到画布尺寸
                    for (let dy = 0; dy < 6; dy++) {
                        for (let dx = 0; dx < 6; dx++) {
                            const x = col * 6 + dx;
                            const y = row * 6 + dy;
                            const idx = (y * this.canvas.width + x) * 4;
                            
                            data[idx] = Math.floor(frameData[i][0] * 255);     // R
                            data[idx + 1] = Math.floor(frameData[i][1] * 255); // G
                            data[idx + 2] = Math.floor(frameData[i][2] * 255); // B
                            data[idx + 3] = 255;                              // A
                        }
                    }
                }
                
                this.ctx.putImageData(imageData, 0, 0);
            }
            
            updateStats(cellCounts, step) {
                if (cellCounts) {
                    document.getElementById('tumorCount').textContent = 
                        Math.round(cellCounts.tumor[cellCounts.tumor.length - 1] || 0);
                    document.getElementById('immuneCount').textContent = 
                        Math.round(cellCounts.immune[cellCounts.immune.length - 1] || 0);
                    document.getElementById('drugCount').textContent = 
                        Math.round(cellCounts.drug[cellCounts.drug.length - 1] || 0);
                }
                
                if (step !== undefined) {
                    document.getElementById('timeStep').textContent = step;
                }
            }
            
            updateStatus() {
                const statusText = `状态: ${this.isInitialized ? '已初始化' : '未初始化'} | ` +
                                  `运行: ${this.isRunning ? '是' : '否'} | ` +
                                  `连接: ${this.isConnected ? '已连接' : '断开'}`;
                
                document.getElementById('status').textContent = statusText;
                
                // 更新按钮状态
                document.getElementById('initBtn').disabled = this.isInitialized;
                document.getElementById('startBtn').disabled = !this.isInitialized || this.isRunning;
                document.getElementById('pauseBtn').disabled = !this.isInitialized || !this.isRunning;
                document.getElementById('stepBtn').disabled = !this.isInitialized || this.isRunning;
            }
        }
        
        // 启动客户端
        const client = new SimulationClient();
    </script>
</body>
</html>
    """

def run_web_server(host: str = "127.0.0.1", port: int = 8000):
    """运行Web服务器"""
    logger.info(f"启动Web服务器: http://{host}:{port}")
    
    # 创建必要的目录
    web_dir = Path(__file__).parent
    static_dir = web_dir / "static"
    templates_dir = web_dir / "templates"
    static_dir.mkdir(exist_ok=True)
    templates_dir.mkdir(exist_ok=True)
    
    # 保存HTML模板
    html_file = templates_dir / "index.html"
    if not html_file.exists():
        html_file.write_text(get_default_html(), encoding='utf-8')
    
    uvicorn.run(app, host=host, port=port, log_level="info")

if __name__ == "__main__":
    run_web_server()
