import os
from datetime import datetime, timezone
from pathlib import Path

import orjson


def load_json(path):
  # JSONを1ファイル読み込む。大量に読む前提で標準jsonより速いorjsonを使う
  return orjson.loads(path.read_bytes())


def build_index(records, key):
  # リストを毎回線形探索せず、IDをキーにした辞書で引けるようにする
  return {record[key]: record for record in records}


def scan_input(input_dir):
  # 入力フォルダ配下のJSONを列挙する（中身はまだ読まない）
  files = []
  for path in sorted(input_dir.rglob("*.json")):
    files.append({
      "path": path.relative_to(input_dir).as_posix(),
      "size": path.stat().st_size,
    })
  return files


def main():
  input_dir = Path(os.environ.get("INPUT_DIR", "/data/input"))
  output_dir = Path(os.environ.get("OUTPUT_DIR", "/data/output"))
  output_dir.mkdir(parents=True, exist_ok=True)

  if not input_dir.is_dir():
    raise SystemExit(f"入力フォルダがありません: {input_dir}")

  files = scan_input(input_dir)
  manifest = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "file_count": len(files),
    "total_bytes": sum(f["size"] for f in files),
    "files": files,
  }
  (output_dir / "manifest.json").write_bytes(
    orjson.dumps(manifest, option=orjson.OPT_INDENT_2)
  )
  print(f"JSON {manifest['file_count']} 件 / {manifest['total_bytes']:,} bytes")
  print(f"manifest: {output_dir / 'manifest.json'}")


if __name__ == "__main__":
  main()
