import re
import sys
from pathlib import Path
from typing import TextIO
from . import InputError, check_payments_bytes, check_settlements_bytes

ROOT_USAGE = 'Usage: python3 -B -m info_return_check.cli --payments PATH --tax-year 2026|2027\n       python3 -B -m info_return_check.cli k-settlements --rows PATH --tax-year 2026|2027\n'
K_USAGE = 'Usage: python3 -B -m info_return_check.cli k-settlements --rows PATH --tax-year 2026|2027\n'

def main(argv: list[str] | None = None, stdout: TextIO | None = None, stderr: TextIO | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    out = sys.stdout if stdout is None else stdout
    err = sys.stderr if stderr is None else stderr
    mode = bool(args and args[0] == 'k-settlements')
    if mode:
        args.pop(0)
    try:
        if args in (['-h'], ['--help']):
            out.write(K_USAGE if mode else ROOT_USAGE)
            return 0
        required = ('--rows' if mode else '--payments', '--tax-year')
        values = {}
        while args:
            item = args.pop(0)
            key, sep, value = item.partition('=')
            if key not in required:
                raise ValueError(f'unknown option or unexpected argument: {item}')
            if key in values:
                raise ValueError(f'duplicate option: {key}')
            if not sep:
                if not args or args[0].startswith('--'):
                    raise ValueError(f'missing value for {key}')
                value = args.pop(0)
            if not value:
                raise ValueError(f'empty value for {key}')
            values[key] = value
        for key in required:
            if key not in values:
                raise ValueError(f'missing required option: {key}')
        year = values['--tax-year']
        if not re.fullmatch(r'(0|[1-9][0-9]*)', year, flags=re.ASCII):
            raise ValueError('invalid --tax-year')
        if year not in ('2026', '2027'):
            raise ValueError('threshold not modeled')
        path = values[required[0]]
        try:
            raw = Path(path).read_bytes()
        except (OSError, ValueError):
            raise ValueError(f'cannot read file: {path}') from None
        report = (check_settlements_bytes if mode else check_payments_bytes)(raw, path, int(year))
        out.write(report)
        return 0
    except (ValueError, InputError) as exc:
        err.write(f'{exc}\n')
        return 2

if __name__ == '__main__':
    sys.exit(main())
