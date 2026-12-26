import argparse
import os
from datetime import datetime, timezone

import orjson

from exports import achievement, character
from loader import DataLoader
from wiki import achievement as wiki_achievement
from wiki import character as wiki_character


def scan_input(input_dir):
  # 入力フォルダ配下のJSONを列挙する（中身はまだ読まない）
  files = []
  for root, dirs, filenames in os.walk(input_dir):
    dirs.sort()
    for filename in sorted(filenames):
      if filename.endswith(".json"):
        path = os.path.join(root, filename)
        files.append({
          "path": os.path.relpath(path, input_dir).replace(os.sep, "/"),
          "size": os.path.getsize(path),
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
  manifest_path = os.path.join(output_dir, "manifest.json")
  with open(manifest_path, "wb") as f:
    f.write(orjson.dumps(manifest, option=orjson.OPT_INDENT_2))
  print(f"JSON {manifest['file_count']} 件 / {manifest['total_bytes']:,} bytes")
  print(f"manifest: {manifest_path}")


def main():
  parser = argparse.ArgumentParser(description="ステラソラのデータを整理して出力する")
  parser.add_argument(
    "command",
    nargs="?",
    default="manifest",
    choices=["manifest", "achievement", "wiki-achievement", "character", "wiki-character", "all"],
    help="出力するカテゴリ。省略時はmanifest",
  )
  parser.add_argument("--id", type=int, help="character/wiki-characterで出力する巡遊者ID")
  parser.add_argument("--style", default="legacy", choices=["legacy", "switch"],
                      help="wiki-characterの形式。legacyは現行、switchはswitchプラグイン形式")
  args = parser.parse_args()

  input_dir = os.environ.get("INPUT_DIR", "/data/input")
  output_dir = os.environ.get("OUTPUT_DIR", "/data/output")
  os.makedirs(output_dir, exist_ok=True)

  if not os.path.isdir(input_dir):
    raise SystemExit(f"入力フォルダがありません: {input_dir}")

  # loaderは1回の実行で1つ作り、各export処理で使い回す
  loader = DataLoader(input_dir)

  if args.command in ("manifest", "all"):
    export_manifest(input_dir, output_dir)
  if args.command in ("achievement", "all"):
    achievement.export(loader, output_dir)
  if args.command in ("character", "all"):
    character.export(loader, output_dir, args.id)
  if args.command in ("wiki-achievement", "all"):
    wiki_achievement.export(output_dir)
  if args.command == "wiki-character":
    wiki_character.export(output_dir, args.style, args.id)


if __name__ == "__main__":
  main()
