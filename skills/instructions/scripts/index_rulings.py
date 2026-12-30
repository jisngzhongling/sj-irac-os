"""Group extracted ruling records. Reads a JSON list on stdin, writes JSON only."""
import json
import sys
import re
import unicodedata
from collections import Counter, defaultdict
from check_ruling import check

def field(row, k):
    value = row.get(k)
    return value.strip() if isinstance(value, str) else ''

def known(value):
    return value not in ('', '未知', '不详', '待核', '待确认', '未核实', '待补')

def classify(row):
    label = field(row, 'kind')
    if label:
        return label if known(label) and label not in ('复审','行政诉讼','撤销复审','撤销') else ''
    title = ''.join(field(row, 'title').split())
    if '不予注册复审' in title:
        return '不予注册复审'
    if '无效宣告复审' in title:
        return '无效宣告复审'
    if '撤三' in title or any(k in title for k in ('连续三年不使用','连续3年不使用','连续三年未使用','连续3年未使用')):
        return '撤三复审' if '复审' in title else '撤三'
    if '通用名称' in title and '撤销' in title:
        return '其他撤销复审' if '复审' in title else '其他撤销'
    for phrase, kind in (
        ('恶意商标诉讼','恶意商标诉讼'), ('恶意申请行政处罚','恶意申请处罚'),
        ('商标代理行政处罚','代理处罚'), ('商标代理机构处罚','代理处罚'),
        ('误导公众使用注册商标','误导公众使用'), ('商标使用许可','许可'),
        ('商标转让','转让'), ('商标续展','续展'), ('商标注销','注销'),
        ('商标变更','变更'), ('商标同日申请','同日申请')):
        if phrase in title and not any(k in title for k in ('复审','异议','无效宣告','撤销')):
            return kind
    for key in ('驳回复审','无效宣告','不予注册决定','异议','侵害商标权','不正当竞争'):
        if key in title:
            return {'不予注册决定':'商标异议','异议':'商标异议','侵害商标权':'商标侵权'}.get(key,key)
    return ''

# Historical topics only. Never write these into the original judgment.
HISTORY = {7:9,8:14,11:17,12:18,14:63,15:22,16:23,30:20,31:35,32:24,
           33:36,34:37,35:38,36:39,37:40,38:42,39:43,40:44,41:45,42:46,43:55,
           44:50,45:51,46:52,47:53,48:2,49:57,54:58,55:59,56:71,57:72,
           59:73,60:74,63:77,64:78,65:79,66:80}
NUM = '零一二三四五六七八九'
def cn(n):
    if n < 10:
        return NUM[n]
    a,b = divmod(n,10)
    return (NUM[a] if a > 1 else '') + '十' + (NUM[b] if b else '')
NUMBERS = {cn(n):n for n in range(1,88)}

def number(s):
    if not s:
        return None
    return int(s) if s.isascii() and s.isdigit() and len(s)<=2 else NUMBERS.get(s)

def clean(s):
    return ''.join(unicodedata.normalize('NFKC', s).split()).replace('《','').replace('》','')

def parse_article(s):
    raw = clean(s)
    digit = r'([0-9一二三四五六七八九十]+)'
    m = re.fullmatch(r'第?'+digit+r'条(?:第?'+digit+r'款)?(?:第?\(?'+digit+r'\)?项)?',raw)
    if not m:
        m = re.fullmatch(digit+r'(?:\.'+digit+r'(?:\.'+digit+r')?)?',raw)
    if not m:
        return None
    result = tuple(number(v) for v in m.groups())
    if any(v and not n for v,n in zip(m.groups(),result)):
        return None
    return result

def target(scope, issue):
    law,version,article,_ = scope
    if clean(law) not in ('商标法','中华人民共和国商标法'):
        return None
    v = clean(version).strip('()')
    a = parse_article(article)
    if not a:
        return None
    n,b,c = a
    if re.fullmatch(r'(?:L)?2026(?:年)?(?:修订)?(?:版)?',v):
        if not 1 <= n <= 87:
            return None
        if n == 15 and (b not in (None,1) or (c and c>9)):
            return None
        return ('本版实际适用',n,None if n==15 else b,c)
    if not re.fullmatch(r'(?:L)?2019(?:年)?(?:修正)?(?:版)?',v):
        return None
    k='旧案检索线索'
    if n==10:
        if b==2 and not c:
            return (k,16,1,None)
        if b in (1,None) and c and 1<=c<=8:
            return (k,15,None,c+1)
        if b==1 and not c:
            return (k,15,None,None)
        return None
    if n==4 and b==1:
        return (k,19,1,None)
    if n==19 and b==4:
        return (k,25,None,None)
    if n==13 and b in (2,3):
        return (k,21,b-1,None)
    if n==44 and b in (1,None) and any(term in field(issue,'topic') for term in ('欺骗手段','其他不正当手段','不正当手段取得注册')):
        return (k,19,2,None)
    if (n,b) in ((35,4),(45,3)):
        return (k,41,None,None)
    if n==14 and b==5:
        return (k,64,None,None)
    if n==30 and any(s in field(issue,'topic') for s in ('一般驳回','一般性驳回')):
        return (k,34,None,None)
    if n in HISTORY:
        if n in (11,15,16,49,64) and b in (1,2):
            return (k,HISTORY[n],b,c if n==11 and b==1 and c in (1,2,3) else None)
        return (k,HISTORY[n],None,None)
    return None

