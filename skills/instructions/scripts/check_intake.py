"""Local consistency check for source cards. No network or writes."""
import json
import sys
import unicodedata

def norm(s):
    return ''.join(unicodedata.normalize('NFKC', str(s or '')).split()).casefold()

def check(batch):
    seen = {}
    results = []
    for i, row in enumerate(batch, 1):
        source = row.get('source')
        if source not in ('M','R','L'):
            results.append([i,'待分流'])
            continue
        key = row.get('key')
        revision = row.get('revision')
        # Supply matching revision only after checking the content.
        fields = [norm(key)] if source != 'M' else [str(key or '').strip()]
        if source == 'R':
            fields.extend(norm(row.get(k)) for k in ('issuer','type','stage'))
        status = '待查重'
        if all(fields) and revision:
            k = (source, *fields)
            versions = seen.setdefault(k, {})
            if revision in versions:
                status = '重复候选#' + str(versions[revision])
            else:
                status = '版本待比对' if versions else '本批首次'
                versions[revision] = i
        notes = [i,source,status]
        if row.get('local_only') is True or row.get('private_write') is not True:
            notes.append('仅本次')
        if source == 'M':
            notes.append('报道不能替代裁文')
        if source == 'L':
            notes.append('内部参考')
        if source == 'R':
            if not all(fields) or row.get('full_text') is not True or row.get('operative') is not True:
                notes.append('原文待补，禁引裁判结论')
            if row.get('effect_verified') is not True:
                notes.append('效力待核')
        results.append(notes)
    return results

if __name__ == '__main__':
    print(json.dumps(check(json.load(sys.stdin)), ensure_ascii=False))
