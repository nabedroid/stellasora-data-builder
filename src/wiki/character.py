import json
import os
import re


# Wiki整形のベース。Paramの出し方だけを形式で切り替え、
# switchプラグイン形式へ移行する際も本文の組み立ては変えない。

SKILL_SECTIONS = (
  ("normal", "通常攻撃", "skill1", "#4f658b", "Normal"),
  ("skill", "主力スキル", "skill2", "#4859af", "Skill_Main"),
  ("assist_skill", "支援スキル", "skill3", "#4859af", "Skill_Support"),
  ("ultimate", "必殺技", "skill4", "#c2459f", "Ultra"),
)

ELEMENT_COLORS = {
  "水": "#51c3ed", "火": "#e65832", "地": "#a56235",
  "風": "#91ba39", "光": "#eea74f", "闇": "#bd67b2",
}


def convert_text(text):
  if not text:
    return ""
  text = text.replace("\u000b", "&br;")
  text = text.replace("\r\n", "&br;").replace("\n", "&br;")
  def tooltip(match):
    term = match.group(1)
    icons = {"水": "Water", "火": "Fire", "地": "Earth", "風": "Wind", "光": "Light", "闇": "Dark"}
    element = term[0] if term.endswith("属性の印") or "属性の印：" in term else None
    icon = ""
    if element in icons:
      icon = f"&ref(img/Icon_ElementTag_{icons[element]}1_small.png,zoom,nolink,18x18);"
    return f"&tooltip({term},color=#6a90e7);{icon}"
  text = re.sub(r"##([^#]+)#\d+#", tooltip, text)
  # ゲーム側の色タグをWikiの&colorに変換し、範囲はそのまま保つ
  text = re.sub(r"<color=(#[0-9a-fA-F]+)>", r"&color(\1){", text).replace("</color>", "};")
  text = re.sub(r'<sprite name="[^"]*">', "", text)
  return text.replace("==PLAYER_NAME==", "プレイヤー名")


def render_param(param, style, group, level=None):
  # Paramの値の出し方はここに集約する
  values = param["values"]
  if not values:
    return ""
  if style == "switch" and param["axis"] in ("skill_level", "potential_level") and len(values) > 1:
    return "&switch(group=" + group + "){" + ":".join(values) + "};"
  if level is not None:
    return values[min(level, len(values)) - 1]
  if param["axis"] == "potential_level" and len(values) > 1:
    if values[0] == values[min(6, len(values)) - 1]:
      return values[0]
    return f"{values[0]}~{values[min(6, len(values)) - 1]}"
  if param["axis"] == "skill_level" and len(values) > 1:
    return values[min(10, len(values)) - 1]
  return values[-1]


def fill_text(text, params, style, group, level=None, color="#f98136"):
  def replace(match):
    name = match.group(1)
    param = params.get(name)
    if param is None:
      return match.group(0)
    return render_param(param, style, group, level)
  return convert_text(re.sub(r"&(Param\d+)&", replace, text or ""))


def cell(text):
  return f"BGCOLOR(#EEF5FF):~&nobold{{{text}}};"


MONTHS = ("雪月", "旅月", "鳴月", "清月", "花月", "雨月", "雷月", "熱月", "谷月", "狩月", "霧月", "霜月")


