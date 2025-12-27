import numpy as np
import matplotlib.pyplot as plt
import sys
import os
import argparse

# 添加src目录到系统路径
sys.path.append(os.path.join(os.path.dirname(__file__), 'src'))

from micro_war.config import GRID_H, GRID_W, DT, TOTAL_STEPS, PLOT_INTERVAL
from micro_war.entities.tumor import Tumor
from micro_war.entities.immune import Immune
from micro_war.entities.drug import Drug
from micro_war.utils.vis import save_simulation_frames, create_animation, plot_cell_counts
import time

def run_simulation(save_frames=False, save_animation=False, save_plot=False):
    # --- 1. 初始化世界 ---
    print("Initializing Simulation...")
    tumor = Tumor(GRID_H, GRID_W)
    immune = Immune(GRID_H, GRID_W)
    drug = Drug(GRID_H, GRID_W)

    # --- 2. 设置可视化 ---
    plt.ion() # 开启交互模式
    fig, ax = plt.subplots(figsize=(6, 6))
    # 初始化一个全黑图片
    empty_img = np.zeros((GRID_H, GRID_W, 3))
    img_plot = ax.imshow(empty_img, vmin=0, vmax=1)
    ax.set_title("Micro-War: Initialization")
    ax.axis('off')
    
    # 预分配 RGB 数组以优化性能
    rgb_stack = np.zeros((GRID_H, GRID_W, 3))
    
    # 存储所有帧数据（用于保存图像或动画）
    tumor_frames = []
    immune_frames = []
    drug_frames = []

    # --- 3. 主循环 ---
    for step in range(TOTAL_STEPS):
        
        # ---> 关键：解耦更新 <---
        # 备份当前状态 (用于计算下一帧，避免更新顺序影响)
        current_tumor = tumor.grid
        current_immune = immune.grid
        current_drug = drug.grid
        
        # A: 肿瘤更新 (看免疫, 看药)
        tumor.update(DT, current_immune, current_drug)
        
        # B: 免疫更新 (看肿瘤)
        immune.update(DT, current_tumor)
        
        # C: 药物更新 (看时间)
        drug.update(DT, step)
        
        # ---> 可视化渲染 <---
        if step % PLOT_INTERVAL == 0:
            # 堆叠通道: R=Tumor, G=Immune, B=Drug
            rgb_stack[:,:,0] = tumor.grid
            rgb_stack[:,:,1] = immune.grid
            rgb_stack[:,:,2] = drug.grid
            
            # 稍微增强一点亮度以便观察
            display_img = np.clip(rgb_stack * 1.2, 0, 1)
            
            img_plot.set_data(display_img)
            ax.set_title(f"Step: {step} | R:Tumor G:Immune B:Drug")
            plt.pause(0.001) # 暂停以刷新界面
            
            # 保存帧数据
            tumor_frames.append(tumor.grid.copy())
            immune_frames.append(immune.grid.copy())
            drug_frames.append(drug.grid.copy())

    plt.ioff()
    plt.show()
    print("Simulation Finished.")
    
    # 后处理：保存图像或动画
    if save_frames:
        save_simulation_frames(tumor_frames, immune_frames, drug_frames)
    
    if save_animation:
        create_animation(tumor_frames, immune_frames, drug_frames)
    
    if save_plot:
        # 计算每一帧的总和
        tumor_counts = [np.sum(frame) for frame in tumor_frames]
        immune_counts = [np.sum(frame) for frame in immune_frames]
        drug_counts = [np.sum(frame) for frame in drug_frames]
        plot_cell_counts(tumor_frames, immune_frames, drug_frames)

if __name__ == "__main__":
    # 解析命令行参数
    parser = argparse.ArgumentParser(description="微观战争：肿瘤-免疫-药物动态交互的时空仿真")
    parser.add_argument("--save-frames", action="store_true", help="保存每一帧图像")
    parser.add_argument("--save-animation", action="store_true", help="保存动画视频")
    parser.add_argument("--save-plot", action="store_true", help="保存细胞数量变化曲线")
    
    args = parser.parse_args()
    
    # 运行仿真
    run_simulation(save_frames=args.save_frames, 
                   save_animation=args.save_animation,
                   save_plot=args.save_plot)