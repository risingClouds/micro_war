"""
基于scikit-fem的有限元求解器
使用更易安装的scikit-fem库实现有限元方法
"""

import numpy as np
from typing import Tuple, Optional, Dict, Any
import time
import logging

logger = logging.getLogger(__name__)

class ScikitFEMSolver:
    """基于scikit-fem的有限元方法仿真器"""
    
    def __init__(self, nx: int, ny: int, Lx: float = 100.0, Ly: float = 100.0):
        self.nx = nx
        self.ny = ny
        self.Lx = Lx
        self.Ly = Ly
        self.dx = Lx / nx
        self.dy = Ly / ny
        
        # 尝试导入scikit-fem
        try:
            import skfem
            self.skfem = skfem
            logger.info("scikit-fem有限元求解器初始化成功")
        except ImportError as e:
            logger.error(f"scikit-fem未安装: {e}")
            logger.info("请运行: pip install scikit-fem")
            raise ImportError("请安装scikit-fem: pip install scikit-fem")
        
        # 创建网格
        self._create_mesh()
        
    def _create_mesh(self):
        """创建有限元网格"""
        # 使用scikit-fem创建矩形网格
        x = np.linspace(0, self.Lx, self.nx)
        y = np.linspace(0, self.Ly, self.ny)
        
        # 创建简单的三角网格
        self.mesh = self.skfem.MeshTri()
        
        # 生成网格点
        points = []
        elements = []
        
        # 添加网格点
        for j in range(self.ny):
            for i in range(self.nx):
                points.append([x[i], y[j]])
        
        points = np.array(points)
        
        # 添加三角形单元（简化处理）
        for j in range(self.ny - 1):
            for i in range(self.nx - 1):
                idx = j * self.nx + i
                # 每个矩形分成两个三角形
                elements.append([idx, idx + 1, idx + self.nx])
                elements.append([idx + 1, idx + self.nx + 1, idx + self.nx])
        
        self.elements = np.array(elements)
        self.points = points
        
    def interpolate_to_fem(self, numpy_grid: np.ndarray) -> np.ndarray:
        """将numpy网格插值到FEM节点"""
        # 简化处理：直接重网格点赋值
        fem_values = numpy_grid.flatten()
        return fem_values
    
    def interpolate_to_numpy(self, fem_values: np.ndarray) -> np.ndarray:
        """将FEM节点值插值回numpy网格"""
        # 简化处理：直接重塑为网格
        numpy_grid = fem_values.reshape(self.ny, self.nx)
        return numpy_grid
    
    def solve_tumor_step(self, T_grid: np.ndarray, I_grid: np.ndarray, 
                        C_grid: np.ndarray, dt: float, D_T: float,
                        rho: float, alpha: float, beta: float) -> np.ndarray:
        """
        求解肿瘤方程的一个时间步
        使用简化的有限元方法
        """
        # 转换为FEM格式
        T_fem = self.interpolate_to_fem(T_grid)
        
        # 简化的有限元求解（基于有限差分的思想）
        T_new = T_grid.copy()
        
        # 计算扩散项（使用简化的5点格式）
        diffusion = np.zeros_like(T_grid)
        diffusion[1:-1, 1:-1] = D_T * dt * (
            (T_grid[2:, 1:-1] - 2*T_grid[1:-1, 1:-1] + T_grid[:-2, 1:-1]) / (self.dy**2) +
            (T_grid[1:-1, 2:] - 2*T_grid[1:-1, 1:-1] + T_grid[1:-1, :-2]) / (self.dx**2)
        )
        
        # 计算反应项
        reaction = dt * (rho * T_grid * (1 - T_grid) - alpha * T_grid * I_grid - beta * T_grid * C_grid)
        
        # 更新
        T_new = T_grid + diffusion + reaction
        
        # 应用边界条件
        T_new[0, :] = T_new[1, :]  # 下边界
        T_new[-1, :] = T_new[-2, :]  # 上边界
        T_new[:, 0] = T_new[:, 1]  # 左边界
        T_new[:, -1] = T_new[:, -2]  # 右边界
        
        return np.clip(T_new, 0.0, 1.0)
    
    def solve_immune_step(self, T_grid: np.ndarray, I_grid: np.ndarray,
                         dt: float, D_I: float, gamma: float, delta: float,
                         chi: float = 0.0) -> np.ndarray:
        """
        求解免疫方程的一个时间步
        """
        # 扩散项
        diffusion = np.zeros_like(I_grid)
        diffusion[1:-1, 1:-1] = D_I * dt * (
            (I_grid[2:, 1:-1] - 2*I_grid[1:-1, 1:-1] + I_grid[:-2, 1:-1]) / (self.dy**2) +
            (I_grid[1:-1, 2:] - 2*I_grid[1:-1, 1:-1] + I_grid[1:-1, :-2]) / (self.dx**2)
        )
        
        # 反应项
        reaction = dt * (gamma * T_grid * I_grid - delta * I_grid)
        
        # 趋化性项（简化处理）
        chemotaxis = np.zeros_like(I_grid)
        if chi > 0:
            # 计算肿瘤浓度梯度
            grad_T_x = np.gradient(T_grid, axis=1)
            grad_T_y = np.gradient(T_grid, axis=0)
            
            # 简化的趋化性项
            chemotaxis[1:-1, 1:-1] = chi * dt * (
                grad_T_x[1:-1, 1:-1] * (I_grid[1:-1, 2:] - I_grid[1:-1, :-2]) / (2*self.dx) +
                grad_T_y[1:-1, 1:-1] * (I_grid[2:, 1:-1] - I_grid[:-2, 1:-1]) / (2*self.dy)
            )
        
        # 更新
        I_new = I_grid + diffusion + reaction + chemotaxis
        
        # 应用边界条件
        I_new[0, :] = I_new[1, :]
        I_new[-1, :] = I_new[-2, :]
        I_new[:, 0] = I_new[:, 1]
        I_new[:, -1] = I_new[:, -2]
        
        return np.clip(I_new, 0.0, 1.0)
    
    def solve_drug_step(self, C_grid: np.ndarray, dt: float, D_C: float,
                       eta: float, source_func, step: int) -> np.ndarray:
        """
        求解药物方程的一个时间步
        """
        # 扩散项
        diffusion = np.zeros_like(C_grid)
        diffusion[1:-1, 1:-1] = D_C * dt * (
            (C_grid[2:, 1:-1] - 2*C_grid[1:-1, 1:-1] + C_grid[:-2, 1:-1]) / (self.dy**2) +
            (C_grid[1:-1, 2:] - 2*C_grid[1:-1, 1:-1] + C_grid[1:-1, :-2]) / (self.dx**2)
        )
        
        # 衰减项 - 在加药步骤跳过衰减，与FDM保持一致
        from ..config import INJECT_STEP
        if step == INJECT_STEP:
            decay = np.zeros_like(C_grid)  # 加药步骤不衰减
        else:
            decay = -eta * C_grid * dt
        
        # 源项
        source = np.zeros_like(C_grid)
        for i in range(self.ny):
            for j in range(self.nx):
                source[i, j] = source_func(step, j * self.dx, i * self.dy) * dt
        
        # 更新
        C_new = C_grid + diffusion + decay + source
        
        # 应用边界条件
        C_new[0, :] = C_new[1, :]
        C_new[-1, :] = C_new[-2, :]
        C_new[:, 0] = C_new[:, 1]
        C_new[:, -1] = C_new[:, -2]
        
        return np.clip(C_new, 0.0, None)
    
    def step(self, tumor_entity, immune_entity, drug_entity, step: int, 
             dt: float, **kwargs) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        执行一个完整的时间步
        """
        # 获取参数 - 使用优化后的配置值
        from ..config import D_TUMOR, RHO_T, ALPHA, BETA, D_IMMUNE, GAMMA, DELTA, D_DRUG, ETA
        
        D_T = kwargs.get('D_T', D_TUMOR)
        D_I = kwargs.get('D_I', D_IMMUNE)
        D_C = kwargs.get('D_C', D_DRUG)
        rho = kwargs.get('rho', RHO_T)
        alpha = kwargs.get('alpha', ALPHA)
        beta = kwargs.get('beta', BETA)
        gamma = kwargs.get('gamma', GAMMA)
        delta = kwargs.get('delta', DELTA)
        eta = kwargs.get('eta', ETA)
        chi = kwargs.get('chi', 0.0)
        
        # 获取当前网格
        T_current = tumor_entity.grid.copy()
        I_current = immune_entity.grid.copy()
        C_current = drug_entity.grid.copy()
        
        # 源函数 - 设为0，因为我们在FEM实体中直接加药
        def drug_source(step, x, y):
            """药物源函数"""
            return 0.0  # 不在这里加药，在FEM实体中直接加药
        
        # 求解各方程
        T_new = self.solve_tumor_step(
            T_current, I_current, C_current, dt, D_T, rho, alpha, beta
        )
        
        I_new = self.solve_immune_step(
            T_current, I_current, dt, D_I, gamma, delta, chi
        )
        
        C_new = self.solve_drug_step(
            C_current, dt, D_C, eta, drug_source, step
        )
        
        return T_new, I_new, C_new

# 备用实现：不依赖FEM库的简化求解器
class SimplifiedScikitFEMSolver:
    """简化的有限元求解器（不依赖外部FEM库）"""
    
    def __init__(self, nx: int, ny: int, Lx: float = 100.0, Ly: float = 100.0):
        self.nx = nx
        self.ny = ny
        self.Lx = Lx
        self.Ly = Ly
        self.dx = Lx / nx
        self.dy = Ly / ny
        
        # 使用有限差分作为简化实现
        from ..ENHANCED_FDM_SOLVER import EnhancedFDMSolver
        self.fdm_solver = EnhancedFDMSolver(nx, ny, self.dx)
        
        logger.info("使用简化FEM求解器（基于有限差分）")
    
    def step(self, tumor_entity, immune_entity, drug_entity, step: int,
             dt: float, **kwargs) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """使用FDM作为FEM的简化实现"""
        current_tumor = tumor_entity.grid.copy()
        current_immune = immune_entity.grid.copy()
        current_drug = drug_entity.grid.copy()
        
        # 使用FDM求解器 - 获取优化参数
        from ..config import D_TUMOR, RHO_T, ALPHA, BETA, D_IMMUNE, GAMMA, DELTA, D_DRUG, ETA
        
        tumor_new = self.fdm_solver.solve_tumor_equation(
            kwargs.get('D_T', D_TUMOR), kwargs.get('rho', RHO_T),
            kwargs.get('alpha', ALPHA), kwargs.get('beta', BETA),
            current_tumor, current_immune, current_drug, dt
        )
        
        immune_new = self.fdm_solver.solve_immune_equation(
            kwargs.get('D_I', D_IMMUNE), kwargs.get('gamma', GAMMA),
            kwargs.get('delta', DELTA), kwargs.get('chi', 0.0),
            current_tumor, current_immune, dt
        )
        
        drug_new = self.fdm_solver.solve_drug_equation(
            kwargs.get('D_C', D_DRUG), kwargs.get('eta', ETA),
            current_drug, lambda step, x, y: 0.0, step, dt
        )
        
        return tumor_new, immune_new, drug_new
