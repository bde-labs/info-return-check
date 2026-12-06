from .engine import payments, settlements, threshold
from .rules import BOXES, EXCLUSIONS, PAYMENT_SOURCE, K_SOURCE, YEAR_RULES

def decimal(value: int) -> str:
    chunks = []
    while value >= 1000000000:
        value, remainder = divmod(value, 1000000000)
        chunks.append(f'{remainder:09d}')
    return str(value) + ''.join(reversed(chunks))

def dollars(cents: int) -> str:
    whole = decimal(cents // 100)
    first = len(whole) % 3 or 3
    grouped = whole[:first] + ''.join(',' + whole[i:i + 3] for i in range(first, len(whole), 3))
    return f'${grouped}.{cents % 100:02d}'

def check_payments_bytes(raw: bytes, source_name: str, tax_year: int) -> str:
    payees, count, ignored = payments(raw, source_name, tax_year)
    general, source = YEAR_RULES[tax_year]
    filings = sum(len({box.split()[0] for box, (_, total) in entry['boxes'].items() if total >= threshold(box, tax_year)[0]}) for entry in payees.values())
    lines = [f'mode=payments tax_year={tax_year} general_threshold_cents={general} ({dollars(general)}) source="{source}"', f'summary rows_in_year={count} other_year_rows_ignored={ignored} payees={len(payees)} filings_required={filings}', 'note each 1099-MISC box is tested on its own total; nonqualified deferred compensation (box 15) is not modeled']
    for payee, entry in sorted(payees.items()):
        lines.append(f'payee {payee} payee_type={entry["type"]}')
        for box in BOXES:
            if box not in entry['boxes']:
                continue
            rows, total = entry['boxes'][box]
            limit, citation = threshold(box, tax_year)
            verdict = f'file {box}' if total >= limit else 'below-threshold'
            lines.append(f'  box {box} rows={rows} total_cents={decimal(total)} ({dollars(total)}) threshold_cents={limit} ({dollars(limit)}) verdict={verdict} source="{citation}"')
        for reason in EXCLUSIONS:
            if reason in entry['excluded']:
                rows, total = entry['excluded'][reason]
                lines.append(f'  excluded reason="{reason}" rows={rows} total_cents={decimal(total)} ({dollars(total)}) source="{PAYMENT_SOURCE}"')
    return '\n'.join(lines) + '\n'

def check_settlements_bytes(raw: bytes, source_name: str, tax_year: int) -> str:
    payees, count = settlements(raw, source_name, tax_year)
    filings = sum(method == 'card' or (total > 2000000 and rows > 200) for channels in payees.values() for method, (rows, total) in channels.items())
    lines = [f'mode=k-settlements tax_year={tax_year} network_gross_gt_cents=2000000 ($20,000.00) network_rows_gt=200 source="{K_SOURCE}"', f'summary rows={count} payees={len(payees)} filings_required={filings}']
    for payee, channels in sorted(payees.items()):
        lines.append(f'payee {payee}')
        for method in ('card', 'network'):
            if method not in channels:
                continue
            rows, total = channels[method]
            verdict = f'file 1099-K ({method})' if method == 'card' or (total > 2000000 and rows > 200) else 'below-threshold'
            lines.append(f'  channel {method} rows={rows} gross_cents={decimal(total)} ({dollars(total)}) verdict={verdict} source="{K_SOURCE}"')
    return '\n'.join(lines) + '\n'
