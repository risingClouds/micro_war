import numpy as np
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation
import os

def save_simulation_frames(tumor_frames, immune_frames, drug_frames, output_dir="output"):
    """
    保存仿真过程中的每一帧图像

    参数:
    - tumor_frames: 肿瘤密度帧列表
    - immune_frames: 免疫细胞密度帧列表
    - drug_frames: 药物浓度帧列表
    - output_dir: 输出目录
    """
    if not os.path.exists(output_dir):
        os.makedirs(output_dir)

    num_frames = len(tumor_frames)

    for i in range(num_frames):
        # 创建RGB图像
        rgb_stack = np.zeros((tumor_frames[0].shape[0], tumor_frames[0].shape[1], 3))
        rgb_stack[:,:,0] = tumor_frames[i]
        rgb_stack[:,:,1] = immune_frames[i]
        rgb_stack[:,:,2] = drug_frames[i]

        # 增强亮度以便观察
        display_img = np.clip(rgb_stack * 1.2, 0, 1)

        # 保存图像
        plt.figure(figsize=(6, 6))
        plt.imshow(display_img)
        plt.title(f"Step: {i} | R:Tumor G:Immune B:Drug")
        plt.axis('off')
        plt.savefig(f"{output_dir}/frame_{i:04d}.png", dpi=150, bbox_inches='tight')
        plt.close()

    print(f"已保存 {num_frames} 帧图像到 {output_dir} 目录")

def create_animation(tumor_frames, immune_frames, drug_frames, output_file="micro_war_animation.mp4"):
    """
    创建仿真过程的动画

    参数:
    - tumor_frames: 肿瘤密度帧列表
    - immune_frames: 免疫细胞密度帧列表
    - drug_frames: 药物浓度帧列表
    - output_file: 输出动画文件名
    """
    try:
        fig, ax = plt.subplots(figsize=(6, 6))

        # 初始化RGB图像
        rgb_stack = np.zeros((tumor_frames[0].shape[0], tumor_frames[0].shape[1], 3))
        rgb_stack[:,:,0] = tumor_frames[0]
        rgb_stack[:,:,1] = immune_frames[0]
        rgb_stack[:,:,2] = drug_frames[0]

        # 增强亮度以便观察
        display_img = np.clip(rgb_stack * 1.2, 0, 1)

        # 创建初始图像
        img = ax.imshow(display_img)
        ax.set_title(f"Step: 0 | R:Tumor G:Immune B:Drug")
        ax.axis('off')

        # 更新函数
        def update(frame):
            rgb_stack[:,:,0] = tumor_frames[frame]
            rgb_stack[:,:,1] = immune_frames[frame]
            rgb_stack[:,:,2] = drug_frames[frame]

            display_img = np.clip(rgb_stack * 1.2, 0, 1)
            img.set_data(display_img)
            ax.set_title(f"Step: {frame} | R:Tumor G:Immune B:Drug")
            return [img]

        # 创建动画
        num_frames = len(tumor_frames)
        anim = FuncAnimation(fig, update, frames=num_frames, interval=50, blit=True)

        # 保存动画
        print(f"正在创建动画，保存到 {output_file}...")
        try:
            anim.save(output_file, writer='ffmpeg', fps=20, dpi=150)
            print(f"动画已保存到 {output_file}")
        except Exception as e:
            print(f"保存动画失败: {e}")
            print("尝试使用pillow保存...")
            try:
                anim.save(output_file.replace('.mp4', '.gif'), writer='pillow', fps=10)
                print(f"动画已保存到 {output_file.replace('.mp4', '.gif')}")
            except Exception as e2:
                print(f"使用pillow保存也失败: {e2}")

        plt.close()
    except Exception as e:
        print(f"创建动画失败: {e}")

def plot_cell_counts(tumor_counts, immune_counts, drug_counts, time_steps=None, output_file="cell_counts.png"):
    """
    绘制细胞数量随时间变化的曲线

    参数:
    - tumor_counts: 肿瘤细胞数量列表
    - immune_counts: 免疫细胞数量列表
    - drug_counts: 药物浓度列表
    - time_steps: 时间步列表（可选）
    - output_file: 输出图像文件名
    """
    # 如果没有提供时间步，创建默认的
    if time_steps is None:
        time_steps = np.arange(len(tumor_counts))
    
    # 确保输入是numpy数组
    if isinstance(tumor_counts, list):
        tumor_counts = np.array(tumor_counts)
    if isinstance(immune_counts, list):
        immune_counts = np.array(immune_counts)
    if isinstance(drug_counts, list):
        drug_counts = np.array(drug_counts)

    # 绘制曲线
    plt.figure(figsize=(10, 6))
    plt.plot(time_steps, tumor_counts, 'r-', label='Tumor', linewidth=2)
    plt.plot(time_steps, immune_counts, 'g-', label='Immune', linewidth=2)
    plt.plot(time_steps, drug_counts, 'b-', label='Drug', linewidth=2)

    plt.xlabel('Time Step')
    plt.ylabel('Total Count')
    plt.title('Cell/Drug Counts Over Time')
    plt.legend()
    plt.grid(True)

    # 保存图像
    plt.savefig(output_file, dpi=150, bbox_inches='tight')
    plt.close()
    print(f"细胞数量曲线已保存到 {output_file}")
