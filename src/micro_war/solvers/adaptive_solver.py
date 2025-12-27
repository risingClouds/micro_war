import numpy as np
from typing import Union, Tuple

# 尝试导入FEniCS，如果失败则使用有限差分方法
try:
    from fenics import *
    FENICS_AVAILABLE = True
except ImportError:
    FENICS_AVAILABLE = False
    print("警告: FEniCS不可用，将使用有限差分方法")

class AdaptiveSolver:
    """自适应求解器，根据可用库选择最佳求解方法"""

    def __init__(self, nx: int, ny: int, mesh_size: float = 1.0):
        """
        初始化自适应求解器

        参数:
        - nx, ny: 网格点数
        - mesh_size: 网格物理尺寸
        """
        self.nx = nx
        self.ny = ny
        self.mesh_size = mesh_size
        self.use_fem = FENICS_AVAILABLE

        if self.use_fem:
            # 初始化FEM求解器
            self.mesh = RectangleMesh(Point(0.0, 0.0), Point(mesh_size, mesh_size), nx, ny)
            self.V = FunctionSpace(self.mesh, "P", 1)
            self.u = TrialFunction(self.V)
            self.v = TestFunction(self.V)
            self.bc = DirichletBC(self.V, Constant(0.0), "on_boundary")
            self.u_n = Function(self.V)
            print("使用有限元方法(FEM)")
        else:
            # 初始化有限差分求解器
            from scipy.ndimage import laplace
            self.laplace = laplace
            print("使用有限差分方法(FDM)")

    def _array_to_function(self, array: np.ndarray):
        """将numpy数组转换为FEniCS函数"""
        if not self.use_fem:
            return array

        # 创建一个临时函数
        u = Function(self.V)

        # 获取网格顶点坐标
        mesh_coords = self.mesh.coordinates()

        # 将数组值插值到网格上
        for i, point in enumerate(mesh_coords):
            x, y = point
            # 将物理坐标映射到数组索引
            ix = int(x / self.mesh_size * (self.nx - 1))
            iy = int(y / self.mesh_size * (self.ny - 1))

            # 确保索引在有效范围内
            ix = max(0, min(ix, self.nx - 1))
            iy = max(0, min(iy, self.ny - 1))

            # 设置函数值
            u.vector()[i] = array[iy, ix]

        return u

    def _function_to_array(self, function):
        """将FEniCS函数转换为numpy数组"""
        if not self.use_fem:
            return function

        # 创建结果数组
        array = np.zeros((self.ny, self.nx))

        # 获取网格顶点坐标
        mesh_coords = self.mesh.coordinates()

        # 将函数值映射到数组
        for i, point in enumerate(mesh_coords):
            x, y = point
            # 将物理坐标映射到数组索引
            ix = int(x / self.mesh_size * (self.nx - 1))
            iy = int(y / self.mesh_size * (self.ny - 1))

            # 确保索引在有效范围内
            ix = max(0, min(ix, self.nx - 1))
            iy = max(0, min(iy, self.ny - 1))

            # 设置数组值
            array[iy, ix] = function.vector()[i]

        return array

    def solve_tumor_equation(self, 
                           D_tumor: float, 
                           rho: float, 
                           alpha: float, 
                           beta: float,
                           tumor_grid: np.ndarray,
                           immune_grid: np.ndarray,
                           drug_grid: np.ndarray,
                           dt: float) -> np.ndarray:
        """
        求解肿瘤方程

        参数:
        - D_tumor: 肿瘤扩散系数
        - rho: 肿瘤生长率
        - alpha: 免疫杀伤效率
        - beta: 药物杀伤效率
        - tumor_grid: 当前肿瘤密度
        - immune_grid: 当前免疫细胞密度
        - drug_grid: 当前药物浓度
        - dt: 时间步长

        返回:
        - 更新后的肿瘤密度
        """
        if self.use_fem:
            # 使用有限元方法
            tumor_n = self._array_to_function(tumor_grid)
            immune_n = self._array_to_function(immune_grid)
            drug_n = self._array_to_function(drug_grid)

            # 定义变分问题
            F = ((self.u - self.u_n) / self.v * dx +
                 D_tumor * dot(grad(self.u), grad(self.v)) * dx -
                 rho * self.u * (1 - self.u) * self.v * dx +
                 alpha * self.u * immune_n * self.v * dx +
                 beta * self.u * drug_n * self.v * dx)

            a = lhs(F)
            L = rhs(F)

            # 求解
            self.u_n.assign(tumor_n)
            u = Function(self.V)
            solve(a == L, u, self.bc)

            # 转换回numpy数组
            return self._function_to_array(u)
        else:
            # 使用有限差分方法
            # 1. 扩散项
            lap = self.laplace(tumor_grid, mode='constant', cval=0.0)
            diffusion = D_tumor * lap / (self.mesh_size/self.nx)**2

            # 2. 反应项
            growth = rho * tumor_grid * (1 - tumor_grid)
            immune_kill = alpha * tumor_grid * immune_grid
            drug_kill = beta * tumor_grid * drug_grid

            # 3. 更新
            new_tumor = tumor_grid + (diffusion + growth - immune_kill - drug_kill) * dt

            # 物理约束
            np.clip(new_tumor, 0, 1.0, out=new_tumor)
            return new_tumor

    def solve_immune_equation(self,
                            D_immune: float,
                            gamma: float,
                            delta: float,
                            chi: float,
                            tumor_grid: np.ndarray,
                            immune_grid: np.ndarray,
                            dt: float) -> np.ndarray:
        """
        求解免疫方程

        参数:
        - D_immune: 免疫扩散系数
        - gamma: 招募率
        - delta: 自然死亡率
        - chi: 趋化性系数
        - tumor_grid: 当前肿瘤密度
        - immune_grid: 当前免疫细胞密度
        - dt: 时间步长

        返回:
        - 更新后的免疫细胞密度
        """
        if self.use_fem:
            # 使用有限元方法
            tumor_n = self._array_to_function(tumor_grid)
            immune_n = self._array_to_function(immune_grid)

            # 定义变分问题
            F = ((self.u - self.u_n) / self.v * dx +
                 D_immune * dot(grad(self.u), grad(self.v)) * dx -
                 gamma * tumor_n * self.u * self.v * dx +
                 delta * self.u * self.v * dx -
                 chi * dot(grad(tumor_n), grad(self.u * self.v)) * dx)

            a = lhs(F)
            L = rhs(F)

            # 求解
            self.u_n.assign(immune_n)
            u = Function(self.V)
            solve(a == L, u, self.bc)

            # 转换回numpy数组
            return self._function_to_array(u)
        else:
            # 使用有限差分方法
            # 1. 扩散项
            lap = self.laplace(immune_grid, mode='constant', cval=0.0)
            diffusion = D_immune * lap / (self.mesh_size/self.nx)**2

            # 2. 反应项
            recruitment = gamma * tumor_grid * immune_grid
            death = delta * immune_grid

            # 3. 更新
            new_immune = immune_grid + (diffusion + recruitment - death) * dt

            # 物理约束
            np.clip(new_immune, 0, 1.0, out=new_immune)
            return new_immune

    def solve_drug_equation(self,
                          D_drug: float,
                          eta: float,
                          drug_grid: np.ndarray,
                          source_func,
                          step: int,
                          dt: float) -> np.ndarray:
        """
        求解药物方程

        参数:
        - D_drug: 药物扩散系数
        - eta: 代谢衰减率
        - drug_grid: 当前药物浓度
        - source_func: 给药源函数
        - step: 当前时间步
        - dt: 时间步长

        返回:
        - 更新后的药物浓度
        """
        if self.use_fem:
            # 使用有限元方法
            drug_n = self._array_to_function(drug_grid)

            # 创建源项
            class Source(UserExpression):
                def __init__(self, step, mesh_size, **kwargs):
                    super().__init__(**kwargs)
                    self.step = step
                    self.mesh_size = mesh_size

                def eval(self, values, x):
                    # 将物理坐标映射到数组坐标
                    ix = x[0] / self.mesh_size
                    iy = x[1] / self.mesh_size

                    # 调用源函数
                    values[0] = source_func(self.step, ix, iy)

                def value_shape(self):
                    return ()

            source = Source(step, self.mesh_size, degree=1)

            # 定义变分问题
            F = ((self.u - self.u_n) / self.v * dx +
                 D_drug * dot(grad(self.u), grad(self.v)) * dx +
                 eta * self.u * self.v * dx -
                 source * self.v * dx)

            a = lhs(F)
            L = rhs(F)

            # 求解
            self.u_n.assign(drug_n)
            u = Function(self.V)
            solve(a == L, u, self.bc)

            # 转换回numpy数组
            return self._function_to_array(u)
        else:
            # 使用有限差分方法
            # 1. 扩散项
            lap = self.laplace(drug_grid, mode='constant', cval=0.0)
            diffusion = D_drug * lap / (self.mesh_size/self.nx)**2

            # 2. 衰减项
            decay = -eta * drug_grid

            # 3. 源项
            source = np.zeros_like(drug_grid)
            for i in range(self.ny):
                for j in range(self.nx):
                    x = j / (self.nx - 1)
                    y = i / (self.ny - 1)
                    source[i, j] = source_func(step, x, y)

            # 4. 更新
            new_drug = drug_grid + (diffusion + decay + source) * dt

            # 物理约束
            np.clip(new_drug, 0, 1.0, out=new_drug)
            return new_drug
