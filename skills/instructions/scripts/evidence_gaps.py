"""Check declared evidence coverage within a single issue. Never score merits."""
from collections import Counter
import json
import sys
from review_sources import media

def names(values):
    if not isinstance(values, list) or any(not isinstance(x, str) or not x.strip() for x in values):
        raise ValueError('请提供非空文字标识组成的数组')
    return list(dict.fromkeys(x.strip() for x in values))

def gaps(data):
    needs = names(data['needs'])
    rows = data['records']
    if not needs or not isinstance(rows, list) or not all(isinstance(x,dict) for x in rows):
        raise ValueError('请按单一争点提供待证事项及材料数组')
    ids = [str(r.get('id') or '').strip() for r in rows]
    counts = Counter(ids)
    links = {n:[] for n in needs}
    excluded = []
    for key, r in zip(ids,rows):
        reason = None
        if not key or counts[key] != 1:
            reason = '缺号或重号待核'
        elif r.get('source') not in ('本案','媒体'):
            reason = '类案或非本案资料只供参考'
        elif r.get('state') != '已核':
            reason = r.get('state') or '状态待核'
        elif r.get('source') == '媒体':
            item = r.get('media')
            if not isinstance(item,dict) or item.get('id') != key or not media(item)['可引']:
                reason = '媒体来源、材料号或人工核验待查'
        if not reason and (r.get('sj6') is not True or r.get('usable') is not True):
            reason = '适用性或SJ-6未通过'
        if reason:
            excluded.append([key,reason])
            continue
        targets = names(r.get('covers',[]))
        if not targets or set(targets)-set(needs):
            excluded.append([key,'对应事项待核'])
            continue
        for n in targets:
            links[n].append(key)
    missing = [n for n in needs if not links[n]]
    stops = names(data['stops'])
    return {'逐项材料':links,'未覆盖':missing,'未计入':excluded,'已有停止项':stops,
            '仅一份材料的环节':[n for n in needs if len(links[n])==1],
            '提示':'暂停相关结论，核实缺口与停止条件' if stops or missing else '标记均有对应，仍须审查实际证明力与反证'}

if __name__ == '__main__':
    print(json.dumps(gaps(json.load(sys.stdin)),ensure_ascii=False,indent=2))
