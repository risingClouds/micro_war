"""
Micro-War: Spatiotemporal Simulation of Tumor-Immune-Drug Dynamics
Main entry file - Integrates FDM and FEM solvers, providing multiple running modes
"""

import argparse
import sys
import os
import time
import logging
from pathlib import Path
from typing import Dict, Any, Optional

import numpy as np

# 导入配置和组件
from micro_war.config import *
from micro_war.entities.tumor import Tumor
from micro_war.entities.immune import Immune
from micro_war.entities.drug import Drug
from micro_war.solvers.fem_solver import FEMSolver
from micro_war.visualization.interactive_viz import InteractiveVisualizer
from micro_war.utils.vis import save_simulation_frames, create_animation, plot_cell_counts

# 设置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class MicroWarSimulator:
    """微观战争仿真器主类"""
    
    def __init__(self, method: str = "fdm", nx: int = GRID_W, ny: int = GRID_H):
        self.method = method
        self.nx = nx
        self.ny = ny
        
        # 初始化组件
        self.tumor = None
        self.immune = None
        self.drug = None
        self.fem_simulator = None
        
        # 存储历史数据
        self.history = {
            'tumor': [],
            'immune': [],
            'drug': [],
            'time': [],
            'cell_counts': {'tumor': [], 'immune': [], 'drug': []}
        }
        
    def initialize(self):
        """初始化仿真组件"""
        logger.info(f"初始化仿真器 - 方法: {self.method}, 网格: {self.nx}x{self.ny}")
        
        if self.method == "fdm":
            self._initialize_fdm()
        elif self.method == "fem":
            self._initialize_fem()
        else:
            raise ValueError(f"不支持的求解方法: {self.method}")
    
    def _initialize_fdm(self):
        """初始化有限差分方法"""
        self.tumor = Tumor(self.ny, self.nx)
        self.immune = Immune(self.ny, self.nx)
        self.drug = Drug(self.ny, self.nx)
        
    def _initialize_fem(self):
        """初始化有限元方法"""
        try:
            from micro_war.entities.fem_entities import FEMTumor, FEMImmune, FEMDrug
            self.tumor = FEMTumor(self.nx, self.ny)
            self.immune = FEMImmune(self.nx, self.ny)
            self.drug = FEMDrug(self.nx, self.ny)
            
            # 尝试使用scikit-fem求解器
            try:
                from micro_war.solvers.scikit_fem_solver import ScikitFEMSolver
                self.fem_simulator = ScikitFEMSolver(self.nx, self.ny)
                logger.info("scikit-fem有限元方法初始化成功")
            except ImportError:
                from micro_war.solvers.fem_solver import FEMSolver
                self.fem_simulator = FEMSolver(self.nx, self.ny)
                logger.info("FEniCS有限元方法初始化成功")
                
        except ImportError as e:
            logger.error(f"有限元库未安装: {e}")
            logger.info("使用FDM作为备选方案")
            self._initialize_fdm()
    
    def step(self, step: int, dt: float = DT):
        """执行一个时间步"""
        if self.method == "fdm":
            self._step_fdm(step, dt)
        elif self.method == "fem":
            self._step_fem(step, dt)
    
    def _step_fdm(self, step: int, dt: float):
        """FDM时间步进"""
        # 备份当前状态
        current_tumor = self.tumor.grid.copy()
        current_immune = self.immune.grid.copy()
        current_drug = self.drug.grid.copy()
        
        # 更新各组件（解耦更新）
        self.tumor.update(dt, current_immune, current_drug)
        self.immune.update(dt, current_tumor)
        self.drug.update(dt, step)
    
    def _step_fem(self, step: int, dt: float):
        """FEM时间步进"""
        # 首先调用FEM实体的update方法处理特殊逻辑（如加药）
        self.tumor.update(dt, self.immune.grid, self.drug.grid)
        self.immune.update(dt, self.tumor.grid)
        self.drug.update(dt, step)
        
        # 然后使用FEM求解器进行数值求解
        tumor_new, immune_new, drug_new = self.fem_simulator.step(
            self.tumor, self.immune, self.drug, step, dt
        )
        self.tumor.grid = tumor_new
        self.immune.grid = immune_new
        self.drug.grid = drug_new
    
    def save_state(self, step: int):
        """保存当前状态"""
        self.history['tumor'].append(self.tumor.grid.copy())
        self.history['immune'].append(self.immune.grid.copy())
        self.history['drug'].append(self.drug.grid.copy())
        self.history['time'].append(step)
        
        # 计算细胞总数
        tumor_count = np.sum(self.tumor.grid)
        immune_count = np.sum(self.immune.grid)
        drug_count = np.sum(self.drug.grid)
        
        self.history['cell_counts']['tumor'].append(tumor_count)
        self.history['cell_counts']['immune'].append(immune_count)
        self.history['cell_counts']['drug'].append(drug_count)
    
    def run_simulation(self, total_steps: int = TOTAL_STEPS, 
                      save_interval: int = PLOT_INTERVAL,
                      verbose: bool = True) -> Dict[str, Any]:
        """运行完整仿真"""
        logger.info(f"开始仿真 - 总步数: {total_steps}, 保存间隔: {save_interval}")
        
        start_time = time.time()
        
        for step in range(total_steps):
            self.step(step)
            
            if step % save_interval == 0:
                self.save_state(step)
                
                if verbose and step % 100 == 0:
                    tumor_count = np.sum(self.tumor.grid)
                    immune_count = np.sum(self.immune.grid)
                    drug_count = np.sum(self.drug.grid)
                    elapsed = time.time() - start_time
                    
                    logger.info(f"步骤 {step:4d}: 肿瘤={tumor_count:.1f}, "
                              f"免疫={immune_count:.1f}, 药物={drug_count:.1f} "
                              f"(耗时 {elapsed:.1f}s)")
        
        total_time = time.time() - start_time
        logger.info(f"仿真完成 - 总耗时: {total_time:.2f}s")
        
        return self.history
    
    def get_rgb_frame(self) -> np.ndarray:
        """获取当前RGB帧"""
        rgb_stack = np.zeros((self.ny, self.nx, 3))
        rgb_stack[:,:,0] = self.tumor.grid  # Red: Tumor
        rgb_stack[:,:,1] = self.immune.grid  # Green: Immune
        rgb_stack[:,:,2] = self.drug.grid   # Blue: Drug
        return np.clip(rgb_stack * 1.2, 0, 1)  # 稍微增强亮度

