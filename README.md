# stellasora-data-builder

Hiro420/StellaSoraData の JP データを読み取り、整理して出力するプロジェクト。
入力データは兄弟フォルダに置き、Docker へ読み取り専用でマウントする。

```text
F:\work\
  StellaSoraData\          # Hiro420のclone（JPのみsparse-checkout）
  stellasora-data-builder\ # このプロジェクト
```

## プロジェクトの取得

```powershell
cd F:\work
git clone https://github.com/nabedroid/stellasora-data-builder.git
```

## 入力データの取得

JP フォルダだけを浅く clone する。

```powershell
cd F:\work
git clone --depth 1 --filter=blob:none --sparse https://github.com/Hiro420/StellaSoraData.git
cd StellaSoraData
git sparse-checkout set JP
```

## 入力データの更新

StellaSoraData 側で pull するだけ。プロジェクト側の変更は不要。

```powershell
cd F:\work\StellaSoraData
git pull --depth=1 --ff-only
```

## ビルド

初回と requirements.txt を変えたときだけ実行する。src/ はマウントしているので、コードの編集だけなら再ビルドは不要。

```powershell
cd F:\work\stellasora-data-builder
docker compose build
```

## 実行

入力配下の JSON を列挙し、output/manifest.json に件数・合計サイズ・一覧を出す。
まずこれでマウントが正しく通っているか確認できる。

```powershell
docker compose run --rm app
```

## 構成

- `compose.yaml` — 入力（読み取り専用）・出力・src のマウント定義
- `Dockerfile` — Python 3.12 + orjson
- `src/main.py` — 入力スキャンと manifest 出力。`load_json` / `build_index` は今後の整形処理用
- `output/` — 生成物。Git 管理しない
