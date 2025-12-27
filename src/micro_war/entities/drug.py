import numpy as np
from .base import Entity
from .. import config as cfg

class Drug(Entity):
    def __init__(self, h, w):
        super().__init__(h, w, "Drug", 2) # Blue Channel
        # 初始无药
    
    def update(self, dt, step):
        # 1. 物理扩散
        self.diffuse(cfg.D_DRUG, dt, cfg.DX)
        
        # 2. 代谢衰减
        self.grid -= cfg.ETA * self.grid * dt
        
        # 3. 外部给药策略 (Source Term)
        # 策略：在特定时间点，在左上角和右下角同时注射
        if step == cfg.INJECT_STEP:
            print(f"!!! DRUG INJECTED at Step {step} !!!")
            # 模拟针头注射：局部高浓度
            self.grid[20:30, 20:30] += cfg.DOSE_RATE
            self.grid[70:80, 70:80] += cfg.DOSE_RATE
        
        self.clamp()
