# にしさま (Oracle machine ver.alpha "24-sum")

毎時 00 分から 5 分間だけ、子どもの声に一言で答える神託機械の Web フロント。

## Usage (Windows)

1. Ollama を入れて `ollama pull gemma3:12b`
2. VOICEVOX を起動(`127.0.0.1:50021`)
3. アプリケーション起動

```sh
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --host 127.0.0.1 --port 8000
```

4. スマホから HTTPS で開けるようにする

```sh
tailscale serve --bg 8000
```

## 開発向け

- `NISHISAMA_DEV_ALWAYS_OPEN=1`
  - 時間制限の緩和
- `NISHISAMA_DEBUG=1`
  - コンソールにデバッグログを出す

e.g. Windows の PowerShell:
```
$env:NISHISAMA_DEV_ALWAYS_OPEN="1"
$env:NISHISAMA_DEBUG="1"
```

## 親用のログ

`NISHISAMA_ADMIN_TOKEN=合言葉` を付けて起動し、`/log?token=合言葉` を開く。

## テスト

```sh
pip install pytest
python -m pytest tests
```

## クレジット

音声合成 VOICEVOX:中国うさぎ
https://zunko.jp/con_ongen_kiyaku.html
