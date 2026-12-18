from pathlib import Path
import csv
import re

MAX_ROWS = 200_000
MAX_COLUMNS = 80


class InputError(ValueError):
    pass


def sheets(path: str) -> list[str]:
    import pandas as pd
    with pd.ExcelFile(path, engine="openpyxl") as book:
        return book.sheet_names


def _detect_text_separator(sample: str, suffix: str) -> tuple[str, str]:
    """返回 (pandas sep 参数, details 中记录的 separator 描述)。"""
    lines = [line for line in sample.splitlines() if line.strip()][:20]
    first = lines[0] if lines else ""
    if suffix == ".txt":
        # 优先识别明确的制表符或常见分隔符
        if "\t" in first and len(first.split("\t")) >= 2:
            return "\t", "\t"
        try:
            dialect = csv.Sniffer().sniff(sample, delimiters=",;\t|")
            if dialect.delimiter in first and len(first.split(dialect.delimiter)) >= 2:
                return dialect.delimiter, dialect.delimiter
        except csv.Error:
            pass
        # 科研仪器常见的多空格 / 空白对齐文本表
        if len(re.split(r"\s+", first.strip())) >= 2:
            return r"\s+", "whitespace"
        return ",", ","
    try:
        delimiter = csv.Sniffer().sniff(sample, delimiters=",;\t|").delimiter
    except csv.Error:
        delimiter = ","
    return delimiter, delimiter


def load_table(path: str, sheet: str | int = 0):
    import pandas as pd
    source = Path(path)
    if not source.is_file():
        raise InputError("找不到数据文件，请重新选择。")
    if source.stat().st_size > 100 * 1024 * 1024:
        raise InputError("当前验证版支持 100 MB 以内的文件，请先拆分数据。")
    suffix = source.suffix.lower()
    details = {"file": str(source.resolve()), "sheet": sheet, "encoding": None, "separator": None}
    try:
        if suffix == ".xlsx":
            frame = pd.read_excel(source, sheet_name=sheet, engine="openpyxl", nrows=MAX_ROWS + 1)
        elif suffix in (".csv", ".txt"):
            frame = None
            for encoding in ("utf-8-sig", "gb18030"):
                try:
                    with source.open(encoding=encoding, newline="") as stream:
                        sample = stream.read(8192)
                    sep_arg, sep_label = _detect_text_separator(sample, suffix)
                    read_kwargs = {"encoding": encoding, "sep": sep_arg, "nrows": MAX_ROWS + 1}
                    if sep_label == "whitespace":
                        read_kwargs["engine"] = "python"
                    frame = pd.read_csv(source, **read_kwargs)
                    details.update(encoding=encoding, separator=sep_label)
                    break
                except UnicodeDecodeError:
                    continue
            if frame is None:
                raise InputError("无法识别文本编码，请另存为 UTF-8 后重试。")
        else:
            raise InputError("当前版本支持 .csv、.xlsx 和 .txt 文件。")
    except InputError:
        raise
    except Exception as error:
        raise InputError(f"读取失败：{error}") from error
    if frame.empty:
        raise InputError("文件没有可分析的数据行。")
    if len(frame) > MAX_ROWS:
        raise InputError(f"当前验证版最多读取 {MAX_ROWS:,} 行，请拆分数据后重试；未静默截断数据。")
    if len(frame.columns) > MAX_COLUMNS:
        raise InputError(f"当前验证版最多读取 {MAX_COLUMNS} 列，请先保留需要分析的列。")
    frame.columns = [str(column).strip() for column in frame.columns]
    if len(set(frame.columns)) != len(frame.columns):
        raise InputError("列名转换为文本后出现重复，请为每一列设置唯一列名。")
    inferred_dates = []
    if suffix in (".csv", ".txt"):
        # Only infer unambiguous ISO calendar dates; never treat arbitrary IDs as dates.
        for column in frame.select_dtypes(include=["object", "string"]):
            values = frame[column].dropna().astype(str)
            if len(values) and values.str.fullmatch(r"\d{4}-\d{2}-\d{2}(?:[ T]\d{2}:\d{2}(?::\d{2})?)?").all():
                converted = pd.to_datetime(frame[column], errors="coerce", format="mixed")
                if converted.notna().sum() == len(values):
                    frame[column] = converted
                    inferred_dates.append(column)
    details.update(rows=len(frame), columns=len(frame.columns), missing=int(frame.isna().sum().sum()), inferred_dates=inferred_dates)
    return frame, details
