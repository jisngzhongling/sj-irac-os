import json, sys

def validate(rows):
    errors, pending = [], []
    if not isinstance(rows, list):
        return ["输入必须为证据组列表"], []
    if len(rows) > 15:
        errors.append("证据超过15组，需用户决定调整")
    for i, row in enumerate(rows, 1):
        if not isinstance(row, dict):
            errors.append(f"第{i}组必须为对象")
            continue
        name = row.get("name")
        if not isinstance(name, str) or not name.strip() or name != name.strip() or len(name) > 15:
            errors.append(f"第{i}组名称为空、含首尾空白或超过15字符")
        start, end = row.get("start"), row.get("end")
        if start is None or end is None:
            pending.append(f"第{i}组页码待确认，不能作为最终目录")
        elif type(start) is not int or type(end) is not int or start < 1 or end < start:
            errors.append(f"第{i}组页码无效")
    return errors, pending

if __name__ == "__main__":
    rows = json.load(open(sys.argv[1], encoding="utf-8"))
    errors, pending = validate(rows)
    print(json.dumps({"errors": errors, "pending": pending, "final_ready": not errors and not pending}, ensure_ascii=False, indent=2))
    sys.exit(1 if errors else 0)
