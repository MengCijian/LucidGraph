from pathlib import Path
import numpy as np
import pandas as pd

root = Path(__file__).resolve().parents[1] / "tests" / "fixtures"
root.mkdir(exist_ok=True)
rng = np.random.default_rng(42)
n = 120
temperature = rng.normal(24, 3, n).round(2)
pressure = (101 + (temperature - 24) * 0.8 + rng.normal(0, 0.6, n)).round(2)
sales = (300 + temperature * 12 + rng.normal(0, 35, n)).round(2)
numeric = pd.DataFrame({"temperature": temperature, "pressure": pressure, "sales": sales})
numeric.to_csv(root / "01_numeric.csv", index=False)
mixed = pd.DataFrame({"日期": pd.date_range("2026-01-01", periods=n),
                      "门店": np.resize(["北京", "上海", "深圳"], n),
                      "温度": temperature, "气压": pressure, "销售额": sales})
mixed.loc[[3, 17, 49], "温度"] = np.nan
mixed.loc[[7, 41], "门店"] = None
mixed.to_csv(root / "02_中文混合数据.csv", index=False, encoding="utf-8-sig")
mixed.drop(columns="日期").to_csv(root / "03_GBK分号.csv", index=False, encoding="gb18030", sep=";")
with pd.ExcelWriter(root / "04_多工作表.xlsx", engine="openpyxl") as writer:
    numeric.to_excel(writer, sheet_name="数值数据", index=False)
    mixed.to_excel(writer, sheet_name="混合数据", index=False)
pd.DataFrame(columns=["a", "b"]).to_csv(root / "05_empty.csv", index=False)
pd.DataFrame({"a": [1] * 10, "b": [None] * 10}).to_csv(root / "06_constant.csv", index=False)
pd.DataFrame({"备注": ["这是一段需要分词处理的长文本" * 8 + str(index) for index in range(10)]}).to_csv(root / "07_long_text.csv", index=False, encoding="utf-8-sig")
print(f"Created {len(list(root.iterdir()))} sample files in {root}")
