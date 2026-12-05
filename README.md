# にしさま (Oracle machine ver.alpha "24-sum")

毎時 00 分から 5 分間だけ、子どもの声に一言で答える神託機械の Web フロント。

## Windows での動かし方

1. Ollama を入れて `ollama pull gemma3:12b`
2. VOICEVOX を起動しておく(ENGINE が `127.0.0.1:50021` で待つ)
3. 依存を入れて起動する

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

## 開発中に時間外で試す

`NISHISAMA_DEV_ALWAYS_OPEN=1` を付けて起動すると、毎分ひらく。本番では付けない。

## デバッグログ

`NISHISAMA_DEBUG=1` を付けて起動すると、faster-whisper / LLM(Ollama)/ VOICEVOX それぞれの所要時間・入出力をコンソール(stderr)に出す。子どもの発話と答えの文字も出るので、本番では付けない。

```sh
NISHISAMA_DEBUG=1 uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Windows の PowerShell なら `$env:NISHISAMA_DEBUG="1"` を先に実行する。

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
