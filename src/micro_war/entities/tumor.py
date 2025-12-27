import numpy as np
from .base import Entity
from .. import config as cfg

class Tumor(Entity):
    def __init__(self, h, w):
        super().__init__(h, w, "Tumor", 0) # Red Channel
        self._init_gaussian_blob()
    
    def _init_gaussian_blob(self):
        """初始化：在中心生成一个高斯分布的肿瘤"""
        cx, cy = self.width // 2, self.height // 2
        x = np.arange(self.width)
        y = np.arange(self.height)
        xx, yy = np.meshgrid(x, y)
        # 高斯分布公式
        self.grid = np.exp(-((xx - cx)**2 + (yy - cy)**2) / 100.0)

    def update(self, dt, immune_grid, drug_grid):
        # 1. 物理扩散 (调用基类)
        self.diffuse(cfg.D_TUMOR, dt, cfg.DX)
        
        # 2. 反应项 (Reaction)
        # Logistic 生长: rho * T * (1-T)
        growth = cfg.RHO_T * self.grid * (1 - self.grid)
        
        # 被杀伤项
        immune_kill = cfg.ALPHA * self.grid * immune_grid
        drug_kill = cfg.BETA * self.grid * drug_grid
        
        # 3. 更新
        self.grid += (growth - immune_kill - drug_kill) * dt
        self.clamp()
