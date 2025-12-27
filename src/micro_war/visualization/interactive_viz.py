import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import dash
from dash import dcc, html, Input, Output, callback
import numpy as np
from typing import List, Tuple, Dict, Any

class InteractiveVisualizer:
    """交互式可视化类，使用Plotly和Dash创建高级可视化"""

    def __init__(self):
        self.app = dash.Dash(__name__)
        self.setup_layout()
        self.setup_callbacks()

    def setup_layout(self):
        """设置Dash应用的布局"""
        self.app.layout = html.Div([
            html.H1("微观战争：肿瘤-免疫-药物动态交互仿真"),

            html.Div([
                html.Div([
                    html.H3("仿真控制"),
                    html.Button("开始仿真", id="start-button", n_clicks=0),
                    html.Button("暂停仿真", id="pause-button", n_clicks=0),
                    html.Button("重置仿真", id="reset-button", n_clicks=0),
                    html.Div([
                        html.Label("仿真速度"),
                        dcc.Slider(
                            id="speed-slider",
                            min=1, max=10, step=1, value=5,
                            marks={i: str(i) for i in range(1, 11)},
                            tooltip={"placement": "bottom", "always_visible": True}
                        ),
                    ]),
                    html.Div([
                        html.Label("当前时间步"),
                        html.Div(id="current-step", children="0")
                    ])
                ], style={"width": "20%", "display": "inline-block"}),

                html.Div([
                    dcc.Graph(id="simulation-plot"),
                ], style={"width": "75%", "float": "right"}),
            ]),

            html.Div([
                html.Div([
                    dcc.Graph(id="cell-counts-plot"),
                ], style={"width": "49%", "display": "inline-block"}),

                html.Div([
                    dcc.Graph(id="phase-space-plot"),
                ], style={"width": "49%", "float": "right"}),
            ]),

            html.Div([
                html.H3("参数调整"),
                html.Div([
                    html.Label("肿瘤扩散系数"),
                    dcc.Slider(
                        id="tumor-diffusion",
                        min=0.01, max=0.2, step=0.01, value=0.05,
                        marks={i/100: f"{i/100:.2f}" for i in range(1, 21)},
                        tooltip={"placement": "bottom", "always_visible": True}
                    ),
                ]),
                html.Div([
                    html.Label("免疫扩散系数"),
                    dcc.Slider(
                        id="immune-diffusion",
                        min=0.05, max=0.5, step=0.05, value=0.2,
                        marks={i/20: f"{i/20:.2f}" for i in range(1, 11)},
                        tooltip={"placement": "bottom", "always_visible": True}
                    ),
                ]),
                html.Div([
                    html.Label("药物扩散系数"),
                    dcc.Slider(
                        id="drug-diffusion",
                        min=0.2, max=1.0, step=0.1, value=0.8,
                        marks={i/10: f"{i/10:.1f}" for i in range(2, 11)},
                        tooltip={"placement": "bottom", "always_visible": True}
                    ),
                ]),
                html.Div([
                    html.Label("给药策略"),
                    dcc.Dropdown(
                        id="drug-strategy",
                        options=[
                            {"label": "单次给药", "value": "single"},
                            {"label": "周期性给药", "value": "periodic"},
                            {"label": "自适应给药", "value": "adaptive"},
                        ],
                        value="single",
                    ),
                ]),
            ]),

            dcc.Interval(
                id="interval-component",
                interval=500,  # 500毫秒更新一次
                n_intervals=0,
                disabled=True,
            ),

            dcc.Store(id="simulation-state"),
            dcc.Store(id="simulation-params"),
        ])

    def setup_callbacks(self):
        """设置Dash应用的回调函数"""
        # 这里会有多个回调函数处理用户交互和仿真更新
        # 由于篇幅限制，这里只展示一个示例回调

        @self.app.callback(
            Output("interval-component", "disabled"),
            Input("start-button", "n_clicks"),
            Input("pause-button", "n_clicks"),
            Input("reset-button", "n_clicks"),
            prevent_initial_call=True,
        )
        def control_simulation(start_clicks, pause_clicks, reset_clicks):
            """控制仿真的开始、暂停和重置"""
            ctx = dash.callback_context
            if not ctx.triggered:
                return True

            button_id = ctx.triggered[0]["prop_id"].split(".")[0]

            if button_id == "start-button":
                return False  # 启用间隔组件，开始仿真
            elif button_id == "pause-button":
                return True   # 禁用间隔组件，暂停仿真
            elif button_id == "reset-button":
                return True   # 禁用间隔组件，重置仿真

            return True

    def create_heatmap(self, tumor_grid, immune_grid, drug_grid, step):
        """创建RGB热力图"""
        rgb_image = np.stack([tumor_grid, immune_grid, drug_grid], axis=2)

        fig = go.Figure()
        fig.add_trace(go.Image(z=rgb_image))

        fig.update_layout(
            title=f"微观战争仿真 - 时间步: {step}",
            xaxis=dict(visible=False),
            yaxis=dict(visible=False, scaleanchor="x"),
            margin=dict(l=0, r=0, b=0, t=40),
        )

        return fig

    def create_cell_counts_plot(self, tumor_counts, immune_counts, drug_counts, steps):
        """创建细胞数量变化曲线"""
        fig = go.Figure()

        fig.add_trace(go.Scatter(
            x=steps,
            y=tumor_counts,
            mode="lines",
            name="肿瘤细胞",
            line=dict(color="red", width=2),
        ))

        fig.add_trace(go.Scatter(
            x=steps,
            y=immune_counts,
            mode="lines",
            name="免疫细胞",
            line=dict(color="green", width=2),
        ))

        fig.add_trace(go.Scatter(
            x=steps,
            y=drug_counts,
            mode="lines",
            name="药物浓度",
            line=dict(color="blue", width=2),
        ))

        fig.update_layout(
            title="细胞/药物数量随时间变化",
            xaxis_title="时间步",
            yaxis_title="总数量",
            legend=dict(x=0, y=1),
            margin=dict(l=0, r=0, b=0, t=40),
        )

        return fig

    def create_phase_space_plot(self, tumor_counts, immune_counts, steps):
        """创建相空间图"""
        fig = go.Figure()

        # 创建颜色映射，表示时间进展
        colors = steps

        fig.add_trace(go.Scatter(
            x=tumor_counts,
            y=immune_counts,
            mode="markers",
            marker=dict(
                color=colors,
                colorscale="Viridis",
                size=5,
                colorbar=dict(title="时间步"),
            ),
            name="相空间轨迹",
        ))

        fig.update_layout(
            title="肿瘤-免疫系统相空间",
            xaxis_title="肿瘤细胞数量",
            yaxis_title="免疫细胞数量",
            margin=dict(l=0, r=0, b=0, t=40),
        )

        return fig

    def run(self, debug=False):
        """运行Dash应用"""
        self.app.run(debug=debug)