def render_basic(data):
  basic = data["basic"]
  tags = {tag["type"]: tag["name"] for tag in basic["tags"]}
  profile = {item["title"]: item.get("updated_content") or item.get("content")
             for item in (data.get("profile") or {}).get("base_info") or []}
  rarity = {1: "★5", 2: "★4"}.get(basic.get("grade"), "")
  birthday = basic.get("birthday") or ""
  if "." in birthday:
    month, day = birthday.split(".", 1)
    birthday = f"{MONTHS[int(month) - 1]}{day}日（{month}月{day}日）"
  element = basic.get("element") or ""
  rows = [
    ("名前", basic["name"]),
    ("レアリティ", f"[[{rarity}]]" if rarity else ""),
    ("属性", f"&ref(img/{element}属性.png,zoom,nolink,24x0);{element}属性"),
    ("役割", tags.get(1, "")),
    ("性格", tags.get(2, "")),
    ("所属", tags.get(3, "")),
    ("生年月日", birthday),
    ("特技", profile.get("特技", "")),
    ("住所", profile.get("住所", "")),
    ("巡遊者歴", profile.get("巡遊者歴", "")),
    ("武器", profile.get("武器", "")),
    ("希望報酬", profile.get("希望報酬", "")),
    ("CV", basic.get("jp_cv") or ""),
  ]
  lines = ["*基本情報 [#Profile]", "|CENTER:480|CENTER:80|CENTER:170|c", "|>|>|~キャラ詳細|"]
  for index, (label, value) in enumerate(rows):
    image = f"&attachref({basic['name']}.webp,zoom,480x600);" if index == 0 else "~"
    lines.append(f"|{image}|~{label}|{cell(convert_text(value))}|")
  lines.append("")
  status = data.get("status") or []
  if status:
    first = min(status, key=lambda item: item["level"])
    last = max(status, key=lambda item: item["level"])
    lines += [
      "|>|>|>|>|>|~ステータス(Lv1/LvMAX)|",
      "|CENTER:100|LEFT:132|CENTER:100|LEFT:132|CENTER:100|LEFT:133|c",
      f"|~HP|{first['hp']}/{last['hp']}|~攻撃|{first['atk']}/{last['atk']}|~防御|{first['def']}/{last['def']}|",
      "",
    ]
  reason = ""
  for item in (data.get("profile") or {}).get("archive") or []:
    if item.get("title") == "巡遊者になった理由":
      reason = item.get("updated_content") or item.get("content") or ""
  lines += [
    "|CENTER:752|c",
    "|~入手方法|",
    f"|{cell('')}|",
    "|~フレーバーテキスト|",
    f"|{cell(convert_text(basic.get('description')))}|",
    "|~巡遊者になった理由|",
    f"|{cell(convert_text(reason))}|",
    "|~バージョン一覧|",
    "|-",
    "|>|~アップデート履歴|",
    "|CENTER:80|LEFT:661|c",
    "|||",
  ]
  return lines


def render_skills(data, style):
  lines = ["*スキル [#skill]"]
  for index, (slot, title, group, color, image_name) in enumerate(SKILL_SECTIONS, start=1):
    skill = data["skills"].get(slot)
    if not skill or skill.get("missing"):
      continue
    lines += ["", f"**{title} [#{group}]", ""]
    if style == "switch":
      lines.append(f"&switch(range,group={group},start=10){{1:13:1}};")
    image = f"BGCOLOR({ELEMENT_COLORS.get(data['basic'].get('element'), '')}):&ref(img/{data['basic']['id']}01_{image_name}.png,zoom,nolink,60x0);"
    name = f"BGCOLOR({color}):CENTER:~&color(#ffffff){{''{skill.get('name') or title}（スキル{index}）''}};"
    brief = fill_text(skill.get("brief"), skill["params"], style, group)
    brief_cell = f"BGCOLOR(#EEF5FF):CENTER:~&nobold{{{brief}}};"
    cooldown = skill.get("cooldown_sec")
    cooldown = f"{cooldown:g}秒" if cooldown else ""
    if slot == "normal":
      lines += ["|CENTER:70|CENTER:670|c", f"|{image}|{name}|",
                f"|~要約|{brief_cell}|", "|~Lv|~効果|"]
      prefix = ""
    elif slot == "ultimate":
      sp = skill.get("ultra_energy")
      sp = f"{sp:g}" if sp else ""
      lines += ["|CENTER:70|CENTER:70|CENTER:70|CENTER:70|CENTER:70|CENTER:350|c",
                f"|{image}|>|>|>|>|{name}|",
                f"|BGCOLOR(#eeeeee):~CD|{cooldown}|BGCOLOR(#eeeeee):~消費SP|{sp}|~要約|{brief_cell}|",
                "|~Lv|>|>|>|>|~効果|"]
      prefix = "|>|>|>|>"
    else:
      lines += ["|CENTER:70|CENTER:70|CENTER:70|CENTER:510|c",
                f"|{image}|>|>|{name}|",
                f"|BGCOLOR(#eeeeee):~CD|{cooldown}|~要約|{brief_cell}|",
                "|~Lv|>|>|~効果|"]
      prefix = "|>|>"
    if style == "switch":
      desc = fill_text(skill.get("desc"), skill["params"], style, group)
      lines.append(f"|~効果{prefix}|BGCOLOR(#EEF5FF):&nobold{{{desc}}};|")
    else:
      for level in range(1, 14):
        label = str(level) if level <= 10 else f"BGCOLOR(#ffffcc):10+{level - 10}"
        desc = fill_text(skill.get("desc"), skill["params"], style, group, level)
        lines.append(f"|{label}{prefix}|BGCOLOR(#EEF5FF):&nobold{{{desc}}};|")
  return lines


