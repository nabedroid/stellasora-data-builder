import argparse
import os
from datetime import datetime, timezone
from pathlib import Path

import orjson

from exports import achievement
from loader import DataLoader


def scan_input(input_dir):
  # 入力フォルダ配下のJSONを列挙する（中身はまだ読まない）
  files = []
  for path in sorted(input_dir.rglob("*.json")):
    files.append({
      "path": path.relative_to(input_dir).as_posix(),
      "size": path.stat().st_size,
    })
  return files


def export_manifest(input_dir, output_dir):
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


def main():
  parser = argparse.ArgumentParser(description="ステラソラのデータを整理して出力する")
  parser.add_argument(
    "command",
    nargs="?",
    default="manifest",
    choices=["manifest", "achievement", "all"],
    help="出力するカテゴリ。省略時はmanifest",
  )
  args = parser.parse_args()

  input_dir = Path(os.environ.get("INPUT_DIR", "/data/input"))
  output_dir = Path(os.environ.get("OUTPUT_DIR", "/data/output"))
  output_dir.mkdir(parents=True, exist_ok=True)

  if not input_dir.is_dir():
    raise SystemExit(f"入力フォルダがありません: {input_dir}")

  # loaderは1回の実行で1つ作り、各export処理で使い回す
  loader = DataLoader(input_dir)

  if args.command in ("manifest", "all"):
    export_manifest(input_dir, output_dir)
  if args.command in ("achievement", "all"):
    achievement.export(loader, output_dir)


if __name__ == "__main__":
  main()
