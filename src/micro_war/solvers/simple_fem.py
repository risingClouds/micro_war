"""
简化的有限元求解器
仅使用NumPy和SciPy实现，避免复杂的FEniCS依赖
"""

import numpy as np
from scipy.sparse import lil_matrix, csr_matrix
from scipy.sparse.linalg import spsolve
from typing import Tuple, Optional
import logging

logger = logging.getLogger(__name__)

class SimpleFEMSolver:
    """简化的有限元方法求解器"""
    
    def __init__(self, nx: int, ny: int, Lx: float = 100.0, Ly: float = 100.0):
        self.nx = nx
        self.ny = ny
        self.Lx = Lx
        self.Ly = Ly
        self.dx = Lx / nx
        self.dy = Ly / ny
        
        # 节点数和单元数
        self.num_nodes = (nx + 1) * (ny + 1)
        self.num_elements = nx * ny
        
        # 创建节点坐标
        self._create_mesh()
        
        # 创建质量矩阵和刚度矩阵
        self._create_matrices()
        
        logger.info(f"简化FEM求解器初始化成功: {nx}x{ny} 网格")
    
    def _create_mesh(self):
        """创建有限元网格"""
        self.nodes = np.zeros((self.num_nodes, 2))
        
        # 生成节点坐标
        for j in range(self.ny + 1):
            for i in range(self.nx + 1):
                node_id = j * (self.nx + 1) + i
                self.nodes[node_id] = [i * self.dx, j * self.dy]
        
        # 生成单元连接
        self.elements = []
        for j in range(self.ny):
            for i in range(self.nx):
                # 四边形单元的四个节点
                n0 = j * (self.nx + 1) + i
                n1 = j * (self.nx + 1) + i + 1
                n2 = (j + 1) * (self.nx + 1) + i + 1
                n3 = (j + 1) * (self.nx + 1) + i
                self.elements.append([n0, n1, n2, n3])
        
        self.elements = np.array(self.elements)
    
    def _create_matrices(self):
        """创建质量矩阵和刚度矩阵"""
        # 使用简单的五点差分格式作为FEM的近似
        self.stiffness = lil_matrix((self.num_nodes, self.num_nodes))
        self.mass = lil_matrix((self.num_nodes, self.num_nodes))
        
        # 构建刚度矩阵（拉普拉斯算子）
        for j in range(self.ny + 1):
            for i in range(self.nx + 1):
                node_id = j * (self.nx + 1) + i
                
                # 中心点
                self.stiffness[node_id, node_id] = -4.0 / (self.dx**2)
                
                # 邻接点
                if i > 0:  # 左
                    self.stiffness[node_id, node_id - 1] = 1.0 / (self.dx**2)
                if i < self.nx:  # 右
                    self.stiffness[node_id, node_id + 1] = 1.0 / (self.dx**2)
                if j > 0:  # 下
                    self.stiffness[node_id, node_id - (self.nx + 1)] = 1.0 / (self.dy**2)
                if j < self.ny:  # 上
                    self.stiffness[node_id, node_id + (self.nx + 1)] = 1.0 / (self.dy**2)
        
        # 质量矩阵（单位矩阵）
        for i in range(self.num_nodes):
            self.mass[i, i] = 1.0
        
        # 转换为CSR格式以提高计算效率
        self.stiffness = csr_matrix(self.stiffness)
        self.mass = csr_matrix(self.mass)
    