def add_topic(main, kind, scope, issue, entry, valid):
    selection = target(scope,issue)
    if not selection:
        return False
    column, n, b, c = selection
    name = '第%d条'%n + ('第%d款'%b if b else '') + ('第（%s）项'%cn(c) if c else '')
    line = main[kind].setdefault(name,{'本版实际适用':[], '旧案检索线索':[]})
    line[column].append(dict(entry,原案依据=scope,核验候选=valid))
    return True

def organize(rows):
    groups = defaultdict(dict)
    main, remainder = defaultdict(dict), []
    pending, related, dup, counts = [], [], [], Counter()
    seen, conflicts, records = {}, set(), []
    for i, row in enumerate(rows, 1):
        if not isinstance(row,dict) or not known(field(row,'id')):
            pending.append([i,'缺卡号或格式待核'])
            continue
        key = field(row,'id')
        if key in seen:
            if seen[key] == row:
                dup.append([i,key])
            else:
                conflicts.add(key)
            continue
        seen[key] = row
        records.append((key,row))
    for key,row in records:
        if key in conflicts:
            pending.append([key,'同号不同内容，核实版本'])
            continue
        if field(row,'source') != 'R':
            related.append([key,'非裁文'])
            continue
        kind = classify(row)
        if (row.get('origin_verified') is not True or row.get('full_text') is not True
                or not all(known(field(row,k)) for k in ('issuer','doc','stage'))):
            pending.append([key,'来源、全文或文书信息待核'])
            continue
        if not kind:
            pending.append([key,'案型待核'])
            continue
        counts[kind] += 1
        issues = row.get('issues')
        if not isinstance(issues,list) or not issues:
            pending.append([key,'法条待核'])
            continue
        seen_issues = set()
        for n,x in enumerate(issues,1):
            if not isinstance(x,dict):
                pending.append([key,n,'争点格式待核'])
                continue
            stamp = json.dumps(x,sort_keys=True,ensure_ascii=False)
            if stamp in seen_issues:
                continue
            seen_issues.add(stamp)
            use = field(x,'use')
            scope = [field(x,k) for k in ('law','version','article','basis')]
            if use not in ('支持','不支持','程序处理'):
                (related if known(use) else pending).append([key,n,scope,use or '角色待核'])
                continue
            if not all(map(known,scope)) or scope[-1] not in ('程序','实体'):
                pending.append([key,n,'规范版本、条款或性质待核'])
                continue
            bucket = groups[kind].setdefault('｜'.join(scope),{'文书':[], '有效观点候选文书':[], '条目':[]})
            if key not in bucket['文书']:
                bucket['文书'].append(key)
            data = {k:x.get(k) for k in ('quote','passage','locator','role','verified','context_checked')}
            data.update({k:row.get(k) for k in ('doc','source','full_text','effect_verified','current')})
            if 'current' in x and x['current'] is not True:
                data['current'] = False
            flags = check(data)
            valid = flags == ['文字匹配，仍需复核适用性']
            words = x.get('keywords')
            terms = list(dict.fromkeys(w.strip() for w in words if isinstance(w,str) and w.strip())) if isinstance(words,list) else []
            if not terms or not field(x,'reason') or not field(x,'topic'):
                pending.append([key,n,'补关键词、争点或说理'])
                valid = False
            if valid and key not in bucket['有效观点候选文书']:
                bucket['有效观点候选文书'].append(key)
            if not valid:
                pending.append([key,n,flags])
            entry = dict(id=key,doc=row['doc'],issuer=row['issuer'],stage=row['stage'],issue=n,
                         topic=field(x,'topic'),items=x.get('items'),use=use,keywords=terms,
                         locator=field(x,'locator'),checks=flags,
                         quote=field(x,'quote') if valid else '',reason=field(x,'reason') if valid else '')
            bucket['条目'].append(entry)
            if not add_topic(main,kind,scope,x,entry,valid):
                remainder.append([kind,key,n,scope])
    for articles in main.values():
        for line in articles.values():
            for column in ('本版实际适用','旧案检索线索'):
                line[column+'文书数'] = len({e['id'] for e in line[column]})
            line['本版有效观点候选文书数'] = len({e['id'] for e in line['本版实际适用'] if e['核验候选']})
    for articles in groups.values():
        for bucket in articles.values():
            bucket['文书数'] = len(bucket['文书'])
            bucket['有效观点候选文书数'] = len(bucket['有效观点候选文书'])
    return {'2026主索引':main,'其他依据或待核映射':remainder,'输入记录数':len(rows),'已归类文书数':dict(counts),'三级索引':groups,
            '关联':related,'重复':dup,'待核':pending}

if __name__ == '__main__':
    rows = json.load(sys.stdin)
    if not isinstance(rows,list):
        raise SystemExit('请输入裁文记录数组')
    print(json.dumps(organize(rows),ensure_ascii=False,indent=2))
