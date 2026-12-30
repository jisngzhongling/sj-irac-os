"""Summarize verified original-applicant records only. No inference of intent."""
import json
import sys
from collections import Counter, defaultdict
from datetime import date

def day(value):
    return isinstance(value, str) and date.fromisoformat(value).isoformat() == value

def clean(value):
    return value.strip() if isinstance(value, str) and value.strip() not in (
        '未知', '不详', '待核', '待确认', '未核实', '待补', '-') else ''

def summarize(data):
    target = data['target_date']
    scope = clean(data['scope'])
    if not day(target) or not scope or not isinstance(data['records'], list):
        raise ValueError('须核实争议申请日、样本范围和逐件记录')
    by_number = defaultdict(list)
    pending = []
    for i, r in enumerate(data['records'], 1):
        try:
            key = clean(r['number']).upper()
            who = clean(r['subject_id'])
            src = clean(r['source'])
            raw = r['classes']
            if not key or not who or not src or r['verified'] is not True or not day(r['date']):
                raise ValueError()
            if not isinstance(raw, list) or not raw:
                raise ValueError()
            cats = set()
            for v in raw:
                t = str(v).strip()
                if not t.isdecimal() or not 1 <= int(t) <= 45:
                    raise ValueError()
                cats.add('%02d' % int(t))
            by_number[key].append((who, r['date'], cats, src, i))
        except (KeyError, ValueError, TypeError):
            pending.append({'行号':[i], '原因':'核申请号、主体、日期、类别及原件'})
    owners = defaultdict(list)
    for key, rows in sorted(by_number.items()):
        if len({(w, d) for w,d,_,_,_ in rows}) != 1:
            pending.append({'申请号':key,'行号':[r[-1] for r in rows], '原因':'原申请人或日期冲突'})
            continue
        who, dt = rows[0][:2]
        owners[who].append({'申请号':key, '申请日':dt,
            '类别':sorted(set().union(*(r[2] for r in rows))),
            '依据':sorted({r[3] for r in rows})})
    result = {}
    for who, rows in sorted(owners.items()):
        rows.sort(key=lambda r:(r['申请日'],r['申请号']))
        dates = [r['申请日'] for r in rows]
        result[who] = {'已核去重申请号数':len(rows),
            '申请前':sum(d < target for d in dates), '同日':dates.count(target),
            '申请后':sum(d > target for d in dates),
            '月份':dict(Counter(d[:7] for d in dates)),
            '类别分布':dict(sorted(Counter(c for r in rows for c in r['类别']).items())),
            '逐件':rows}
    return {'范围':scope,'争议申请日':target,'按原申请人':result,'待核':pending,
            '说明':'仅统计已核样本。同日不推定先后，类别数不可加总为申请量。未检得不代表未申请，不推断恶意。'}

if __name__ == '__main__':
    print(json.dumps(summarize(json.load(sys.stdin)), ensure_ascii=False, indent=2))
