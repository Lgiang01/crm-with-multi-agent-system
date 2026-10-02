import json
from pathlib import Path
from decimal import Decimal
from datetime import date, datetime
from django.core.serializers.json import DjangoJSONEncoder

BASE_DIR = Path(__file__).resolve().parent.parent.parent
SNAPSHOT_DIR = BASE_DIR / 'baseline_snapshots'
SNAPSHOT_DIR.mkdir(exist_ok=True)


class CustomJSONEncoder(DjangoJSONEncoder):
    def default(self, obj):
        if isinstance(obj, (datetime, date)):
            return obj.isoformat()
        if isinstance(obj, Decimal):
            return str(obj)
        if isinstance(obj, set):
            return sorted(list(obj))
        return super().default(obj)


def save_snapshot(name: str, data: dict):
    file_path = SNAPSHOT_DIR / f"{name}.json"
    with open(file_path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, cls=CustomJSONEncoder)
    return file_path


def load_snapshot(name: str) -> dict:
    file_path = SNAPSHOT_DIR / f"{name}.json"
    with open(file_path, "r", encoding="utf-8") as f:
        return json.load(f)
