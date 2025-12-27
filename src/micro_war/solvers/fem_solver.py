"""
有限元求解器
使用FEniCS实现肿瘤-免疫-药物交互的有限元求解
"""

import numpy as np
from typing import Tuple, Optional, Dict, Any
import time
import logging

logger = logging.getLogger(__name__)

class FEMSolver:
    """有限元方法仿真器"""
    
    def __init__(self, nx: int, ny: int, Lx: float = 100.0, Ly: float = 100.0):
        self.nx = nx
        self.ny = ny
        self.Lx = Lx
        self.Ly = Ly
        self.dx = Lx / nx
        self.dy = Ly / ny
        
        # 尝试导入FEniCS
        try:
            import fenics as fe
            self.fe = fe
            
            # 创建网格和函数空间
            self.mesh = fe.RectangleMesh(fe.Point(0, 0), fe.Point(Lx, Ly), nx, ny)
            self.V = fe.FunctionSpace(self.mesh, 'P', 1)  # 线性拉格朗日元素
            
            # 定义试探函数和测试函数
            self.u = fe.TrialFunction(self.V)
            self.v = fe.TestFunction(self.V)
            
            # 创建函数对象
            self.T = fe.Function(self.V)  # 肿瘤
            self.I = fe.Function(self.V)  # 免疫
            self.C = fe.Function(self.V)  # 药物
            
            logger.info(f"FEM求解器初始化成功: {nx}x{ny} 网格")
            
        except ImportError as e:
            logger.error(f"FEniCS未安装: {e}")
            raise ImportError("请安装FEniCS: uv sync --extra fem")
    
    def interpolate_to_fem(self, numpy_grid: np.ndarray) -> 'fe.Function':
        """将numpy网格插值到FEM函数空间"""
        # 创建网格坐标
        x = np.linspace(0, self.Lx, self.nx)
        y = np.linspace(0, self.Ly, self.ny)
        
        # 创建点集
        points = []
        values = []
        for i in range(self.ny):
            for j in range(self.nx):
                points.append([x[j], y[i]])
                values.append(numpy_grid[i, j])
        
        # 插值到FEM函数空间
        fem_func = self.fe.Function(self.V)
        fem_func.vector()[:] = values  # 简化处理，实际应该使用更精确的插值
        
        return fem_func
    
    def interpolate_to_numpy(self, fem_func: 'fe.Function') -> np.ndarray:
        """将FEM函数插值回numpy网格"""
        # 创建网格坐标
        x = np.linspace(0, self.Lx, self.nx)
        y = np.linspace(0, self.Ly, self.ny)
        
        numpy_grid = np.zeros((self.ny, self.nx))
        
        # 在每个网格点评估FEM函数
        for i in range(self.ny):
            for j in range(self.nx):
                try:
                    numpy_grid[i, j] = fem_func(x[j], y[i])
                except:
                    numpy_grid[i, j] = 0.0
        
        return numpy_grid
    
    def solve_tumor_step(self, T_func: 'fe.Function', I_func: 'fe.Function', 
                        C_func: 'fe.Function', dt: float, D_T: float,
                        rho: float, alpha: float, beta: float) -> 'fe.Function':
        """
        求解肿瘤方程的一个时间步
        
        方程: ∂T/∂t = D_T∇²T + ρT(1-T) - αTI - βTC
        """
        # 弱形式: ∫(T_new - T_old)v dt = ∫[D_T∇T·∇v + (ρT(1-T) - αTI - βTC)v] dt
        
        # 当前值
        T_old = self.fe.Function(self.V)
        T_old.assign(T_func)
        
        # 反应项
        reaction = rho * T_old * (1 - T_old) - alpha * T_old * I_func - beta * T_old * C_func
        
        # 双线性形式和线性形式
        a = self.fe.inner(T_old, self.v) * self.fe.dx + dt * D_T * self.fe.inner(self.fe.grad(T_old), self.fe.grad(self.v)) * self.fe.dx
        L = self.fe.inner(T_old + dt * reaction, self.v) * self.fe.dx
        
        # 求解
        T_new = self.fe.Function(self.V)
        self.fe.solve(a == L, T_new)
        
        return T_new
    
    def solve_immune_step(self, T_func: 'fe.Function', I_func: 'fe.Function',
                         dt: float, D_I: float, gamma: float, delta: float,
                         chi: float = 0.0) -> 'fe.Function':
        """
        求解免疫方程的一个时间步
        
        方程: ∂I/∂t = D_I∇²I + γTI - δI + χ∇·(I∇T)
        """
        # 当前值
        I_old = self.fe.Function(self.V)
        I_old.assign(I_func)
        
        # 反应项
        reaction = gamma * T_func * I_old - delta * I_old
        
        # 趋化性项 (简化处理)
        chemotaxis = self.fe.Constant(0.0)
        if chi > 0:
            # 简化的趋化性处理
            grad_T = self.fe.grad(T_func)
            chemotaxis = chi * self.fe.div(I_old * grad_T)
        
        # 双线性形式和线性形式
        a = self.fe.inner(I_old, self.v) * self.fe.dx + dt * D_I * self.fe.inner(self.fe.grad(I_old), self.fe.grad(self.v)) * self.fe.dx
        L = self.fe.inner(I_old + dt * (reaction + chemotaxis), self.v) * self.fe.dx
        
        # 求解
        I_new = self.fe.Function(self.V)
        self.fe.solve(a == L, I_new)
        
        return I_new
    
    def solve_drug_step(self, C_func: 'fe.Function', dt: float, D_C: float,
                       eta: float, source_func: callable, step: int) -> 'fe.Function':
        """
        求解药物方程的一个时间步
        
        方程: ∂C/∂t = D_C∇²C - ηC + S(x,y,t)
        """
        # 当前值
        C_old = self.fe.Function(self.V)
        C_old.assign(C_func)
        
        # 衰减项
        decay = -eta * C_old
        
        # 源项
        source = self.fe.interpolate(
            self.fe.Expression("source_func", degree=1, source_func=source_func, step=step),
            self.V
        )
        
        # 双线性形式和线性形式
        a = self.fe.inner(C_old, self.v) * self.fe.dx + dt * D_C * self.fe.inner(self.fe.grad(C_old), self.fe.grad(self.v)) * self.fe.dx
        L = self.fe.inner(C_old + dt * (decay + source), self.v) * self.fe.dx
        
        # 求解
        C_new = self.fe.Function(self.V)
        self.fe.solve(a == L, C_new)
        
        return C_new
    
    def step(self, tumor_entity, immune_entity, drug_entity, step: int, 
             dt: float, **kwargs) -> Tuple[np.ndarray, np.ndarray, np.ndarray]:
        """
        执行一个完整的时间步
        """
        # 获取参数
        D_T = kwargs.get('D_T', 0.05)
        D_I = kwargs.get('D_I', 0.2)
        D_C = kwargs.get('D_C', 0.8)
        rho = kwargs.get('rho', 0.05)
        alpha = kwargs.get('alpha', 0.1)
        beta = kwargs.get('beta', 0.15)
        gamma = kwargs.get('gamma', 0.05)
        delta = kwargs.get('delta', 0.01)
        eta = kwargs.get('eta', 0.02)
        chi = kwargs.get('chi', 0.0)
        
        # 将numpy网格转换为FEM函数
        T_fem = self.interpolate_to_fem(tumor_entity.grid)
        I_fem = self.interpolate_to_fem(immune_entity.grid)
        C_fem = self.interpolate_to_fem(drug_entity.grid)
        
        # 源函数
        def drug_source(x, y, t):
            """药物源函数"""
            if t == 300:  # 注射时间
                # 左上角和右下角注射
                if (20 <= x <= 30 and 20 <= y <= 30) or (70 <= x <= 80 and 70 <= y <= 80):
                    return 5.0
            return 0.0
        
        # 求解各方程
        T_new = self.solve_tumor_step(T_fem, I_fem, C_fem, dt, D_T, rho, alpha, beta)
        I_new = self.solve_immune_step(T_fem, I_fem, dt, D_I, gamma, delta, chi)
        C_new = self.solve_drug_step(C_fem, dt, D_C, eta, drug_source, step)
        
        # 转换回numpy格式
        T_numpy = self.interpolate_to_numpy(T_new)
        I_numpy = self.interpolate_to_numpy(I_new)
        C_numpy = self.interpolate_to_numpy(C_new)
        
        # 应用边界约束
        np.clip(T_numpy, 0.0, 1.0, out=T_numpy)
        np.clip(I_numpy, 0.0, 1.0, out=I_numpy)
        np.clip(C_numpy, 0.0, None, out=C_numpy)
        
        return T_numpy, I_numpy, C_numpy

