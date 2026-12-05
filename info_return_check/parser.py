import datetime
import re
from dataclasses import dataclass

class InputError(Exception):
    def __init__(self, source: str, line: int, message: str):
        self.source, self.line, self.message = source, line, message
        super().__init__(f'{source}:{line}: {message}')

@dataclass(frozen=True)
class Payment:
    payee_id: str
    payee_type: str
    payment_date: datetime.date
    amount: int
    method: str
    kind: str

@dataclass(frozen=True)
class Settlement:
    payee_id: str
    method: str
    amount: int

def parse(raw: bytes, source: str, payments: bool) -> list[Payment] | list[Settlement]:
    def fail(line: int, message: str) -> None:
        raise InputError(source, line, message)
    try:
        text = raw.decode('utf-8', errors='strict')
    except UnicodeDecodeError as exc:
        fail(raw[:exc.start].count(b'\n') + 1, 'invalid UTF-8')
    if text.startswith('\ufeff'):
        fail(1, 'UTF-8 BOM is not allowed')
    line = 1
    for index, char in enumerate(text):
        if char == '\x00':
            fail(line, 'NUL is not allowed')
        if char == '\r' and (index + 1 == len(text) or text[index + 1] != '\n'):
            fail(line, 'bare CR is not allowed')
        if char == '\n':
            line += 1
    if not text:
        fail(1, 'wrong header: empty file')
    if text.endswith('\r\n'):
        text = text[:-2]
    elif text.endswith('\n'):
        text = text[:-1]
    lines = text.split('\n')
    lines = [line[:-1] if line.endswith('\r') else line for line in lines]
    header = 'payee_id,payee_type,payment_date,amount_cents,method,kind' if payments else 'payee_id,method,amount_cents'
    result = []
    types = {}
    for number, line in enumerate(lines, 1):
        if not line:
            fail(number, 'wrong column count')
        if '"' in line:
            fail(number, 'quotes are not allowed')
        if number == 1:
            if line != header:
                fail(number, 'wrong header')
            continue
        fields = line.split(',')
        if len(fields) != (6 if payments else 3):
            fail(number, 'wrong column count')
        payee = fields[0]
        if not re.fullmatch(r'[A-Za-z0-9._-]{1,64}', payee, flags=re.ASCII):
            fail(number, 'invalid payee_id')
        if payments:
            _, payee_type, date_text, amount_text, method, kind = fields
            if payee_type not in ('individual', 'partnership', 'corporation', 'exempt'):
                fail(number, 'invalid payee_type')
            match = re.fullmatch(r'([0-9]{4})-([0-9]{2})-([0-9]{2})', date_text, flags=re.ASCII)
            try:
                if not match:
                    raise ValueError
                date = datetime.date(*(int(part) for part in match.groups()))
            except ValueError:
                fail(number, 'invalid payment_date')
            if method not in ('check', 'ach', 'cash', 'card', 'network'):
                fail(number, 'invalid method')
            if kind not in ('services', 'attorney-fees', 'attorney-gross-proceeds', 'rent', 'royalty', 'other-income', 'medical', 'merchandise'):
                fail(number, 'invalid kind')
        else:
            _, method, amount_text = fields
            if method not in ('card', 'network'):
                fail(number, 'invalid method')
        if not re.fullmatch(r'(0|[1-9][0-9]*)', amount_text, flags=re.ASCII):
            fail(number, 'invalid amount_cents')
        amount = 0
        for start in range(0, len(amount_text), 9):
            chunk = amount_text[start:start + 9]
            amount = amount * 10 ** len(chunk) + int(chunk)
        if payments:
            if payee in types and types[payee] != payee_type:
                fail(number, 'conflicting payee_type')
            types[payee] = payee_type
            result.append(Payment(payee, payee_type, date, amount, method, kind))
        else:
            result.append(Settlement(payee, method, amount))
    return result
