import unittest
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from desktop.data import InputError, load_table, sheets

SAMPLES = Path(__file__).resolve().parents[1] / "tests" / "fixtures"


class DataTests(unittest.TestCase):
    def test_gb18030_semicolon_and_missing_values(self):
        frame, details = load_table(str(SAMPLES / "03_GBK分号.csv"))
        self.assertEqual(details["encoding"], "gb18030")
        self.assertEqual(details["separator"], ";")
        self.assertEqual(list(frame.columns), ["门店", "温度", "气压", "销售额"])
        self.assertEqual(details["missing"], 5)

    def test_excel_sheet_selection(self):
        path = str(SAMPLES / "04_多工作表.xlsx")
        self.assertEqual(sheets(path), ["数值数据", "混合数据"])
        first, _ = load_table(path, "数值数据")
        second, _ = load_table(path, "混合数据")
        self.assertEqual(first.shape, (120, 3))
        self.assertEqual(second.shape, (120, 5))
        self.assertIn("日期", second.columns)

    def test_iso_dates_preserved_as_dates(self):
        frame, details = load_table(str(SAMPLES / "02_中文混合数据.csv"))
        self.assertEqual(details["inferred_dates"], ["日期"])
        self.assertEqual(frame["日期"].dtype.kind, "M")
        self.assertEqual(frame["日期"].iloc[0].year, 2026)

    def test_empty_rejected(self):
        with self.assertRaisesRegex(InputError, "没有可分析"):
            load_table(str(SAMPLES / "05_empty.csv"))

    def test_unsupported_rejected(self):
        with self.assertRaisesRegex(InputError, "支持"):
            load_table(str(Path(__file__)))

    def test_missing_file_rejected(self):
        with self.assertRaisesRegex(InputError, "找不到"):
            load_table(str(SAMPLES / "does-not-exist.csv"))

    def test_txt_tab_and_whitespace_and_gbk(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            tab_file = Path(tmp) / "tab_data.txt"
            tab_file.write_text("日期\t温度\t电阻\n2026-01-01\t25.0\t100.5\n2026-01-02\t30.0\t88.2\n", encoding="utf-8")
            frame, details = load_table(str(tab_file))
            self.assertEqual(details["separator"], "\t")
            self.assertEqual(details["inferred_dates"], ["日期"])
            self.assertEqual(frame.shape, (2, 3))

            ws_file = Path(tmp) / "space_data.txt"
            ws_file.write_text("  温度   电流    样品\n  10.0   1.25   A1\n  20.0   2.50   A1\n", encoding="gb18030")
            frame2, details2 = load_table(str(ws_file))
            self.assertEqual(details2["encoding"], "gb18030")
            self.assertEqual(details2["separator"], "whitespace")
            self.assertEqual(list(frame2.columns), ["温度", "电流", "样品"])
            self.assertEqual(frame2.shape, (2, 3))


if __name__ == "__main__":
    unittest.main()