class AdaptiveFEMSimulator(FEMSolver):
    """自适应有限元仿真器"""
    
    def __init__(self, nx: int, ny: int, Lx: float = 100.0, Ly: float = 100.0):
        super().__init__(nx, ny, Lx, Ly)
        
        # 自适应网格细化参数
        self.max_refinement_level = 3
        self.refinement_threshold = 0.1
        
    def adaptive_refine(self, T_func: 'fe.Function', I_func: 'fe.Function', 
                       C_func: 'fe.Function') -> 'fe.Mesh':
        """自适应网格细化"""
        # 基于解的梯度进行网格细化
        error_indicator = (self.fe.sqrt(self.fe.grad(T_func)**2 + 
                          self.fe.grad(I_func)**2 + 
                          self.fe.grad(C_func)**2))
        
        # 简化的自适应策略
        cell_markers = self.fe.MeshFunction("bool", self.mesh, self.mesh.topology().dim())
        cell_markers.set_all(False)
        
        # 标记需要细化的单元
        for cell in self.fe.cells(self.mesh):
            if error_indicator(cell.midpoint()) > self.refinement_threshold:
                cell_markers[cell] = True
        
        # 执行网格细化
        refined_mesh = self.fe.refine(self.mesh, cell_markers)
        
        return refined_mesh

# 备用实现：不依赖FEniCS的简化FEM求解器
class SimplifiedFEMSimulator:
    """简化的有限元求解器（不依赖FEniCS）"""
    
    def __init__(self, nx: int, ny: int):
        self.nx = nx
        self.ny = ny
        self.dx = 1.0
        self.dy = 1.0
        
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
        
        # 使用FDM求解器
        tumor_new = self.fdm_solver.solve_tumor_equation(
            kwargs.get('D_T', 0.05), kwargs.get('rho', 0.05),
            kwargs.get('alpha', 0.1), kwargs.get('beta', 0.15),
            current_tumor, current_immune, current_drug, dt
        )
        
        immune_new = self.fdm_solver.solve_immune_equation(
            kwargs.get('D_I', 0.2), kwargs.get('gamma', 0.05),
            kwargs.get('delta', 0.01), kwargs.get('chi', 0.0),
            current_tumor, current_immune, dt
        )
        
        drug_new = self.fdm_solver.solve_drug_equation(
            kwargs.get('D_C', 0.8), kwargs.get('eta', 0.02),
            current_drug, lambda step, x, y: 0.0, step, dt
        )
        
        return tumor_new, immune_new, drug_new
