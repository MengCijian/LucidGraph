"""Synthetic VO2 demonstration only; no experimental measurements are included."""
from pathlib import Path
import hashlib,json
import numpy as np
import pandas as pd

development=Path(__file__).resolve().parents[1]
root=(development.parent if development.name == "development" else development)/"samples"
root.mkdir(exist_ok=True)
heating=np.linspace(25.0,100.0,151)
cooling=heating[::-1]
def resistance(temperature,center):
    high=100000.0*np.exp(-0.012*(temperature-25.0))
    low=100.0+0.35*(temperature-25.0)
    fraction=1.0/(1.0+np.exp((temperature-center)/1.6))
    return 10.0**(np.log10(low)+(np.log10(high)-np.log10(low))*fraction)
frame=pd.concat([
    pd.DataFrame({"温度（°C）":heating,"电阻（Ω）":resistance(heating,70.0),"过程":"升温"}),
    pd.DataFrame({"温度（°C）":cooling,"电阻（Ω）":resistance(cooling,64.0),"过程":"降温"})],ignore_index=True)
frame["电阻（Ω）"]=frame["电阻（Ω）"].round(5)
source=root/"VO2_热滞回线_模拟.csv"
frame.to_csv(source,index=False,encoding="utf-8-sig")
metadata={"synthetic":True,"title":"VO₂ 薄膜热滞回线（模拟数据）","description":"仅用于演示，不是真实实验测量。数值与转变温度均为人工预设。",
          "rows":len(frame),"x":"温度（°C）","y":"电阻（Ω）","group":"过程",
          "parameters":{"heating_center_C":70.0,"cooling_center_C":64.0,"width_C":1.6},
          "qualitative_reference":"https://www.nature.com/articles/s41598-018-25656-6",
          "data_sha256":hashlib.sha256(source.read_bytes()).hexdigest()}
(root/"VO2_热滞回线_模拟.json").write_text(json.dumps(metadata,ensure_ascii=False,indent=2),encoding="utf-8")
(root/"README.md").write_text("# VO₂ 热滞回线模拟示例\n\nCSV 为 25–100°C 的升温和降温模拟数据，温度为横坐标，电阻为纵坐标。\n所有电阻数值及转变中心均为人工预设，不是实验测量，也不是论文数据。\n图形定性参考：https://www.nature.com/articles/s41598-018-25656-6\n此前用于测试的通用数据已移至 tests/fixtures，不作为程序示例发布。\n",encoding="utf-8")
print("Created synthetic VO2 sample:",len(frame),"rows")
