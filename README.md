# 📚 Discord 勉強時間記録Bot

ボイスチャンネル「勉強」での滞在時間を自動で計測・記録するDiscord Botです。

## ✨ 機能

- 🎯 **自動計測**: 「勉強」ボイスチャンネルに入室すると自動で計測開始
- 👋 **時間帯別挨拶**: 朝・昼・夜で異なる挨拶メッセージ
- 📊 **統計機能**: 月間・累計の勉強時間を記録
- 🏆 **ランキング**: サーバー内の勉強時間ランキング表示

## 🚀 セットアップ手順

### 1. Discord Bot を作成

1. [Discord Developer Portal](https://discord.com/developers/applications) にアクセス
2. 「New Application」をクリック
3. 「Bot」タブ → 「Add Bot」
4. 以下の設定を有効化:
   - **Presence Intent**: ON
   - **Server Members Intent**: ON
   - **Message Content Intent**: ON
5. 「Reset Token」でトークンを取得（⚠️ 他人に見せないこと！）

### 2. Bot をサーバーに招待

1. 「OAuth2」→「URL Generator」
2. Scopesで選択:
   - `bot`
   - `applications.commands`
3. Bot Permissionsで選択:
   - `Send Messages`
   - `Embed Links`
   - `Read Message History`
   - `View Channels`
4. 生成されたURLでBotを招待

### 3. サーバー側の準備

以下のチャンネルを作成してください：
- 🔊 ボイスチャンネル: `勉強`
- 💬 テキストチャンネル: `勉強記録`

### 4. Botを起動

#### ローカルで実行する場合

```bash
# リポジトリをクローン
git clone <your-repo-url>
cd study-bot

# 依存パッケージをインストール
pip install -r requirements.txt

# 環境変数を設定
cp .env.example .env
# .envを編集してDISCORD_TOKENを設定

# 起動
python bot.py
```

#### Railway（推奨・無料枠あり）でデプロイ

1. [Railway](https://railway.app/) にGitHubでログイン
2. 「New Project」→「Deploy from GitHub repo」
3. このリポジトリを選択
4. 「Variables」タブで環境変数を設定:
   - `DISCORD_TOKEN`: Botトークン
5. 自動でデプロイされます

## 📝 コマンド一覧

| コマンド | 説明 |
|---------|------|
| `/mystats` | 自分の勉強統計を表示 |
| `/ranking` | 勉強時間ランキングを表示 |
| `/help_study` | ヘルプを表示 |

## ⚙️ 環境変数

| 変数名 | 必須 | デフォルト | 説明 |
|--------|------|-----------|------|
| `DISCORD_TOKEN` | ✅ | - | Botトークン |
| `STUDY_CHANNEL_NAME` | - | `勉強` | 監視するVCの名前 |
| `RECORD_CHANNEL_NAME` | - | `勉強記録` | 記録を投稿するチャンネル |
| `DATABASE_PATH` | - | `study_records.db` | DBファイルのパス |

## 🕐 時間帯別メッセージ

### 入室時
### 退室時

## 🔧 トラブルシューティング

### Botが反応しない
- Botがオンラインか確認
- 「勉強」「勉強記録」チャンネルが存在するか確認
- Botに適切な権限があるか確認

### スラッシュコマンドが表示されない
- Botを一度キックして再招待
- 数分待つ（同期に時間がかかる場合あり）

## 📄 ライセンス

MIT License
