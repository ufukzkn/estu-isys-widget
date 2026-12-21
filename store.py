"""Where the demo server keeps its data: in memory, or in MSSQL when ISYS_DB_HOST is set.

Both stores read the same seed (db/seed.json) and answer in the same shape, so the widget
cannot tell them apart. `python store.py` prints the whole database as one SQL script
(db/schema.sql plus the seed rows), for importing into SQL Server Management Studio.
"""
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo
import json
import os
import re
import secrets
import time

DB = Path(__file__).parent / "db"
SEED = json.loads((DB / "seed.json").read_text(encoding="utf-8"))
LISTS = ["TalepTipis", "Birimlers", "Konus", "KullaniciTipis"]
# The columns of a Taleps row the widget fills in; the rest are set here or by staff.
FORM = ["TalepTipiID", "BirimID", "KonuID", "KullaniciTipiID", "Aciklama",
        "TalepKisiAdi", "TalepKisiSoyadi", "TalepKisiEposta", "TalepKisiTelefon"]
ANSWER = ["TalepIslemeAlinmaTarihi", "TalepSonlanmaTarihi", "CevapAciklama", "cevapdosyaurl"]
LOCAL = {"localhost", "127.0.0.1", "::1"}


def now():
    """İŞYS keeps Turkish local time without an offset, so new rows do the same."""
    return datetime.now(ZoneInfo("Europe/Istanbul")).replace(tzinfo=None, microsecond=0)


def new_number():
    return secrets.token_hex(4).upper()


def allowed(widget, host):
    """A widget answers on its own site; the check is skipped for local testing."""
    return not host or host in LOCAL or host == widget["AlanAdi"]


def widget_answer(row):
    keys = ["WidgetKodu", "SiteAdi", "BirimID", "Konum", "Gorunum", "AltBosluk", "KvkkUrl"]
    return {key: row[key] for key in keys}


def iso(value):
    return value.isoformat() if isinstance(value, datetime) else value


class Invalid(ValueError):
    """The form sent something the tables do not accept."""


def form_row(fields):
    row = {name: (fields.get(name) or "").strip() for name in FORM}
    if not all(row.values()):
        raise Invalid("eksik alan")
    for name in FORM[:4]:
        if not row[name].isdigit():
            raise Invalid(name)
        row[name] = int(row[name])
    return row


class MemoryStore:
    """Everything lives in this process and is gone when the server stops."""

    name = "bellek"

    def __init__(self):
        self.tables = {name: rows for name, rows in SEED.items()}
        self.talepler = {}

    def lists(self):
        return {name: self.tables[name] for name in LISTS}

    def widget(self, code, host):
        row = next((w for w in self.tables["Widgets"] if w["WidgetKodu"] == code), None)
        if row and row["KayitDurumID"] == 1 and allowed(row, host):
            return widget_answer(row)

    def _name(self, table, id_column, name_column, value):
        return next((r[name_column] for r in self.tables[table] if r[id_column] == value), None)

    def add(self, fields, filename, source):
        row = form_row(fields)
        for table, column in [("TalepTipis", "TalepTipiID"), ("Birimlers", "BirimID"),
                              ("Konus", "KonuID"), ("KullaniciTipis", "KullaniciTipiID")]:
            if not any(r[column] == row[column] for r in self.tables[table]):
                raise Invalid(column)
        number = new_number()
        # Contact details are printed by the server, not kept: the demo has no staff side.
        for name in FORM[5:]:
            row.pop(name)
        self.talepler[number] = {**row, "TalepNo": number, "dosyaurl": filename, "DurumID": 1,
                                 "TalepTarihi": now(), **dict.fromkeys(ANSWER)}
        return number

    def find(self, number):
        talep = self.talepler.get(number)
        if not talep:
            return None
        durum = next(d for d in self.tables["Durums"] if d["DurumID"] == talep["DurumID"])
        return {
            "TalepNo": number, "DurumAdi": durum["DurumAdı"], "DurumAciklama": durum["DurumAciklama"],
            "TalepTipiAdi": self._name("TalepTipis", "TalepTipiID", "TalepTipiAdi", talep["TalepTipiID"]),
            "BirimAdi": self._name("Birimlers", "BirimID", "BirimAdi", talep["BirimID"]),
            "KonuAdi": self._name("Konus", "KonuID", "KonuAdi", talep["KonuID"]),
            "TalepTarihi": iso(talep["TalepTarihi"]), "Aciklama": talep["Aciklama"],
            "dosyaurl": talep["dosyaurl"], **{key: iso(talep[key]) for key in ANSWER},
        }


def literal(value):
    if value is None:
        return "NULL"
    if isinstance(value, (int, float)):
        return str(value)
    return "N'" + str(value).replace("'", "''") + "'"


