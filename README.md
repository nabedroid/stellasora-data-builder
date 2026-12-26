# stellasora-data-builder

Hiro420/StellaSoraData の JP データを読み取り、整理して出力するプロジェクト。
入力データは兄弟フォルダに置き、Docker へ読み取り専用でマウントする。

任意の作業フォルダ（ワークスペース）の直下に、2つのリポジトリを並べる。
操作は基本的にプロジェクトルート（stellasora-data-builder）を基準にする。

```text
workspace/
  StellaSoraData/          # Hiro420のclone（JPのみsparse-checkout）
  stellasora-data-builder/ # このプロジェクト
```

## プロジェクトの取得

初回だけワークスペースで実行し、その後はプロジェクトルートへ移動する。

```powershell
git clone https://github.com/nabedroid/stellasora-data-builder.git
cd stellasora-data-builder
```

## 入力データの取得

プロジェクトルートから、JP フォルダだけを浅く clone する。

```powershell
git clone --depth 1 --filter=blob:none --sparse https://github.com/Hiro420/StellaSoraData.git ../StellaSoraData
git -C ../StellaSoraData sparse-checkout set JP
```

## 入力データの更新

プロジェクトルートから pull するだけ。プロジェクト側の変更は不要。
初回 clone 時点より後の履歴が手元に積み上がっていくが、sparse-checkout と partial clone の設定は保持されるので、JP 以外が展開・ダウンロードされることはない。

```powershell
git -C ../StellaSoraData pull
```

## ビルド

プロジェクトルートで実行する。
初回と requirements.txt を変えたときだけ必要。src/ はマウントしているので、コードの編集だけなら再ビルドは不要。

```powershell
docker compose build
```

## 実行

プロジェクトルートで実行する。引数で出力カテゴリを指定する。

```powershell
# Achievementをoutput/achievement.jsonとoutput/achievement.csvに出力
docker compose run --rm app python src/main.py achievement

# achievement.jsonからWiki実績一覧をoutput/wiki/実績/{タブ名}.txtに出力
docker compose run --rm app python src/main.py wiki-achievement

# 全カテゴリを出力
docker compose run --rm app python src/main.py all
```

CharacterArchiveVoice の各レコードから、VoDirectory 経由で BubbleData のセリフを引けるか検証するスクリプトもある。ファイルには出力せず、画面にだけ出す。`--character-id` で1キャラ分に絞れる。

```powershell
docker compose run --rm app python src/check_voice.py --character-id 103
```

引数を省略した場合は、入力配下の JSON を列挙して output/manifest.json に件数・合計サイズ・一覧を出す。まずこれでマウントが正しく通っているか確認できる。

```powershell
docker compose run --rm app
```

## 構成

- `compose.yaml` — 入力（読み取り専用）・出力・src のマウント定義
- `Dockerfile` — Python 3.12 + orjson
- `src/main.py` — 入り口。サブコマンドで出力カテゴリを切り替える
- `src/loader.py` — 入力JSONの読み込み・キャッシュ・索引作成
- `src/exports/` — カテゴリ別の出力処理
- `src/wiki/` — 整形済みJSONからWiki向けテキストを作る処理
- `output/` — 生成物。Git 管理しない
- `docs/data-notes.md` — 集約JSONのキーと元項目の意味
