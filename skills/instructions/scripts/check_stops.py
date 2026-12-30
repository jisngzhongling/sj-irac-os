"""Validate anonymized, per-action review records. Does not make legal findings."""
import json
import sys

CODES = tuple("S%d" % n for n in range(1,12))
FIELDS = ("facts", "standards", "comparison", "available", "alternatives", "remaining")
ALLOWED = {s: "AC" for s in CODES}
ALLOWED.update(S8="ABC", S9="ABC", S11="ABCD")

def filled(value):
    return isinstance(value,str) and value.strip() not in ("", "-", "待填", "待核", "未知", "未完成")

def evaluate(row):
    if not isinstance(row,dict) or not filled(row.get("key")):
        raise ValueError("缺少争点及动作代号")
    flags = row.get("checks")
    basis = row.get("basis")
    if not isinstance(flags,dict) or not isinstance(basis,dict):
        raise ValueError("需提供 checks 和 basis 对象")
    if set(flags)-set(CODES):
        raise ValueError("未知的停止编号")
    effective = {}
    issues = []
    for code in CODES:
        value = flags.get(code)
        if not isinstance(value,str) or len(value)!=1 or value not in ALLOWED[code]:
            issues.append(code+" 未核或状态无效")
            value = "C"
        if value != "A" and not filled(basis.get(code)):
            issues.append(code+" 缺少依据和复核动作")
            if value != "D":
                value = "C"
        effective[code] = value
    trigger = False
    for field in ("exit_review","gap_review"):
        if type(row.get(field)) is not bool:
            issues.append(field+" 须明确为布尔值")
            effective["S10"] = "C"
        elif row[field]:
            trigger = True
    if trigger:
        record = row.get("minimum")
        if not isinstance(record,dict):
            record = {}
        missing = [k for k in FIELDS if not filled(record.get(k))]
        if not filled(basis.get("S10")):
            missing.append("basis.S10")
        if missing:
            issues.append("S10 最小范围评估缺少 "+", ".join(missing))
            effective["S10"] = "C"
    status = max(effective.values(), key="ABCD".index)
    action = {"A":"本项标记通过，仍须实质审查","B":"仅按已核边界作附条件分析",
              "C":"暂停本记录所涉判断或动作，核缺口、保全和复核",
              "D":"拒绝本记录所涉违规操作，合法替代另作新记录"}[status]
    return {"key":row["key"].strip(),"状态":status,"处理":action,
            "未通过或有限制":{k:v for k,v in effective.items() if v!="A"},
            "记录问题":issues,"最小评估待完成":effective["S10"]=="C"}

def review(data):
    if not isinstance(data,list) or not data:
        raise ValueError("请提交至少一条独立记录")
    results = [evaluate(row) for row in data]
    if len(set(r["key"] for r in results))!=len(results):
        raise ValueError("争点及动作代号重复，请分开标识")
    return results

if __name__=="__main__":
    print(json.dumps(review(json.load(sys.stdin)),ensure_ascii=False,indent=2))