def seed_sql():
    """INSERTs for the seed rows, each table filled only while it is still empty."""
    batches = []
    for table, rows in SEED.items():
        columns = list(rows[0])
        identity = columns[0].endswith("ID")
        values = ",\n    ".join("(" + ", ".join(literal(r[c]) for c in columns) + ")" for r in rows)
        insert = f"INSERT INTO {table} ({', '.join(f'[{c}]' for c in columns)}) VALUES\n    {values};"
        if identity:
            insert = f"SET IDENTITY_INSERT {table} ON;\n{insert}\nSET IDENTITY_INSERT {table} OFF;"
        batches.append(f"IF NOT EXISTS (SELECT 1 FROM {table})\nBEGIN\n{insert}\nEND")
    return "\nGO\n".join(batches) + "\nGO\n"


def script():
    return (DB / "schema.sql").read_text(encoding="utf-8") + "\n-- ===== Örnek veri (db/seed.json) =====\n\n" + seed_sql()


def batches(sql):
    return [b.strip() for b in re.split(r"^\s*GO\s*$", sql, flags=re.M) if b.strip()]


class SqlStore:
    """MSSQL, set up from db/schema.sql and db/seed.json on the first start."""

    name = "MSSQL"

    def __init__(self):
        import pymssql
        self.pymssql = pymssql
        self.settings = dict(server=os.environ["ISYS_DB_HOST"], port=os.environ.get("ISYS_DB_PORT", "1433"),
                             user=os.environ.get("ISYS_DB_USER", "sa"),
                             password=os.environ["ISYS_DB_PASSWORD"], charset="UTF-8")
        self.database = os.environ.get("ISYS_DB_NAME", "ISYS")
        if not re.fullmatch(r"\w+", self.database):
            raise SystemExit("ISYS_DB_NAME yalnızca harf, rakam ve _ içerebilir.")
        self._set_up()

    def _set_up(self):
        # SQL Server takes a while to accept connections after its container starts.
        for attempt in range(30):
            try:
                with self.pymssql.connect(**self.settings, database="master", autocommit=True) as db:
                    db.cursor().execute(f"IF DB_ID('{self.database}') IS NULL CREATE DATABASE {self.database}")
                break
            except self.pymssql.OperationalError:
                if attempt == 29:
                    raise
                time.sleep(2)
        with self.connect() as db:
            cursor = db.cursor()
            for batch in batches(script()):
                cursor.execute(batch)
            db.commit()

    def connect(self):
        return self.pymssql.connect(**self.settings, database=self.database)

    def _rows(self, sql, *params):
        with self.connect() as db:
            cursor = db.cursor(as_dict=True)
            cursor.execute(sql, params)
            return cursor.fetchall()

    def lists(self):
        columns = {name: list(SEED[name][0]) for name in LISTS}
        return {name: self._rows(f"SELECT {', '.join(cols)} FROM {name}") for name, cols in columns.items()}

    def widget(self, code, host):
        rows = self._rows("SELECT * FROM Widgets WHERE WidgetKodu = %s AND KayitDurumID = 1", code)
        if rows and allowed(rows[0], host):
            return widget_answer(rows[0])

    def add(self, fields, filename, source):
        row = form_row(fields)
        number = new_number()
        row.update(TalepNo=number, dosyaurl=filename, TalepTarihi=now(), DurumID=1, KayitDurumID=1)
        try:
            with self.connect() as db:
                cursor = db.cursor()
                cursor.execute(f"INSERT INTO Taleps ({', '.join(row)}) OUTPUT INSERTED.TalepID "
                               f"VALUES ({', '.join(['%s'] * len(row))})", tuple(row.values()))
                talep_id = cursor.fetchone()[0]
                cursor.execute(
                    "INSERT INTO TalepKaynaklari (TalepID, WidgetID, SayfaUrl, SayfaBasligi, Tarayici, "
                    "IsletimSistemi, CihazTipi) VALUES (%s, (SELECT WidgetID FROM Widgets WHERE WidgetKodu = %s), "
                    "%s, %s, %s, %s, %s)",
                    (talep_id, source.get("WidgetKodu"), source.get("pageUrl"), source.get("pageTitle"),
                     source.get("browser"), source.get("operatingSystem"), source.get("deviceType")))
                db.commit()
        except self.pymssql.IntegrityError as error:
            raise Invalid(str(error)) from error
        return number

    def find(self, number):
        rows = self._rows("""
            SELECT t.TalepNo, d.[DurumAdı] AS DurumAdi, d.DurumAciklama, tt.TalepTipiAdi, b.BirimAdi,
                   k.KonuAdi, t.TalepTarihi, t.TalepIslemeAlinmaTarihi, t.TalepSonlanmaTarihi,
                   t.CevapAciklama, t.cevapdosyaurl, t.Aciklama, t.dosyaurl
            FROM Taleps t
            JOIN Durums d ON d.DurumID = t.DurumID
            JOIN TalepTipis tt ON tt.TalepTipiID = t.TalepTipiID
            JOIN Birimlers b ON b.BirimID = t.BirimID
            JOIN Konus k ON k.KonuID = t.KonuID
            WHERE t.TalepNo = %s AND t.KayitDurumID = 1""", number)
        return {key: iso(value) for key, value in rows[0].items()} if rows else None


def open_store():
    return SqlStore() if os.environ.get("ISYS_DB_HOST") else MemoryStore()


if __name__ == "__main__":
    import sys
    sys.stdout.reconfigure(encoding="utf-8")
    print(script())
