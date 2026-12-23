# قراءة الملفات: CSV أو Excel (مع اختيار الشيت)

import codecs
import csv
import re

import pandas as pd


def detect_separator(file, encoding):
    # بنشوف سطر العناوين: أنهي فاصل بيقسمه لأكبر عدد أعمدة
    file.seek(0)
    header = file.read(65536).decode(encoding, errors="replace").partition("\n")[0]
    file.seek(0)
    if not header.strip():
        return ","
    return max([",", ";", "\t", "|"], key=lambda sep: len(next(csv.reader([header], delimiter=sep))))


def detect_encoding(file):
    # UTF-8 الأول، ولو مانفعش نخمّن: UTF-16 أو عربي (cp1256) أو أوروبي (cp1252)
    file.seek(0)
    raw = file.read()
    file.seek(0)
    if raw.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return "utf-16"
    try:
        raw.decode("utf-8-sig")
        return "utf-8-sig"
    except UnicodeDecodeError:
        pass
    # الكلام العربي بيطلع حروف عالية ورا بعض، أما é و ü فبتيجي متفرقة
    if len(re.findall(rb"[\xc0-\xff]{3}", raw)) > 0:
        return "cp1256"
    try:
        raw.decode("cp1252")
        return "cp1252"
    except UnicodeDecodeError:
        return "latin-1"            # بيقرا أي byte


def list_sheets(file):
    # أسماء الشيتات في ملف Excel
    file.seek(0)
    return pd.ExcelFile(file).sheet_names


def read_file(file, sheet=None):
    df = _read(file, sheet)
    df.columns = df.columns.astype(str)      # أسماء أعمدة رقمية زي 2020
    return df


def _read(file, sheet):
    # بنعرف نوع الملف من الامتداد
    name = file.name.lower()
    file.seek(0)
    if name.endswith(".csv"):
        encoding = detect_encoding(file)
        sep = detect_separator(file, encoding)
        return pd.read_csv(file, low_memory=False, encoding=encoding, sep=sep)
    if name.endswith((".xlsx", ".xls")):
        return pd.read_excel(file, sheet_name=sheet or 0)
    raise ValueError("Unsupported file type. Please upload a CSV or Excel file.")
