import numpy as np
try:
    from ..solvers.scikit_fem_solver import ScikitFEMSolver
    FEMSolver = ScikitFEMSolver
except ImportError:
    from ..solvers.fem_solver import FEMSolver
from .. import config as cfg

class FEMTumor:
    """使用有限元方法求解的肿瘤实体"""

    def __init__(self, h, w):
        self.height = h
        self.width = w
        self.grid = np.zeros((h, w))
        self.solver = FEMSolver(w, h, 1.0)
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
        """使用有限元方法更新肿瘤密度 - 只处理特殊逻辑，数值求解由main.py处理"""
        # 这里可以添加肿瘤的特殊逻辑，但数值求解由main.py的fem_simulator.step()处理
        # 物理约束：浓度不能小于0，也不能无限大(归一化时)
        np.clip(self.grid, 0, 1.0, out=self.grid)


class FEMImmune:
    """使用有限元方法求解的免疫实体"""

    def __init__(self, h, w):
        self.height = h
        self.width = w
        self.grid = np.zeros((h, w))
        self.solver = FEMSolver(w, h, 1.0)
        # 初始化：随机分布一些免疫细胞（使用固定种子确保一致性）
        np.random.seed(42)  # 固定种子确保FDM和FEM一致
        self.grid = np.random.rand(h, w) * 0.05
        np.random.seed()  # 恢复随机种子

    def update(self, dt, tumor_grid):
        """使用有限元方法更新免疫细胞密度 - 只处理特殊逻辑，数值求解由main.py处理"""
        # 这里可以添加免疫细胞的特殊逻辑，但数值求解由main.py的fem_simulator.step()处理
        # 物理约束：浓度不能小于0，也不能无限大(归一化时)
        np.clip(self.grid, 0, 1.0, out=self.grid)


class FEMDrug:
    """使用有限元方法求解的药物实体"""

    def __init__(self, h, w):
        self.height = h
        self.width = w
        self.grid = np.zeros((h, w))
        self.solver = FEMSolver(w, h, 1.0)

    def update(self, dt, step):
        """使用有限元方法更新药物浓度 - 只处理加药逻辑，数值求解由main.py处理"""
        # 添加与FDM一致的打印输出和直接加药
        if step == cfg.INJECT_STEP:
            print(f"!!! DRUG INJECTED at Step {step} !!!")
            # 与FDM完全一致：直接在网格坐标加药
            # 转换归一化坐标到网格坐标：100×100网格
            # 左上角：0.2-0.3 → 20-30，右下角：0.7-0.8 → 70-80
            self.grid[20:30, 20:30] += cfg.DOSE_RATE
            self.grid[70:80, 70:80] += cfg.DOSE_RATE

        # 物理约束：浓度不能小于0，也不能无限大(归一化时)
        np.clip(self.grid, 0, 1.0, out=self.grid)
