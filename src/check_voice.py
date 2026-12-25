import argparse
import os
from collections import defaultdict

from loader import DataLoader


def build_vo_index(vo_directory):
  # (characterId, votype)ごとにId順へ並べる。
  # ArchiveVoiceのSourceは「votype_番号」形式で、番号はこの並びの何番目かを指す。
  # 例: posterchat_7はvotype=posterchatの7番目で、実体はdiscuss_001になる
  groups = defaultdict(list)
  for record in vo_directory.values():
    groups[(record["characterId"], record["votype"])].append(record)
  for records in groups.values():
    records.sort(key=lambda record: record["Id"])
  return groups


def find_vo_resource(vo_index, character_id, source):
  base, separator, number = source.rpartition("_")
  if not separator or not number.isdigit():
    return None
  records = vo_index.get((character_id, base), [])
  index = int(number) - 1
  if index < 0 or index >= len(records):
    return None
  return records[index]["voResource"]


def bubble_text(bubble_data, vo_resource):
  record = bubble_data.get(vo_resource)
  if record is None:
    return None
  segments = record.get("text", {}).get("female_jp", [])
  # 空のセグメントを除き、改行記号==RT==は空白に置き換えて1行にする
  parts = [segment.replace("==RT==", " ").strip() for segment in segments]
  return " ".join(part for part in parts if part)


def main():
  parser = argparse.ArgumentParser(
    description="CharacterArchiveVoiceからセリフを復元できるか検証する"
  )
  parser.add_argument(
    "--character-id",
    type=int,
    help="指定したキャラクターIDの分だけ出力する。省略時は全件",
  )
  args = parser.parse_args()

  input_dir = os.environ.get("INPUT_DIR", "/data/input")
  loader = DataLoader(input_dir)

  archive_voice = loader.bin_table("CharacterArchiveVoice")
  voice_texts = loader.language_table("CharacterArchiveVoice")
  vo_directory = loader.bin_table("VoDirectory")
  bubble_data = loader.bubble_table("BubbleData")

  vo_index = build_vo_index(vo_directory)

  records = sorted(
    archive_voice.values(),
    key=lambda record: (record["CharacterId"], record["Sort"], record["Id"]),
  )
  if args.character_id is not None:
    records = [r for r in records if r["CharacterId"] == args.character_id]

  missing_title = 0
  missing_vo = 0
  missing_bubble = 0
  for record in records:
    title = voice_texts.get(record["Title"])
    if title is None:
      missing_title += 1
      title = record["Title"]

    vo_resource = find_vo_resource(
      vo_index, record["CharacterId"], record["Source"]
    )
    if vo_resource is None:
      missing_vo += 1
      vo_resource = ""
      text = ""
    else:
      text = bubble_text(bubble_data, vo_resource)
      if text is None:
        missing_bubble += 1
        text = ""

    print(f"{record['Id']}, {title}, {vo_resource}, {text}")

  print(f"# 全{len(records)}件")
  print(f"# タイトルが引けなかった件数: {missing_title}")
  print(f"# voResourceが引けなかった件数: {missing_vo}")
  print(f"# BubbleDataに無かった件数: {missing_bubble}")


if __name__ == "__main__":
  main()
