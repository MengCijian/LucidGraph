# LucidGraph 1.0.2

基于 [AutoViz](https://github.com/AutoViML/AutoViz)、Matplotlib 和 PySide6 的 Windows 离线科研绘图程序。导入 CSV / XLSX / TXT 数据，选择字段与图表类型即可出图，支持高清预览、缩放与多格式出版级导出。

## 快速使用

双击根目录 `LucidGraph.exe` 启动。导入数据后检查字段与图表类型，点击「开始绘图」即可生成并导出图表。

- **图表类型**：折线图、散点图、点线图、3D 瀑布图、分布图、相关性热力图。
- **曲线、坐标与拟合**：支持最多 20 组 X/Y 曲线配对、左右双纵轴、误差列（Y Error Bar）、单曲线线型与颜色；统一配置 X 轴与左/右纵轴对数、坐标范围、轴标题、图标题与子图角标；内置线性、指数、对数、二次多项式、幂函数 5 种拟合（方程与 $R^2$、RMSE 显示于画廊下方，支持一键复制）。
- **样式与配色**：提供 4 套科研预设模板与实时预览，支持封闭/半开放坐标框、主/次网格、5 套离散色板、6 套 3D/热力图色带、字号挡位及多种中英文字体（缺字自动回退随包 Noto Sans CJK SC）。
- **导出与画布**：支持多选导出 PNG / SVG / PDF / TIFF (LZW) / EPS / JPEG，可配置 DPI（150–1200）、SVG 可编辑文本/转路径、透明背景、矢量数据栅格化、期刊尺寸预设/自定义 mm、3D 瀑布图视角与透明度，并默认沿用上一幅图设置。
- **常用快捷键**：`Ctrl+O` 导入、`Ctrl+R` 重新读取、`Ctrl+Enter` / `F5` 开始绘图、`Ctrl+,` 打开设置、画廊页 `Ctrl+C` 复制高清图、`Ctrl+S` 另存图表。
- **排错与迁移**：任务记录位于 `data/jobs`，缓存位于 `data/cache`；出错时查看对应任务的 `worker.log`。单独复制程序时保留 `LucidGraph.exe`、`_internal`、`samples`、`licenses` 和 `README.md`。

## 目录结构

```text
LucidGraph/
  LucidGraph.exe      程序入口（构建产物，不入库）
  _internal/          运行依赖（构建产物，不入库）
  data/               运行数据、偏好与缓存（不入库）
  samples/            VO₂ 热滞回线与变温拉曼光谱 3D 瀑布模拟示例
  licenses/           第三方组件许可与清单
  development/        源码、资源、测试与构建脚本
```

## 从源码运行与构建

需要 Windows x64 与 Python 3.11 x64：

```powershell
git clone https://github.com/MengCijian/LucidGraph.git
cd LucidGraph\development
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe app.py
```

测试与打包（在 `development/` 下执行）：

```powershell
New-Item -ItemType Directory -Force work | Out-Null
$env:QT_QPA_PLATFORM = 'offscreen'
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
Remove-Item Env:QT_QPA_PLATFORM
powershell -ExecutionPolicy Bypass -File scripts\build.ps1
```

## 致谢与许可

- 基于 [AutoViz](https://github.com/AutoViML/AutoViz) 二次开发，作者：UP 主 [@舆雪紅妝](https://space.bilibili.com/491623439)。
- 第三方许可见 [THIRD_PARTY_NOTICES.txt](licenses/THIRD_PARTY_NOTICES.txt) 与 `licenses/`；随包字体许可见 [NotoSansCJK-LICENSE.txt](development/assets/NotoSansCJK-LICENSE.txt)。