ADVANCE_IMAGES = {
  2007: ("怪奇ノ霊_帽子.gif", "怪奇ノ霊"),
  2009: ("癒悦ノ光_灯.gif", "癒悦ノ光"),
  2008: ("空壺ノ王_恵み.gif", "空壺ノ王"),
}
SKILL_IMAGES = {
  3200: ("音楽カセット.gif", "音楽カセット"),
  3201: ("弾幕カセット.gif", "弾幕カセット"),
  3202: ("格闘カセット.gif", "格闘カセット"),
}
BOSS_IMAGES = {
  20013: "罪なる紅花", 21013: "罪花の精魂",
  20003: "森の精霊の牙", 21003: "森霊の精魂",
  20023: "巨神兵のコア", 21023: "巨神兵の精魂",
  20043: "激怒美人", 21043: "風流の精魂",
  20053: "翠煌羽の髪飾り", 21053: "翠刃の精魂",
  20063: "蒼海の宝木", 21063: "蒼海の精魂",
}


def material_ids(records):
  ids = []
  for record in records:
    for material in record["materials"]:
      if material["id"] not in ids:
        ids.append(material["id"])
  return ids


def find_image(ids, images, suffix=""):
  for material_id in ids:
    key = material_id // 10
    if key in images:
      filename, name = images[key]
      return f"&ref(img/{filename},zoom,nolink,60x60,{name}{suffix});", name
  return "", ""


def material_table(title, records, label, columns):
  # columnsは(見出し画像, 見出し名, 素材ID)の並び。素材IDがNoneならドーラ
  lines = [f"#accordion({title},**,close){{{{"]
  lines.append("|" + "|".join([">"] * len(columns) + ["CENTER:60"]) + "|c")
  header = "|".join(f"~{image}" for image, _, _ in columns)
  lines.append(f"|BGCOLOR(#f9f9f7):~&color(#264379){{{label}}};|{header}|h")
  names = "|".join(f"~{name}" for _, name, _ in columns)
  lines.append(f"|~|{names}|h")
  totals = [0] * len(columns)
  for record in records:
    if "from_level" in record and record["from_level"] == record["to_level"]:
      continue
    if not record["materials"] and not record.get("gold"):
      continue
    # 現状の上限を超える分は出さない。昇格はランク8まで、スキルはレベル10まで
    if record.get("level", 0) > 8 or record.get("to_level", 0) > 10:
      continue
    quantities = {material["id"]: material["qty"] or 0 for material in record["materials"]}
    if "level" in record:
      row_label = f"{record['level'] - 1}→{record['level']}"
    else:
      row_label = f"{record['from_level']}→{record['to_level']}"
    cells = []
    for index, (_, _, material_id) in enumerate(columns):
      qty = record.get("gold") or 0 if material_id is None else quantities.get(material_id, 0)
      totals[index] += qty
      cells.append(str(qty) if qty else "")
    lines.append(f"|BGCOLOR(#f9f9f7):~&color(#264379){{{row_label}}};|" + "|".join(cells) + "|")
  lines.append("|BGCOLOR(#f9f9f7):~&color(#264379){合計};|" + "|".join(str(total) for total in totals) + "|")
  lines.append("}}")
  return lines


