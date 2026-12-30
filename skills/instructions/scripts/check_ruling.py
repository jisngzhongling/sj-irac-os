"""Check short verbatim passages locally. This does not verify legal authority."""
import json
import sys

def check(row):
    if not isinstance(row, dict):
        return ['格式待核']
    def filled(field):
        return isinstance(row.get(field), str) and row[field].strip()
    flags = []
    if row.get('source') != 'R':
        flags.append('非裁文')
    if row.get('role') != '本级说理':
        flags.append('非本级说理或归属未核')
    if not filled('doc') or not filled('locator'):
        flags.append('出处缺失')
    if not filled('passage') or not filled('quote') or row['quote'] not in row['passage']:
        flags.append('原句未逐字命中')
    elif row['passage'].count(row['quote']) > 1:
        flags.append('段内多处命中，细化定位')
    else:
        start = row['passage'].index(row['quote'])
        before = row['passage'][:start].rstrip()
        if before.endswith(('不','无','未','难以','不足以','尚难','不能','并非','欠缺','缺乏','没有','未能','未予','否认','不得','无法','不宜','不予')):
            flags.append('可能截断否定或限制语')
    for key, reason in [
        ('full_text','全文待补'),
        ('verified','文字未核对'),
        ('context_checked','上下文待核'),
        ('current','后续处理待核或观点已被纠正'),
        ('effect_verified','效力待核')]:
        if row.get(key) is not True:
            flags.append(reason)
    return flags or ['文字匹配，仍需复核适用性']

if __name__ == '__main__':
    rows = json.load(sys.stdin)
    if not isinstance(rows, list):
        raise SystemExit('请输入记录数组')
    print(json.dumps([{'index': i, 'checks': check(r)} for i,r in enumerate(rows,1)],
                     ensure_ascii=False))
