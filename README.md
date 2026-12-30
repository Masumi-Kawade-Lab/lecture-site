# 授業サイト

授業ページ（https://masumi-kawade-lab.github.io/lecture-site/ ）の元です。編集はこのリポジトリだけで行います。作業の前に pull し、終わったら commit と push をします。

- `pages/` 各ページの本文、`assets/` 見た目と動き
- `python build.py` で `_site/` に出力（授業一覧の表は公開中のスプレッドシートから読み取る）
- `python check.py 旧ページのフォルダ` で、旧ページの文とリンクが残っているかを確認
- `_site/` には Zoom などのリンクが入るため、リポジトリに入れない
- 公開は GitHub Actions（`.github/workflows/pages.yml`）。push したときと、1時間おきに動く
