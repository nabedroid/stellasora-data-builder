import csv
import os

import orjson


# bin/item.jsonのType。22は未判明
ITEM_TYPE_NAMES = {
  1: "通常アイテム",
  2: "ロスレコ突破素材",
  3: "キャラ名",
  4: "やる気",
  5: "権限経験値",
  6: "素質",
  7: "ロスレコ",
  10: "巡遊者イメージ",
  11: "星巡り定期券",
  12: "称号",
  13: "名誉称号",
  14: "アイコン",
  15: "シリーズ称号",
  16: "追跡依頼書",
  17: "捕物ライセンス",
  18: "巡遊者",
  19: "家具",
  21: "支援経験値",
  22: None,
}

# 名前だけでは何か分からないため、表示名に種別を付けるType
DISPLAY_PREFIX_TYPES = {12, 13, 15}


def build_reward(loader, item_by_id, item_id, quantity):
  item = item_by_id[item_id]
  item_type = item["Type"]
  item_type_name = ITEM_TYPE_NAMES.get(item_type)
  name = loader.text("item", item["Title"])
  if item_type in DISPLAY_PREFIX_TYPES:
    display_name = f"{item_type_name}「{name}」"
  else:
    display_name = name
  return {
    "item_id": item_id,
    "item_type": item_type,
    "item_type_name": item_type_name,
    "name": name,
    "display_name": display_name,
    "quantity": quantity,
  }


def build_records(loader):
  achievements = loader.bin_table("Achievement")
  records = achievements.values() if isinstance(achievements, dict) else achievements
  ui_texts = loader.language_table("UIText")
  item_by_id = loader.bin_index("item")

  output_records = []
  for record in sorted(records, key=lambda r: r["Id"]):
    rewards = []
    for slot in (1, 2):
      item_id = record.get(f"Tid{slot}")
      if item_id:
        rewards.append(
          build_reward(loader, item_by_id, item_id, record.get(f"Qty{slot}"))
        )

    type_id = record["Type"]
    output_records.append({
      "id": record["Id"],
      "achieve_id": record["AchieveId"],
      "title": loader.text("Achievement", record["Title"]),
      "description": loader.text("Achievement", record["Desc"]),
      "rarity": record["Rarity"],
      "type_id": type_id,
      "type_name": ui_texts.get(f"UIText.Achievement_Type_{type_id}.1"),
      "complete_cond": record["CompleteCond"],
      "aim_num_show": record.get("AimNumShow"),
      "rewards": rewards,
    })
  return output_records


def write_csv(records, path):
  # Excelで開く確認用。主要項目だけを平坦化する
  fieldnames = [
    "id",
    "achieve_id",
    "type_id",
    "type_name",
    "title",
    "description",
    "rarity",
    "complete_cond",
    "aim_num_show",
    "reward1_name",
    "reward1_quantity",
    "reward2_name",
    "reward2_quantity",
  ]
  with open(path, "w", encoding="utf-8-sig", newline="") as f:
    writer = csv.DictWriter(f, fieldnames=fieldnames)
    writer.writeheader()
    for record in records:
      row = {name: record[name] for name in fieldnames[:9]}
      for slot in (1, 2):
        reward = record["rewards"][slot - 1] if len(record["rewards"]) >= slot else None
        row[f"reward{slot}_name"] = reward["display_name"] if reward else ""
        row[f"reward{slot}_quantity"] = reward["quantity"] if reward else ""
      writer.writerow(row)


def export(loader, output_dir):
  records = build_records(loader)
  json_path = os.path.join(output_dir, "achievement.json")
  csv_path = os.path.join(output_dir, "achievement.csv")
  with open(json_path, "wb") as f:
    f.write(orjson.dumps(records, option=orjson.OPT_INDENT_2))
  write_csv(records, csv_path)
  print(f"Achievement {len(records)} 件")
  print(f"json: {json_path}")
  print(f"csv: {csv_path}")
  return records