def render_materials(data):
  advance = data.get("advance") or []
  skill_upgrade = data.get("skill_upgrade") or []
  advance_ids = material_ids(advance)
  skill_ids = material_ids(skill_upgrade)
  advance_image, advance_name = find_image(advance_ids, ADVANCE_IMAGES, "_巡遊者素材")
  skill_image, skill_name = find_image(skill_ids, SKILL_IMAGES)
  boss_id = next((material_id for material_id in skill_ids if material_id in BOSS_IMAGES), None)
  boss_name = BOSS_IMAGES.get(boss_id, "")
  boss_image = f"&ref(img/item_{boss_id}.png,zoom,nolink,60x60,{boss_name});" if boss_id else ""
  lines = [
    "*育成素材 [#material]", "",
    "|CENTER:100|CENTER:100|CENTER:100|c",
    "|~昇格素材|~スキル素材|~首領素材|h",
    f"|{advance_image}|{skill_image}|{boss_image}|",
    f"|{cell(advance_name)}|{cell(skill_name)}|{cell(boss_name)}|",
    "",
  ]
  advance_base = next((material_id // 10 * 10 for material_id in advance_ids if material_id // 10 in ADVANCE_IMAGES), 0)
  lines += material_table("昇格に必要な素材数", advance, "ランク", [
    ("&ref(img/item_82001.png,zoom,nolink,48x48,新米巡遊者昇格箱);", "初級素材", advance_base + 1),
    ("&ref(img/item_82002.png,zoom,nolink,48x48,厳選巡遊者昇格箱);", "中級素材", advance_base + 2),
    ("&ref(img/item_82003.png,zoom,nolink,48x48,豪華巡遊者昇格箱);", "上級素材", advance_base + 3),
    ("&ref(img/item_1.png,zoom,nolink,48x48,ドーラ);", "ドーラ", None),
  ])
  lines.append("")
  skill_base = next((material_id // 10 * 10 for material_id in skill_ids if material_id // 10 in SKILL_IMAGES), 0)
  lines += material_table("スキルアップに必要な素材数", skill_upgrade, "レベル", [
    ("&ref(img/item_82007.png,zoom,nolink,48x48,新米スキルカセット箱);", "初級素材", skill_base + 1),
    ("&ref(img/item_82008.png,zoom,nolink,48x48,厳選スキルカセット箱);", "中級素材", skill_base + 2),
    ("&ref(img/item_82009.png,zoom,nolink,48x48,豪華スキルカセット箱);", "上級素材", skill_base + 3),
    ("&ref(img/btn_icon_system_WeekBoss.png,zoom,nolink,60x60,週ボスアイコン);", "首領素材", boss_id),
    ("&ref(img/item_32000.png,zoom,nolink,48x48,テクニックの駒);", "テクニックの駒", 32000),
    ("&ref(img/item_1.png,zoom,nolink,48x48,ドーラ);", "ドーラ", None),
  ])
  return lines


def potential_rows(items, style, group, color):
  lines = []
  for item in items:
    if item.get("missing"):
      continue
    build = item.get("build")
    label = f"特化構築{build}" if build in (1, 2) else "汎用素質"
    # 虹素質はItemのRarity=1、コア素質はピンク
    if item.get("branch_type") in (1, 2):
      bg = "#ff49c3"
    elif item.get("rarity") == 1:
      bg = "#8057ff"
    else:
      bg = "#de8a0b"
    desc = fill_text(item.get("desc"), item["params"], style, group, color=color)
    lines.append(f"|BGCOLOR({bg}):~&nobold{{&color(#ffffff){{{label}}};}};|{cell(item.get('name') or '')}|{cell(desc)}|")
  return lines


def render_potentials(data, style):
  lines = ["*素質 [#potential]"]
  potentials = data["potentials"]
  for title, core_slot, sub_slot, group, skill_group in (
    ("主力", "master_core", "master_sub", "potential_atk", "skill2"),
    ("支援", "assist_core", "assist_sub", "potential_sup", "skill3"),
  ):
    lines += ["", f"**{title} [#{group}]", "|CENTER:80|CENTER:100|LEFT:500|c",
              "|>|>|BGCOLOR(#264379):CENTER:~&color(#f9f8fa){''コア素質''};|"]
    lines += potential_rows(potentials.get(core_slot, []), style, skill_group, "#0cbcc3")
    if style == "switch":
      lines.append(f"&switch(range,group={group},start=6){{1:9:1}};")
    lines += ["|CENTER:80|CENTER:100|LEFT:500|c",
              "|>|>|BGCOLOR(#dde5ef):CENTER:~&color(#2b477b){''サブ素質 (Lv1/Lv6)''};|"]
    own = [(0, item) for item in potentials.get(sub_slot, [])]
    common = [(1, item) for item in potentials.get("common_sub", [])]
    subs = [item for _, item in sorted(
      own + common,
      key=lambda pair: (pair[1].get("build") or 9, pair[0], pair[1].get("rarity") or 9, pair[1].get("corner") or 9),
    )]
    lines += potential_rows(subs, style, group, "#f98136")
  return lines


def render_talent(data, style):
  lines = ["*心相 [#talent]", "|CENTER:40|CENTER:100|LEFT:530|c", "|~ランク|~名称|CENTER:~効果|h"]
  numerals = ("I", "II", "III", "IV", "V")
  for item in data.get("talent") or []:
    if item.get("type") != 1:
      continue
    desc = fill_text(item.get("desc"), item["params"], style, "talent", color="#0cbcc3")
    stage = numerals[item["stage"] - 1] if 1 <= item["stage"] <= 5 else item["stage"]
    lines.append(f"|{stage}|{cell(item.get('title') or '')}|{cell(desc)}|")
  return lines


def render_plot(data):
  lines = ["*巡遊者ストーリー [#trekker_story]", "#region(クリックで巡遊者ストーリーを開く)",
           "|CENTER:100|CENTER:50|LEFT:|c", "|~タイトル|~話|CENTER:~あらすじ|h"]
  for index, item in enumerate(data.get("plot") or [], start=1):
    title = item.get("name") or "" if index == 1 else "~"
    lines.append(f"|{title}|第{index}話|{cell(convert_text(item.get('summary')))}|")
  lines.append("#endregion")
  return lines


def render_profile(data):
  profile = data.get("profile") or {}
  lines = ["*プロフィール [#profile]", "#region(SIZE(20){COLOR(RED){''ネタバレの危険性あり！''}})",
           "|LEFT:90|LEFT:454|c", "|>|CENTER:SIZE(14):~基本情報|"]
  for item in profile.get("base_info") or []:
    content = item.get("updated_content") or item.get("content")
    lines.append(f"|~{item.get('title') or ''}|{cell(convert_text(content))}|")
  lines.append("")
  lines.append("|LEFT:555|c")
  for item in profile.get("archive") or []:
    if item.get("type") == 1:
      continue
    lines.append(f"|CENTER:SIZE(14):~{item.get('title') or ''}|")
    content = item.get("updated_content") or item.get("content")
    lines.append(f"|{cell(convert_text(content))}|")
  lines.append("#endregion")
  return lines


def render_voice(data):
  lines = ["*ボイス [#voice]", "#region(クリックでボイス一覧を開く)", "|CENTER:150|LEFT:|c"]
  for voice_type, title in ((1, "日常ボイス"), (2, "戦闘ボイス")):
    lines.append(f"|>|CENTER:~{title}|")
    for item in data.get("voice") or []:
      if item.get("type") != voice_type:
        continue
      text = "&br;".join(item.get("lines") or []).replace("==RT==", "")
      lines.append(f"|{cell(item.get('title') or '')}|{cell(convert_text(text))}|")
  lines.append("#endregion")
  return lines


def render_character(data, style="legacy"):
  sections = [
    render_basic(data),
    render_skills(data, style),
    render_materials(data),
    render_potentials(data, style),
    render_talent(data, style),
    render_plot(data),
    render_profile(data),
    render_voice(data),
  ]
  return "\n\n".join("\n".join(section) for section in sections) + "\n"


def export(output_dir, style="legacy", character_id=None):
  # 集約JSONから巡遊者ページを出力する
  source_dir = os.path.join(output_dir, "character")
  out_dir = os.path.join(output_dir, "wiki", "character")
  os.makedirs(out_dir, exist_ok=True)
  count = 0
  for filename in sorted(os.listdir(source_dir)):
    if not filename.endswith(".json"):
      continue
    if character_id is not None and filename != f"{character_id}.json":
      continue
    with open(os.path.join(source_dir, filename), encoding="utf-8") as f:
      data = json.load(f)
    name = data["basic"]["name"] or filename[:-5]
    path = os.path.join(out_dir, f"{name}.txt")
    with open(path, "w", encoding="utf-8") as f:
      f.write(render_character(data, style))
    count += 1
  print(f"wiki-character({style}): {count}件を{out_dir}に出力")
