# Tera Term Cisco 複数機器コンフィグ取得マクロ v0.3

> 保守レビュー案（未リリース）。新規利用は高機能版 [cisco-teraterm-command-collector](https://github.com/oki710/cisco-teraterm-command-collector) の事前確認モードを推奨します。ログ命名など互換性が必要なときのみ旧版を検討し、Windows・実機検証前の本番利用は避けてください。

Cisco IOS / IOS-XE を対象に、複数機器へ順番に接続して複数の `show` コマンドを取得する簡易版マクロです。

## 主な仕様

- `hosts.txt` : 1行1ホスト
- `commands.txt` : 1行1コマンド
- 通常取得 : `logs\\YYYYMMDD_HHMM\\<host>_log.txt`
- 認証・特権EXEC到達が全方式で失敗 : `logs\\YYYYMMDD_HHMM\\<host>_NG.txt`
- TFTP redirect : Cisco機器からTFTPサーバーへ直接送信
- TFTP先ファイルの存在確認、0KB確認、自動リトライは行わない

## 初回セットアップ

Tera Term 5.x と Windows PowerShell 5.1 以降を前提とします。

最初に、利用するWindowsユーザーで次を実行します。

```powershell
powershell.exe -NoProfile -File .\setup-credentials.ps1
```

登録対象は次の3方式です。不要な方式はユーザー名を空欄にして無効化できます。

1. TACACS SSH : ユーザー名 / パスワード
2. 共通SSH : ユーザー名 / パスワード / enableパスワード
3. 共通Telnet : ユーザー名 / パスワード / enableパスワード

資格情報は次の場所へ保存します。

```text
%LOCALAPPDATA%\TeraTermCiscoMacros\credentials.v1.json
```

ファイル内のユーザー名・パスワード・enableパスワードは、Windows DPAPI を利用して現在のWindowsユーザーに紐づけて暗号化します。暗号化用の独自キーをリポジトリや同一フォルダへ保存しません。

**注意:** 複数人が同じWindowsログオンアカウントを共有している場合、DPAPIはその人同士を区別できません。共有端末でも、Windowsアカウント自体は個人ごとに分かれている運用を推奨します。

## 実行

通常はTTLを直接開かず、次を起動します。

```text
start-capture.cmd
```

`start-capture.ps1` がDPAPI保護された資格情報を復号し、当該プロセスの環境変数だけへ渡してから `capture.ttl` を起動します。TTLは `capture.ini` を指定した専用Tera Termを起動し、既存の接続済み／リンク済みセッションは再利用しません。終了時にランチャー側の環境変数を削除します。

## 認証フォールバック

各ホストで利用可能なSSH方式を順に各1回試します。Telnetは登録済みであっても既定無効で、承認された管理網での利用を今回の実行で明示選択した場合に限ります。

1. **TACACS SSH**
2. **共通SSH**
3. **共通Telnet**（明示選択時のみ）

TACACS SSH はログイン直後に特権EXEC `#` へ到達することを前提とします。認証自体が成功しても `>` の場合は、その方式では取得せず共通SSHへフォールバックします。

共通SSH / 共通Telnetで `>` の場合は `enable` を実行し、方式ごとに登録したenableパスワードで `#` への到達を確認します。

すべての方式で認証または特権EXEC到達に失敗した場合、そのホストではコマンドを送らず、次のようなファイルを作成します。

```text
<host>_NG.txt
```

NGファイルにはホスト、時刻、失敗した方式・段階だけを記録し、ユーザー名やパスワードは出力しません。

**Telnetは通信経路上で資格情報を暗号化しません。** 最終フォールバックとしてのみ使用し、利用ネットワークの運用方針に従ってください。

## 通常取得

実行ごとに次の形式でフォルダを作成します。

```text
logs\YYYYMMDD_HHMM\
```

同一分に再実行した場合は `_02`, `_03` を付与します。

成功した各機器のログ:

```text
<host>_log.txt
```

実行結果:

```text
capture_summary.txt
```

## TFTP redirect モード

Cisco IOS / IOS-XE 側で次の形式を実行します。

```text
show running-config | redirect tftp://<TFTP_SERVER>/<filename>
```

TFTPサーバーはTera Term実行PCとは別機器でも問題ありません。通信元はCisco機器です。

このマクロでは以下を行いません。

- TFTP先ファイルの存在確認
- 0KB確認
- 自動リトライ

マクロ側では、redirectコマンド送信、Ciscoプロンプト復帰確認、summaryへの記録までを担当します。受信確認はTFTPサーバー側で行ってください。

## 安全側の動作

- 認証方式はTACACS SSH → 共通SSH → 共通Telnet（明示選択時のみ）の順
- 特権EXEC `#` を確認できない方式では取得コマンドを送らない
- コマンド実行後に `#` が戻らない場合、その機器の後続コマンドを送らない
- 全認証方式失敗時は `<host>_NG.txt` を残して次ホストへ進む
- 資格情報はリポジトリ、取得ログ、summary、NGファイルへ書かない
- TFTPの0KB検知・自動再送は行わない

## 構成

- `capture.ttl` : 本体
- `capture.ini` : 自動ログ・履歴・パスワード保持等を抑止する専用Tera Term設定
- `setup-credentials.ps1` : DPAPI資格情報登録
- `start-capture.ps1` : 復号・起動ランチャー
- `start-capture.cmd` : ダブルクリック用ランチャー
- `hosts.txt` : 1行1ホスト
- `commands.txt` : 1行1コマンド
- `cursor_review_prompt.txt` : Cursor等で再レビューするためのプロンプト

## 未確認事項

以下はコード上の設計であり、利用環境での結合確認が必要です。

- 実機Cisco IOS / IOS-XEでの認証フォールバック
- 実際のAAA / enable設定差異
- Windows上のPowerShell構文とDPAPI暗号化・復号の往復はGitHub Actionsで確認済み。Tera Termを含む結合動作は未確認
- 初回SSHホスト鍵確認やTTSSHダイアログの挙動
- 利用中TFTPサーバーでの転送

本番利用前に、検証機1台・`show version` 等の読み取り専用コマンドから確認してください。


## 安全性改善レビュー案（2026-12-30）

- 接続前に入力の全件を検査し、メモリに固定してから処理します。途中で入力ファイルを書き換えても今回実行するコマンドには反映しません。
- ホストは1～80バイトのDNS名・IPv4相当表記（対応文字は英数字・ドット・アンダーバー・ハイフン）に限定。予約名、末尾ドット、同じ表記の大文字小文字違い、上限1000件超を拒否します。名前解決や別表記での同一機器検出は行いません。
- コマンドは完全な show から始まる1行240バイト以内、最大256件。制御文字、?、出力を書き込むパイプ（redirect/append/tee、省略形を含む）を拒否します。機器側alias・権限・コマンド実装までは判定できません。
- 資格情報を読み込んだらMACRO自身の環境変数を空文字で上書きし、その後に専用端末を起動します。ランチャーやメモリ中のコピーまで消去する保証ではありません。SSH引数付きconnectの直前にDDEリンク・未接続を再検査します。リンク切断の競合やWindows実際の環境継承は未検証です。
- TFTPのCLI完了を受信済みとは扱わず、TFTP_CLI_DONE_UNVERIFIED とします。受信側のファイルと突合が必要です。
- hosts.txt と commands.txt はこの公開リポジトリではサンプルとして既に追跡されています。実運用ファイルを編集したコピーはGit管理外の承認済みフォルダで使い、コミットしないでください。収集ログには機器の機密情報が含まれることがあります。
- この簡易版には高機能版のような全ホスト通算認証失敗上限、保存計画、厳格なエコー／学習済みプロンプト、受信状態・結果の構造化照合は揃っていません。今回の改修で同等になるわけではありません。認証ロック・通信品質の確認ができる高機能版への移行を推奨。
- 静的検査と限定モデルの結果は tests/test_capture_safety.py を参照。実際のWindows／Tera Term／Cisco／TFTPは未検証。

参照：[TTLの式](https://teratermproject.github.io/manual/5/en/macro/syntax/expressions.html)、[setenv](https://teratermproject.github.io/manual/5/en/macro/command/setenv.html)、[connect](https://teratermproject.github.io/manual/5/en/macro/command/connect.html)、[listbox](https://teratermproject.github.io/manual/5/en/macro/command/listbox.html)、[TTSSHのパスワード引数](https://teratermproject.github.io/manual/5/en/commandline/ttssh.html)。
