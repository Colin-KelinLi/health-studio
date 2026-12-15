# Health Studio

A local browser app that scores your health metrics and reports the
sub-health risk. 本地运行的健康自查工具：输入身体指标，得到评分和亚健康风险。

> Health Studio is a wellness self-check. It is not a medical diagnosis and
> does not replace a doctor. No person with medical training has reviewed the
> score curves.

## Run

```bash
uv sync
uv run health-studio
```

Open <http://127.0.0.1:8010/>. Enter the metrics and select **开始评估**
(**Assess**). The button at the top right changes the language.

| Flag | Default | Description |
| --- | --- | --- |
| `--host` | `127.0.0.1` | Bind address. The server has no login: keep the default unless you trust the network. |
| `--port` | `8010` | TCP port. |
| `--history-path` | `~/.local/share/health-studio/history.jsonl` | File that holds the entered metrics. |

## What it does

1. You enter 16 metrics. Waist, blood pressure, resting heart rate and
   fasting glucose are optional.
2. The app scores 14 indicators from 0 to 100 in 7 dimensions: body
   composition, cardiovascular, metabolic, sleep, activity, stress and
   energy, lifestyle.
3. The overall score is the weighted mean of the dimensions.
4. The result is one of four levels:

| Level | Rule |
| --- | --- |
| Healthy 健康 | Overall 85 or more, and each dimension 70 or more |
| Mild sub-health risk 轻度亚健康风险 | Overall 70 or more, and each dimension 50 or more |
| Sub-health 亚健康 | All other cases |
| See a doctor 建议就医 | A value is past a clinical limit, for example blood pressure 140/90 or more |

The thresholds and their sources are in
[.claude/rules/health-scoring.md](.claude/rules/health-scoring.md).

## Your records

The app adds each set of metrics to the history file on this computer. It
sends nothing to another service. Delete the history file to delete your
records.

## Develop

```bash
uv run pytest
uv run ruff check .
uv run ruff format .
```

Agent and contributor rules: [AGENTS.md](AGENTS.md).
