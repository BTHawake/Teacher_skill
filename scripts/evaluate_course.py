"""Summarize anonymized trials without guessing missing measurements."""
from __future__ import annotations
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from statistics import median
from math import ceil

MEASURES = ('model_calls','open_ms','feedback_ms','tool_calls','internal_retries','input_tokens','output_tokens',
            'cache_read_tokens','cache_write_tokens','image_units','tool_result_chars','cost')
RUBRIC = ('accuracy','causality','feedback','boundaries','transfer')


def summarize(rows):
    groups = defaultdict(list)
    for row in rows:
        key = (row['case'],row['variant'],row['start'],row['temperature'])
        groups[key].append(row)
    result = []
    for (case,version,start,temp), trials in groups.items():
        stats = dict(case=case,variant=version,start=start,temperature=temp,n=len(trials))
        for field in ('first_transfer','next_day','day_7','reteach_transfer'):
            counts = Counter(t.get(field) or 'unknown' for t in trials)
            if set(counts)-{'pass','fail','assisted','missing','unknown'}:
                raise ValueError('无效迁移结果')
            stats[field] = dict(counts,independent_pass=counts['pass'],valid=counts['pass']+counts['fail'])
        reviews = []
        for trial in trials:
            if trial.get('rubric') is None:
                continue
            vals = [trial['rubric'][k] for k in RUBRIC]
            if any(type(x) is not int or x not in range(3) for x in vals):
                raise ValueError('评分必须在 0–2 之间')
            reviews.append(dict(score=sum(vals), accepted=sum(vals)>=8 and trial.get('critical_error') is False))
        stats['quality'] = reviews
        for field in MEASURES:
            values = [t[field] for t in trials if t.get(field) is not None]
            if any(type(v) not in (int,float) or v<0 for v in values):
                raise ValueError('无效计量 ' + field)
            stats[field] = (values or None) if len(values)<20 else dict(
                n=len(values), median=median(values), p95=sorted(values)[ceil(len(values)*0.95)-1])
        result.append(stats)
    return result


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('input',type=Path)
    args=parser.parse_args()
    print(json.dumps(summarize(json.loads(args.input.read_text(encoding='utf-8-sig'))),indent=2,ensure_ascii=False))
