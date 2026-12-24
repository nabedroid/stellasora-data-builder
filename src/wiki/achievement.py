import os

import orjson


def load_records(output_dir):
  # 整形済みのachievement.jsonを読み込む。生データはここでは読まない
  path = os.path.join(output_dir, "achievement.json")
  if not os.path.isfile(path):
    raise FileNotFoundError(
      f"入力ファイルがありません: {path}（先にachievementを実行してください）"
    )
  with open(path, "rb") as f:
    records = orjson.loads(f.read())
  if not isinstance(records, list):
    raise ValueError(f"achievement.jsonは配列である必要があります: {path}")
  return records


def group_by_type(records):
  # タブ（type_id）ごとに分け、ID順に並べる
  grouped = {}
  for record in records:
    grouped.setdefault(record["type_id"], []).append(record)
  for type_records in grouped.values():
    type_records.sort(key=lambda record: record["id"])
  return grouped


def render_type_section(type_id, type_name, records):
  section = []
  for record in records:
    section.append(",".join([
      record["title"],
      record["description"],
      f'{record["rewards"][0]["display_name"]} {record["rewards"][0]["quantity"]}',
      f'{record["rewards"][1]["display_name"]} {record["rewards"][1]["quantity"]}' if len(record["rewards"]) > 1 else "",
    ]))
  return "\n".join(section)


def export(output_dir):
  records = load_records(output_dir)
  grouped = group_by_type(records)

  wiki_dir = os.path.join(output_dir, "wiki")
  type_dir = os.path.join(wiki_dir, "実績")
  os.makedirs(type_dir, exist_ok=True)

  sections = []
  for type_id in sorted(grouped):
    type_records = grouped[type_id]
    type_name = type_records[0]["type_name"]
    section = render_type_section(type_id, type_name, type_records)
    if not section.endswith("\n"):
      section += "\n"
    sections.append(section)

    type_path = os.path.join(type_dir, f"{type_name}.txt")
    with open(type_path, "w", encoding="utf-8", newline="\n") as f:
      f.write(section)
    print(f"type-{type_id} {type_name}: {len(type_records)} 件 -> {type_path}")

  page_path = os.path.join(wiki_dir, "achievement.txt")
  with open(page_path, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(sections))
  print(f"Wiki実績一覧 {len(records)} 件")
  print(f"page: {page_path}")
  return records
