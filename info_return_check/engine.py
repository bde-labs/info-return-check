from .parser import parse
from .rules import BOXES, EXCLUSIONS, KINDS, YEAR_RULES

def payments(raw: bytes, source: str, year: int):
    if year not in YEAR_RULES:
        raise ValueError('threshold not modeled')
    rows = parse(raw, source, True)
    payees = {}
    ignored = 0
    for row in rows:
        if row.payment_date.year != year:
            ignored += 1
            continue
        entry = payees.setdefault(row.payee_id, {'type': row.payee_type, 'boxes': {}, 'excluded': {}})
        if row.method in ('card', 'network'):
            reason = EXCLUSIONS[0]
        elif row.payee_type == 'exempt':
            reason = EXCLUSIONS[1]
        elif row.kind == 'merchandise':
            reason = EXCLUSIONS[2]
        elif row.payee_type == 'corporation' and row.kind not in ('attorney-fees', 'medical', 'attorney-gross-proceeds'):
            reason = EXCLUSIONS[3]
        else:
            reason = None
        group = entry['excluded'] if reason else entry['boxes']
        key = reason if reason else KINDS[row.kind]
        count, total = group.get(key, (0, 0))
        group[key] = (count + 1, total + row.amount)
    return payees, len(rows) - ignored, ignored

def threshold(box: str, year: int):
    if box == BOXES[2]:
        return 1000, YEAR_RULES[2026][1]
    if box == BOXES[5]:
        return 60000, YEAR_RULES[2026][1]
    return YEAR_RULES[year]

def settlements(raw: bytes, source: str, year: int):
    if year not in YEAR_RULES:
        raise ValueError('threshold not modeled')
    rows = parse(raw, source, False)
    payees = {}
    for row in rows:
        channels = payees.setdefault(row.payee_id, {})
        count, total = channels.get(row.method, (0, 0))
        channels[row.method] = (count + 1, total + row.amount)
    return payees, len(rows)
