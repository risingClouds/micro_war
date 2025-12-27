import numpy as np
from .base import Entity
from .. import config as cfg

class Immune(Entity):
    def __init__(self, h, w):
        super().__init__(h, w, "Immune", 1) # Green Channel
        # 初始化：随机分布一些免疫细胞（使用固定种子确保一致性）
        np.random.seed(42)  # 固定种子确保FDM和FEM一致
        self.grid = np.random.rand(h, w) * 0.05
        np.random.seed()  # 恢复随机种子

    def update(self, dt, tumor_grid):
        # 1. 物理扩散 (游走)
        self.diffuse(cfg.D_IMMUNE, dt, cfg.DX)
        
        # 2. 反应项
        # 招募 (Recruitment): 只有肿瘤存在的地方，免疫细胞才会被激活聚集
        recruitment = cfg.GAMMA * tumor_grid * self.grid
        
        # 自然死亡
        death = cfg.DELTA * self.grid
        
        # 3. 更新
        self.grid += (recruitment - death) * dt
        self.clamp()