def run_cli_simulation(args):
    """运行命令行仿真"""
    simulator = MicroWarSimulator(method=args.method)
    simulator.initialize()
    
    # 运行仿真
    history = simulator.run_simulation(
        total_steps=args.steps,
        save_interval=args.interval,
        verbose=args.verbose
    )
    
    # 保存结果
    if args.save_frames:
        output_dir = Path("output")
        output_dir.mkdir(exist_ok=True)
        save_simulation_frames(history['tumor'], history['immune'], history['drug'])
        logger.info(f"帧图像已保存到 {output_dir}")
    
    if args.save_animation:
        create_animation(history['tumor'], history['immune'], history['drug'])
        logger.info("动画已保存")
    
    if args.save_plot:
        plot_cell_counts(
            history['cell_counts']['tumor'],
            history['cell_counts']['immune'], 
            history['cell_counts']['drug'],
            history['time']
        )
        logger.info("细胞数量曲线已保存")
    
    return history

def run_interactive_simulation():
    """运行交互式仿真"""
    simulator = MicroWarSimulator(method="fdm")
    simulator.initialize()
    
    visualizer = InteractiveVisualizer()
    visualizer.run(debug=True)

def main():
    """主函数"""
    parser = argparse.ArgumentParser(
        description="Micro-War: Spatiotemporal Simulation of Tumor-Immune-Drug Dynamics"
    )
    
    # 运行模式
    parser.add_argument("--mode", choices=["cli", "web", "interactive"], 
                       default="cli", help="运行模式")
    parser.add_argument("--method", choices=["fdm", "fem"], 
                       default="fdm", help="数值方法")
    
    # 仿真参数
    parser.add_argument("--steps", type=int, default=TOTAL_STEPS, 
                       help="总仿真步数")
    parser.add_argument("--interval", type=int, default=PLOT_INTERVAL, 
                       help="保存间隔")
    parser.add_argument("--verbose", action="store_true", default=True,
                       help="详细输出")
    
    # 输出选项
    parser.add_argument("--save-frames", action="store_true", 
                       help="保存每一帧图像")
    parser.add_argument("--save-animation", action="store_true", 
                       help="保存动画视频")
    parser.add_argument("--save-plot", action="store_true", 
                       help="保存细胞数量变化曲线")
    
    # Web服务器选项
    parser.add_argument("--host", default="127.0.0.1", help="服务器地址")
    parser.add_argument("--port", type=int, default=8000, help="服务器端口")
    
    args = parser.parse_args()
    
    try:
        if args.mode == "cli":
            run_cli_simulation(args)
        elif args.mode == "interactive":
            run_interactive_simulation()
        elif args.mode == "web":
            from micro_war.web.app import run_web_server
            run_web_server(args.host, args.port)
    except KeyboardInterrupt:
        logger.info("仿真被用户中断")
    except Exception as e:
        logger.error(f"仿真出错: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
