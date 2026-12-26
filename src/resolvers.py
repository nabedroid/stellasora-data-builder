import re


class Resolver:
  # テキスト・Param・Enumの解決をまとめる。テーブルはloader経由で1回だけ読む
  def __init__(self, loader):
    self.loader = loader
    self._enum_index = None

  def text(self, table_name, key):
    if not isinstance(key, str):
      return None
    return self.loader.language_table(table_name).get(key)

  def enum_name(self, enum_name, value):
    if self._enum_index is None:
      self._enum_index = {}
      for record in self.loader.bin_table("EnumDesc").values():
        if "Value" in record:
          self._enum_index[(record.get("EnumName"), record["Value"])] = record.get("Key")
    key = self._enum_index.get((enum_name, value))
    if key is None:
      return None
    ui = self.loader.bin_table("UIText").get(key)
    if ui is None:
      return None
    return self.text("UIText", ui.get("Text"))

  def _raw_value(self, parts, level):
    # Param文字列から参照先の生の値を引く
    if parts[0] == "HitDamage":
      record = self.loader.bin_table("HitDamage")[str(int(parts[2]))]
      return record["SkillPercentAmend"][level - 1]
    table_name, level_kind, ref_id, field = parts[0], parts[1], int(parts[2]), parts[3]
    if level_kind == "LevelUp":
      name = table_name if table_name.endswith("Value") else f"{table_name}Value"
      table = self.loader.bin_table(name)
      for offset in (level * 10, (level - 1) * 10):
        record = table.get(str(ref_id + offset))
        if record is not None and field in record:
          return record[field]
      raise KeyError(str(ref_id + level * 10))
    return self.loader.bin_table(table_name)[str(ref_id)][field]

  def _format(self, parts, raw):
    # 書式指定に従って表示文字列にする
    if parts[0] == "HitDamage":
      return f"{raw / 10000:g}%"
    fmt = parts[4] if len(parts) > 4 else None
    if fmt == "Enum":
      return self.enum_name(parts[5], raw) or str(raw)
    if fmt == "Text":
      # ローカライズキーが入っている。テーブル名はキーの先頭から取る
      return self.text(str(raw).split(".")[0], raw) or str(raw)
    value = float(raw)
    if fmt == "HdPct":
      return f"{value * 100:g}%"
    if fmt == "Pct":
      return f"{value:g}%"
    if fmt == "10K":
      return f"{value / 10000:g}"
    if fmt == "10KHdPct":
      return f"{value / 100:g}%"
    if fmt == "10KPct":
      return f"{value / 10000:g}%"
    if fmt == "10KHd":
      return f"{value / 100:g}"
    if fmt == "Hd":
      return f"{value * 100:g}"
    return f"{value:g}"

  def param_display(self, value):
    # 可変Paramは最低値〜最高値、固定Paramはそのまま返す
    parts = value.split(",")
    if parts[0] == "HitDamage":
      low = self._format(parts, self._raw_value(parts, 1))
      high = self._format(parts, self._raw_value(parts, 10))
      return low if low == high else f"{low}～{high}"
    if len(parts) > 1 and parts[1] == "LevelUp":
      low = self._format(parts, self._raw_value(parts, 1))
      try:
        high = self._format(parts, self._raw_value(parts, 6))
      except KeyError:
        return low
      return low if low == high else f"{low}～{high}"
    return self._format(parts, self._raw_value(parts, 1))

  def fill_params(self, record, texts):
    # 本文に現れるプレースホルダだけを解決して差し込む
    used = set()
    for text in texts:
      if text:
        used.update(re.findall(r"&(Param\d+)&", text))
    values = {}
    for field in sorted(used):
      if isinstance(record.get(field), str):
        values[field] = self.param_display(record[field])
    filled = []
    for text in texts:
      if text is None:
        filled.append(None)
        continue
      for field, display in values.items():
        text = text.replace(f"&{field}&", display)
      filled.append(text)
    return filled, values
