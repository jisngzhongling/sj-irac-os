"""Apply citation filters to previously verified records. No external access."""
import json
import sys
from urllib.parse import urlsplit

def filled(row, key):
    val = row.get(key)
    return isinstance(val, str) and val.strip() not in ('', '待核', '未知', '不详', '未核实')

def host(url):
    if not isinstance(url, str) or '\\' in url or any(c.isspace() for c in url):
        return ''
    try:
        u = urlsplit(url)
        if u.scheme not in ('http','https') or u.username is not None or u.password is not None:
            return ''
        if u.port not in (None, 80, 443):
            return ''
        name = (u.hostname or '').lower().rstrip('.')
        if any(not label or not label.replace('-','').isalnum() for label in name.split('.')):
            return ''
        return name
    except (ValueError, UnicodeError):
        return ''

def media(row):
    if not isinstance(row,dict):
        return {'状态':'仅线索'}
    ch, orig = row.get('channel'), row.get('origin')
    name = host(row.get('url'))
    gov = name=='gov.cn' or name.endswith('.gov.cn') or row.get('government_host') is True
    manual = any(v in ('门户','自媒体','门户网站','商业门户') for v in (ch,orig))
    verdict = {'id':row.get('id'),'渠道':ch,'首发':orig,'主机':name,
               '状态':'待人工核验' if manual else '仅线索','可引':False}
    review = row.get('review')
    if isinstance(review,dict) and review.get('result') in ('否决','撤回'):
        verdict['状态']='禁用'
        return verdict
    if not name or not all(filled(row,k) for k in ('id','publisher','date','locator','version','purpose')):
        return verdict
    if not all(row.get(k) is True for k in ('verified','current')):
        return verdict
    if manual:
        if (isinstance(review,dict) and review.get('result')=='通过'
            and all(filled(review,k) for k in ('time','record'))
            and all(review.get(k)==row[k] for k in ('id','version','purpose','locator'))):
            verdict.update(状态='人工已通过，仅限核准用途',可引=True)
        return verdict
    if row.get('original') is not True or ch!=orig:
        return verdict
    if gov and ch=='政府官网':
        verdict.update(状态='高权重，直接引用机关原发',可引=True)
    elif ch in ('高校','行业协会'):
        suffixes = ('.edu.cn','.edu') if ch=='高校' else ('.org.cn','.org')
        official = name.endswith(suffixes) or row.get('verified_institution_host') == name
        if official and row.get('institution_verified') is True and row.get('institutional_release') is True:
            verdict.update(状态='高权重，直接引用'+ch+'原发',可引=True)
    elif ch=='官方媒体':
        verdict.update(状态='可署名引用报道',可引=True)
    return verdict

def compare(index, matches):
    eligible = {}
    for group in index.get('三级索引',{}).values():
        for bucket in group.values():
            for e in bucket['条目']:
                if e.get('quote') and e.get('reason') and e['id'] in bucket['有效观点候选文书']:
                    eligible[(e['id'],e['issue'])]=e
    groups,excluded={},[]
    for m in matches:
        if not isinstance(m,dict):
            excluded.append('格式待核')
            continue
        ident=m.get('id')
        num=m.get('issue')
        tag=(ident,num)
        if (not isinstance(ident,str) or type(num) is not int or tag not in eligible or
            m.get('comparable') is not True or m.get('direction') not in ('有利','相反') or
            not all(filled(m,k) for k in ('side','goal','group','difference'))):
            excluded.append([ident,num,'待核、不可比或立场未明'])
            continue
        key=tuple(m[k] for k in ('side','goal','group'))
        target=groups.setdefault(key,dict(本方=key[0],请求=key[1],争点项目=key[2],优先引用=[],相反案例=[]))
        slot='优先引用' if m['direction']=='有利' else '相反案例'
        if any((v['id'],v['issue'])==tag for v in target[slot]):
            continue
        entry=eligible[tag]
        detail={k:entry.get(k) for k in ('id','issue','doc','stage','quote','locator','reason')}
        detail.update(差异=m['difference'],应对=m.get('response') or '待补',重要反例=slot=='相反案例' and m.get('major') is True)
        target[slot].append(detail)
    for g in groups.values():
        g['相反案例'].sort(key=lambda e:not e['重要反例'])
        g['须对照总结']=bool(g['相反案例'])
        g['未检得有利案例']=not g['优先引用']
        g['须优先提示障碍']=any(v['重要反例'] for v in g['相反案例'])
    return {'分组':list(groups.values()),'未纳入':excluded}

if __name__=='__main__':
    data=json.load(sys.stdin)
    print(json.dumps({'媒体筛选':[media(r) for r in data.get('media',[])],
                      '类案对照':compare(data.get('index',{}),data.get('comparisons',[]))},
                     ensure_ascii=False,indent=2))
