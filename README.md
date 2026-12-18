# LucidGraph 1.0.2

基于 [AutoViz](https://github.com/AutoViML/AutoViz)、Matplotlib 和 PySide6 的 Windows 离线科研桌面绘图程序。导入 CSV / XLSX / TXT 数据，选好字段和图表类型即可一键出图，支持高清预览、缩放以及多格式出版级导出。

免安装程序，可通过[百度网盘](https://pan.baidu.com/s/1nTvUCzd9GjY3NTcs_pQQnw?pwd=mh93)获得，下载解压后即用噢~

## 核心特性

- **图表类型**：支持折线图、散点图、点线图、**3D 瀑布图**、分布图和相关性热力图。
- **曲线、坐标与拟合**：
  - 在「设置 → 曲线、坐标与拟合」中支持添加最多 20 组 X/Y 配对，独立配置左/右纵轴、图例名称、误差棒列（Y Error Bar）、单曲线线型与颜色。
  - 统一配置 **X 轴对数、左纵轴对数与右纵轴对数**，支持自定义坐标轴标题与显示范围（留空自动）、可选图标题及子图角标（如 `(a)`）。
  - 支持 **线性、指数、对数、二次多项式、幂函数** 五种拟合模型，拟合基于原始数值计算并以点划线区分，完整方程及 $R^2$、RMSE 展示于画廊下方并支持一键复制。
- **样式与配色**：
  - 内置 4 套一键科研模板（SCI 单栏默认、Nature 现代投稿、中文核心双栏、组会 PPT 宽屏）与实时样式预览。
  - 支持 `封闭 · 向内刻度` / `半开放 · 向外刻度` 坐标框风格、主/次刻度网格独立开关、5 套学术离散色板（经典学术 / Nature / Science / Okabe-Ito / 黑白灰度）与 6 套 3D/热力图连续色带。
  - 支持多种中英文字体（Noto Sans CJK SC / 宋体 / 黑体 / 微软雅黑 / 楷体；Arial / Times New Roman / Cambria Math / Calibri）、字号比例挡位、图例位置与边框开关。
- **多格式导出与画布设置**：
  - 支持多选导出 **PNG / SVG / PDF / TIFF (LZW 无损) / EPS / JPEG** 6 种格式；PDF/PS 嵌入 TrueType 字体（`fonttype=42`）。
  - 可配置位图 DPI（150 / 300 / 600 / 1200）、SVG 文本模式（转为路径 / 可编辑文本）、透明背景、矢量图数据层栅格化。
  - 支持期刊画布预设（自动 / 单栏 / 1.5 栏 / 双栏 / 正方形 / 宽屏 16:9 / 自定义 mm）、固定页面防裁切 / 紧凑裁剪版面模式，以及 3D 瀑布图的仰角、方位角、裙边透明度微调。
  - 内置 **默认沿用上一幅图设置** 开关：未手动修改时，导入新数据或切换工作表自动延续上一幅图的图表类型、坐标、拟合与样式设置。
- **界面与数据体验**：
  - 自适应长宽与等列宽数据预览表；自定义圆角动画下拉可选框。
  - 支持 UTF-8 / GB18030 CSV、TXT 及多工作表 XLSX，导入文件只读。内置 `VO₂` 热滞回线与 `变温拉曼光谱 3D 瀑布` 两套模拟示例。

## 使用提示

- 解压后的免安装程序双击 `LucidGraph.exe` 即可运行；单独移动或复制程序时，需一并保留 `LucidGraph.exe`、`_internal`、`samples`、`licenses` 和 `使用说明.md`。
- 任务结果保存在程序旁的 `data/jobs`，缓存保存在 `data/cache`。升级版本时保留 `data` 即可，已有图表需重新绘图才会应用新样式。
- 任务失败时底部会提示「当前任务出错！」，具体原因可查看对应任务目录下的 `worker.log`。

## 从源码运行

需要 Windows x64 和 Python 3.11 x64，在 PowerShell 中执行：

```powershell
git clone https://github.com/MengCijian/LucidGraph.git
cd LucidGraph\development
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.lock
.\.venv\Scripts\python.exe app.py
```

如果没有 `py` 启动器，将 `py -3.11` 换成 Python 3.11 的完整路径即可；无需手动激活虚拟环境。

## 测试与构建

在 `development/` 目录执行：

```powershell
New-Item -ItemType Directory -Force work | Out-Null
$env:QT_QPA_PLATFORM = 'offscreen'
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
Remove-Item Env:QT_QPA_PLATFORM
powershell -ExecutionPolicy Bypass -File scripts\build.ps1
```

构建完成后会在仓库根目录生成 `LucidGraph.exe`、`_internal/`、`licenses/` 和 `使用说明.md`。如需打包便携 ZIP，可运行：

```powershell
.\.venv\Scripts\python.exe scripts\release.py --zip
```

打包结果输出到 `development/releases/`。

## 目录结构

```text
LucidGraph/
  development/
    app.py                 源码启动入口
    desktop/               界面、数据处理、绘图、拟合与自定义控件
    assets/                图标、版本信息、字体及许可
    scripts/               构建、样例生成与验证脚本
    tests/                 单元测试与测试数据
    docs/                  使用与分发说明
    requirements.lock      依赖版本锁定
  samples/                 VO₂ 热滞回线与变温拉曼光谱 3D 瀑布模拟示例
  licenses/                第三方组件许可与清单
```

更多细节可参考 [开发说明](development/README.md) 和 [使用指南](development/docs/USER_GUIDE.md)。

## 致谢与许可

- 本项目基于 [AutoViz](https://github.com/AutoViML/AutoViz) 二次开发，作者：UP 主 [@舆雪紅妝](https://space.bilibili.com/491623439)。
- 第三方组件清单见 [THIRD_PARTY_NOTICES.txt](licenses/THIRD_PARTY_NOTICES.txt)，对应许可存放在 `licenses/`；随包 Noto Sans CJK 字体许可见 [字体许可](development/assets/NotoSansCJK-LICENSE.txt)。
