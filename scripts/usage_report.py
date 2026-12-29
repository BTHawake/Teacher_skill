"""Aggregate one anonymized trial. Counters are deltas, never cumulative snapshots."""
import argparse
import json
import math
from pathlib import Path

FIELDS = ('model_calls','tool_calls','retries','uncached_input_tokens','cache_read_tokens',
          'cache_write_tokens','output_tokens','elapsed_ms','cost')
STAGES = ('intake','prepare','author','publish','grade','followup','other')


def summarize(rows):
    groups, seen = {}, set()
    if not rows:
        raise ValueError('没有计量记录')
    currency = None
    for row in rows:
        if not isinstance(row,dict) or row.get('stage') not in STAGES:
            raise ValueError('需要有效的 stage')
        if set(row)-set(FIELDS)-{'event_id','stage','currency'}:
            raise ValueError('存在未约定字段，请先转换为脱敏的增量记录')
        key = row.get('event_id')
        if not isinstance(key,str) or not key.strip() or key in seen:
            raise ValueError('每行须有唯一 event_id')
        seen.add(key)
        for field in FIELDS:
            v = row.get(field)
            if v is None:
                continue
            valid = type(v) is int or (field in ('cost','elapsed_ms') and type(v) is float and math.isfinite(v))
            if not valid or v < 0:
                raise ValueError('无效增量 '+field)
        if row.get('cost') is not None:
            code = row.get('currency')
            if not isinstance(code,str) or not code.strip() or (currency and currency!=code):
                raise ValueError('有金额时须使用统一币种或计费单位')
            currency = code
        groups.setdefault(row['stage'],[]).append(row)

    def totals(group):
        result = {'events':len(group)}
        for field in FIELDS:
            values = [r.get(field) for r in group]
            result[field] = None if None in values else sum(values)
        # Cache writes may overlap fresh input. Report them separately.
        counts = [result[f] for f in ('uncached_input_tokens','cache_read_tokens','output_tokens')]
        result['total_tokens'] = None if None in counts else sum(counts)
        return result

    return dict(currency=currency, totals=totals(rows), stages={k:totals(g) for k,g in groups.items()})


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('file',type=Path)
    args = parser.parse_args()
    try:
        rows = [json.loads(line) for line in args.file.read_text(encoding='utf-8-sig').splitlines() if line.strip()]
        print(json.dumps(summarize(rows),ensure_ascii=False,indent=2))
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
