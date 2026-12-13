# fair-duty-roster

**公平轮值排班生成器** — 一个零依赖的 Python 小工具，解决“固定人员每月休几天、其余人轮流顶岗”这类真实排班问题。

A zero-dependency Python tool that generates a fair duty roster: one fixed
staff member takes a few days off each month, and a small team covers those
days in rotation.

## Why / 为什么做这个

排班表最容易吵起来的地方，是“凭什么这个月又是他”。这个工具把规则写死在代码里，让结果可复现、可核对：

- **轮值全年连续**：轮值顺序跨月延续，不按月重置，不会因为月份天数不同悄悄偏向某个人；全年每人次数最多相差 1 次。
- **专项值班不占轮次**：节假日由指定人员值班的，单独记录，不消耗常规轮值顺序。
- **临时不可用不丢位置**：某人某天来不了，顺延下一位；他本人在队列中的位置保留，不会因此少轮或多轮。
- **调休优先周末**：按每月配额选顶岗日期时优先周六、周日，并在月内分散，不扎堆。
- **结果确定**：同一份配置永远生成同一张表，方便领导审阅、存档和 diff。

## Install / 安装

Requires Python 3.10+. No third-party dependencies.

```bash
git clone https://github.com/hezhiqian6666-glitch/fair-duty-roster.git
cd fair-duty-roster
pip install .
```

Or run it straight from the source tree without installing:

```bash
PYTHONPATH=src python -m fair_duty_roster --config examples/roster.json
```

## Usage / 用法

Write a JSON config (see [`examples/roster.json`](examples/roster.json)):

```json
{
  "staff": ["Alice", "Bob", "Carol", "Dave", "Erin"],
  "start": "2027-01-01",
  "end": "2027-12-31",
  "monthly_quota": 4,
  "prefer_weekends": true,
  "special_duty": {
    "2027-02-06": "Frank",
    "2027-02-07": "Frank",
    "2027-02-08": "Frank"
  },
  "unavailable": {
    "Carol": ["2027-03-10"]
  }
}
```

Then generate the roster:

```bash
# CSV to stdout, with per-person totals on stderr
fair-duty-roster --config examples/roster.json --summary

# Markdown table for a report or wiki page
fair-duty-roster --config examples/roster.json --format markdown --out roster.md

# iCalendar file the team can import into their phones
fair-duty-roster --config examples/roster.json --format ics --out roster.ics
```

### Config fields / 配置说明

| Field | Meaning |
| --- | --- |
| `staff` | Rotation order. The rotation is continuous across the whole period. |
| `start` / `end` | Roster period, inclusive (`YYYY-MM-DD`). |
| `monthly_quota` | Cover days to pick per month. |
| `cover_dates` | Explicit list of cover dates; overrides `monthly_quota` when set. |
| `prefer_weekends` | Pick Saturdays/Sundays first when using the quota (default `true`). |
| `special_duty` | `date -> person` overrides (e.g. holiday duty). Recorded, but does not consume a rotation turn. |
| `unavailable` | `person -> [dates]` they cannot take; the rotation skips them that day without losing their place. |
| `rotation_start` | Index into `staff` where the rotation begins (default `0`). |

## Use as a library / 作为库使用

```python
from fair_duty_roster import build_roster, load_config, summarize

config = load_config("examples/roster.json")
roster = build_roster(config)
for assignment in roster:
    print(assignment.day, assignment.person, assignment.kind)
print(summarize(roster, config.staff))
```

## Tests / 测试

```bash
PYTHONPATH=src python -m unittest discover -s tests -v
```

## License

[MIT](LICENSE) © 2026 ZhiQian He
