# config.py

# --- 仿真空间设置 ---
GRID_H = 100          # 网格高度
GRID_W = 100          # 网格宽度
DX = 1.0              # 空间步长 (mm)
DT = 0.1              # 时间步长 (s) - 必须满足 CFL 条件防爆炸
TOTAL_STEPS = 2000    # 总模拟时长
PLOT_INTERVAL = 10    # 每10步画一次图

# --- 物理参数 (Physiological Parameters) ---

# Member A: Tumor (肿瘤)
D_TUMOR = 0.05        # 扩散系数 (较慢)
RHO_T = 0.02          # 生长率 (降低以减少肿瘤增长)
ALPHA = 0.3           # 免疫杀伤效率 (增强免疫杀伤)
BETA = 0.4            # 药物杀伤效率 (增强药物杀伤)

# Member B: Immune (免疫)
D_IMMUNE = 0.2        # 扩散系数 (较快)
GAMMA = 0.1           # 招募率 (增强免疫响应)
DELTA = 0.01          # 自然死亡率

# Member C: Drug (药物)
D_DRUG = 0.8          # 扩散系数 (液体扩散最快)
ETA = 0.02            # 代谢衰减率
DOSE_RATE = 5.0       # 注射强度
INJECT_STEP = 300     # 第300步开始给药
