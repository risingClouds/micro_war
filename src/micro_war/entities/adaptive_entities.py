import numpy as np
from ..solvers.adaptive_solver import AdaptiveSolver
from .. import config as cfg

class AdaptiveTumor:
    """使用自适应求解器的肿瘤实体"""

    def __init__(self, h, w):
        self.height = h
        self.width = w
        self.grid = np.zeros((h, w))
        self.solver = AdaptiveSolver(w, h, 1.0)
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
        """使用自适应求解器更新肿瘤密度"""
        self.grid = self.solver.solve_tumor_equation(
            D_tumor=cfg.D_TUMOR,
            rho=cfg.RHO_T,
            alpha=cfg.ALPHA,
            beta=cfg.BETA,
            tumor_grid=self.grid,
            immune_grid=immune_grid,
            drug_grid=drug_grid,
            dt=dt
        )


class AdaptiveImmune:
    """使用自适应求解器的免疫实体"""

    def __init__(self, h, w):
        self.height = h
        self.width = w
        self.grid = np.zeros((h, w))
        self.solver = AdaptiveSolver(w, h, 1.0)
        # 初始化：随机分布一些免疫细胞
        self.grid = np.random.rand(h, w) * 0.05

    def update(self, dt, tumor_grid):
        """使用自适应求解器更新免疫细胞密度"""
        self.grid = self.solver.solve_immune_equation(
            D_immune=cfg.D_IMMUNE,
            gamma=cfg.GAMMA,
            delta=cfg.DELTA,
            chi=0.0,  # 趋化性系数，默认为0
            tumor_grid=tumor_grid,
            immune_grid=self.grid,
            dt=dt
        )


class AdaptiveDrug:
    """使用自适应求解器的药物实体"""

    def __init__(self, h, w):
        self.height = h
        self.width = w
        self.grid = np.zeros((h, w))
        self.solver = AdaptiveSolver(w, h, 1.0)

    def update(self, dt, step):
        """使用自适应求解器更新药物浓度"""
        # 定义给药源函数
        def source_func(step, x, y):
            # 在特定时间点，在左上角和右下角同时注射
            if step == cfg.INJECT_STEP:
                # 左上角区域
                if 0.2 <= x <= 0.3 and 0.2 <= y <= 0.3:
                    return cfg.DOSE_RATE
                # 右下角区域
                elif 0.7 <= x <= 0.8 and 0.7 <= y <= 0.8:
                    return cfg.DOSE_RATE
            return 0.0

        self.grid = self.solver.solve_drug_equation(
            D_drug=cfg.D_DRUG,
            eta=cfg.ETA,
            drug_grid=self.grid,
            source_func=source_func,
            step=step,
            dt=dt
        )
