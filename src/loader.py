import os

import orjson


class DataLoader:
  # 入力JSONの読み込みと索引作成を担当する。整形や出力はしない
  def __init__(self, input_dir):
    self.input_dir = input_dir
    self._cache = {}
    self._index_cache = {}

  def load_table(self, name, source="bin"):
    # sourceはbinかlanguageかbubble。同名ファイルがあるため場所と名前の組でキャッシュする
    cache_key = (source, name)
    if cache_key not in self._cache:
      if source == "bin":
        path = os.path.join(self.input_dir, "bin", f"{name}.json")
      elif source == "language":
        path = os.path.join(self.input_dir, "language", "ja_JP", f"{name}.json")
      elif source == "bubble":
        path = os.path.join(self.input_dir, "bubble", "_jp", f"{name}.json")
      else:
        raise ValueError(f"不明なsourceです: {source}")
      if not os.path.isfile(path):
        raise FileNotFoundError(f"入力ファイルがありません: {path}")
      with open(path, "rb") as f:
        self._cache[cache_key] = orjson.loads(f.read())
    return self._cache[cache_key]

  def bin_table(self, name):
    return self.load_table(name, source="bin")

  def language_table(self, name):
    return self.load_table(name, source="language")

  def bubble_table(self, name):
    return self.load_table(name, source="bubble")

  def bin_index(self, name, key="Id"):
    # 主キーで引ける辞書を作る。レコード自体はコピーしない
    cache_key = (name, key)
    if cache_key not in self._index_cache:
      table = self.bin_table(name)
      records = table.values() if isinstance(table, dict) else table
      index = {}
      for record in records:
        record_key = record[key]
        if record_key in index:
          raise ValueError(f"{name}で主キーが重複しています: {key}={record_key}")
        index[record_key] = record
      self._index_cache[cache_key] = index
    return self._index_cache[cache_key]

  def text(self, table_name, key):
    # language側のテキストキーを実テキストに解決する
    table = self.language_table(table_name)
    if key not in table:
      raise KeyError(f"テキストキーがありません: {table_name} / {key}")
    return table[key]
