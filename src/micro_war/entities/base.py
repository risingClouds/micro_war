import numpy as np
from scipy.ndimage import laplace

class Entity:
    """所有生物实体的基类"""
    def __init__(self, height, width, name, color_channel):
        self.height = height
        self.width = width
        self.name = name
        self.color_channel = color_channel # 0=R, 1=G, 2=B
        self.grid = np.zeros((height, width))
    
    def diffuse(self, D, dt, dx):
        """
        通用扩散算子：使用五点差分法求解 Laplacian
        Equation: du/dt = D * div(grad(u))
        """
        # scipy.ndimage.laplace 计算的是 sum(neighbors) - 4*center
        # 对应离散 Laplacian 算子
        lap = laplace(self.grid, mode='constant', cval=0.0)
        
        # 显式欧拉更新
        change = (D * lap / (dx**2)) * dt
        self.grid += change

    def clamp(self):
        """物理约束：浓度不能小于0，也不能无限大(归一化时)"""
        np.clip(self.grid, 0, 1.0, out=self.grid)