import io
import subprocess
import sys
import unittest
from pathlib import Path

from info_return_check import InputError, check_payments_bytes, check_settlements_bytes
from info_return_check.cli import main

P = b'payee_id,payee_type,payment_date,amount_cents,method,kind\n'
K = b'payee_id,method,amount_cents\n'

def payment(rows, year=2026):
    return check_payments_bytes(P + rows.encode(), 'rows', year)

def settlement(rows, year=2026):
    return check_settlements_bytes(K + rows.encode(), 'rows', year)

class TestInfoReturnCheck(unittest.TestCase):
    def cli(self, args, expected=2):
        out, err = io.StringIO(), io.StringIO()
        self.assertEqual(main(args, out, err), expected)
        if expected == 2:
            self.assertEqual(out.getvalue(), '')
            self.assertEqual(len(err.getvalue().splitlines()), 1)
        else:
            self.assertEqual(err.getvalue(), '')
        return out.getvalue(), err.getvalue()

    def test_cli_help_root_exits_0(self):
        self.assertIn('Usage:', self.cli(['--help'], 0)[0])
        self.cli(['-h'], 0)

    def test_cli_help_k_settlements_exits_0(self):
        self.assertIn('k-settlements', self.cli(['k-settlements', '-h'], 0)[0])
        self.cli(['k-settlements', '--help'], 0)

    def test_cli_missing_all_args_exits_2(self):
        self.cli([])

    def test_cli_payments_missing_payments_flag_exits_2(self):
        self.cli(['--tax-year', '2026'])

    def test_cli_payments_missing_tax_year_flag_exits_2(self):
        self.cli(['--payments', 'x'])

    def test_cli_payments_empty_option_value_exits_2(self):
        for args in (['--payments=', '--tax-year', '2026'], ['--payments', 'x', '--tax-year=']):
            self.cli(args)

    def test_cli_payments_duplicate_flag_exits_2(self):
        for args in (['--payments', 'x', '--payments', 'y', '--tax-year', '2026'], ['--payments', 'x', '--tax-year', '2026', '--tax-year=2027']):
            self.cli(args)

    def test_cli_payments_unknown_and_cross_mode_flag_exits_2(self):
        for arg in ('--rows', '--pay', '--unknown', 'unexpected'):
            self.cli([arg, 'x', '--tax-year', '2026'])

    def test_cli_k_settlements_missing_rows_flag_exits_2(self):
        self.cli(['k-settlements', '--tax-year', '2026'])

    def test_cli_k_settlements_missing_tax_year_flag_exits_2(self):
        self.cli(['k-settlements', '--rows', 'x'])

    def test_cli_k_settlements_duplicate_and_cross_mode_flag_exits_2(self):
        for args in (['--rows', 'x', '--rows', 'x', '--tax-year', '2026'], ['--rows', 'x', '--tax-year', '2026', '--tax-year', '2026'], ['--payments', 'x', '--tax-year', '2026']):
            self.cli(['k-settlements'] + args)

    def test_cli_unsupported_tax_year_exits_2_threshold_not_modeled(self):
        for prefix in (['--payments', 'x'], ['k-settlements', '--rows', 'x']):
            self.assertIn('threshold not modeled', self.cli(prefix + ['--tax-year', '2025'])[1])

    def test_cli_invalid_tax_year_syntax_exits_2(self):
        for year in ('02026', '-1', '+2026', '2026.0', '2_026', ' 2026', '２０２６'):
            self.assertIn('invalid --tax-year', self.cli(['--payments', 'x', '--tax-year=' + year])[1])

    def test_cli_missing_or_directory_file_exits_2(self):
        for path in ('missing-file.csv', '.'):
            self.cli(['--payments', path, '--tax-year', '2026'])
            self.cli(['k-settlements', '--rows', path, '--tax-year', '2026'])

    def test_cli_module_entrypoint_and_equals_flags(self):
        result = subprocess.run([sys.executable, '-B', '-m', 'info_return_check', '--payments=samples/payments_2026.csv', '--tax-year=2026'], capture_output=True, check=False)
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, Path('samples/payments_2026.expected.txt').read_bytes())
        self.assertEqual(result.stderr, b'')

    def test_payments_2026_golden_sample_matches_expected(self):
        self.assertEqual(check_payments_bytes(Path('samples/payments_2026.csv').read_bytes(), 'sample', 2026), Path('samples/payments_2026.expected.txt').read_text())

    def test_payments_2027_golden_sample_matches_expected(self):
        self.assertEqual(check_payments_bytes(Path('samples/payments_2027.csv').read_bytes(), 'sample', 2027), Path('samples/payments_2027.expected.txt').read_text())

    def test_payments_nec_sums_services_and_attorney_fees(self):
        report = payment('V-1,individual,2026-01-01,100000,check,services\nV-1,individual,2026-01-02,100000,check,attorney-fees\n')
        self.assertIn('rows=2 total_cents=200000', report)
        self.assertIn('verdict=file 1099-NEC box 1a', report)
        large = '9' * 4301
        report = payment(f'V-1,individual,2026-01-01,{large},check,services\nV-1,individual,2026-01-01,1,check,attorney-fees\nV-2,exempt,2026-01-01,{large},check,services\n')
        self.assertIn('total_cents=1' + '0' * 4301 + ' ($1,' + '000,' * 1432 + '000.00)', report)
        self.assertIn('total_cents=' + large, report)

    def test_payments_method_exclusions_and_ach_cash_check(self):
        rows = ''.join(f'V-1,individual,2026-01-01,50000,{method},services\n' for method in ('check', 'ach', 'cash', 'card', 'network'))
        report = payment(rows)
        self.assertIn('rows=3 total_cents=150000', report)
        self.assertIn('settlement entity" rows=2 total_cents=100000', report)

    def test_payments_exclusion_precedence_card_over_exempt_merchandise_corp(self):
        report = payment('V-1,exempt,2026-01-01,1,card,merchandise\nV-2,exempt,2026-01-01,2,check,merchandise\nV-3,corporation,2026-01-01,3,check,merchandise\nV-4,corporation,2026-01-01,4,check,services\n')
        for reason in ('settlement entity" rows=1 total_cents=1', 'government" rows=1 total_cents=2', 'merchandise" rows=1 total_cents=3', 'corporation" rows=1 total_cents=4'):
            self.assertIn(reason, report)

    def test_payments_misc_boxes_independent_and_2027_thresholds(self):
        report = payment('V-1,corporation,2027-01-01,210000,check,medical\nV-2,individual,2027-01-01,150000,check,rent\nV-2,individual,2027-01-01,150000,check,other-income\nV-2,individual,2027-01-01,60000,check,attorney-gross-proceeds\n', 2027)
        self.assertIn('filings_required=2', report)
        self.assertEqual(report.count('verdict=below-threshold'), 2)
        self.assertIn('Rev. Proc. 2026-35 section 3.52', report)

    def test_payments_filings_required_counts_distinct_forms_per_payee(self):
        report = payment('V-1,individual,2026-01-01,200000,check,rent\nV-1,individual,2026-01-02,200000,check,other-income\n')
        self.assertIn('filings_required=1', report)
        self.assertIn('verdict=file 1099-MISC box 1', report)
        self.assertIn('verdict=file 1099-MISC box 3', report)
        report = payment('V-1,individual,2026-01-01,200000,check,rent\nV-1,individual,2026-01-02,1000,check,royalty\nV-1,individual,2026-01-03,200000,check,services\n')
        self.assertIn('filings_required=2', report)
        self.assertIn('verdict=file 1099-NEC box 1a', report)
        self.assertIn('verdict=file 1099-MISC box 1', report)
        self.assertIn('verdict=file 1099-MISC box 2', report)

    def test_payments_other_year_rows_and_header_only_and_zero_cents(self):
        self.assertIn('payees=0', payment(''))
        report = payment('V-1,individual,2025-01-01,1,check,services\nV-2,individual,2026-01-01,0,check,services\n')
        self.assertIn('rows_in_year=1 other_year_rows_ignored=1 payees=1', report)
        self.assertIn('total_cents=0 ($0.00)', report)
        self.assertNotIn('payee V-1', report)

    def test_settlements_2026_golden_sample_matches_expected(self):
        self.assertEqual(check_settlements_bytes(Path('samples/settlements_2026.csv').read_bytes(), 'sample', 2026), Path('samples/settlements_2026.expected.txt').read_text())

    def test_settlements_2027_uses_same_1099k_rules(self):
        raw = Path('samples/settlements_2026.csv').read_bytes()
        self.assertEqual(check_settlements_bytes(raw, 'sample', 2027), Path('samples/settlements_2026.expected.txt').read_text().replace('tax_year=2026', 'tax_year=2027'))

    def test_settlements_card_zero_cents_and_mixed_card_network_isolation(self):
        report = settlement('K-1,network,3000000\nK-1,card,0\n')
        self.assertIn('filings_required=1', report)
        self.assertIn('gross_cents=0 ($0.00) verdict=file 1099-K (card)', report)
        self.assertIn('verdict=below-threshold', report)
        self.assertLess(report.index('channel card'), report.index('channel network'))
        large = '9' * 4301
        report = settlement(f'K-1,card,{large}\nK-1,card,1\nK-2,network,{large}\n')
        self.assertIn('gross_cents=1' + '0' * 4301 + ' ($1,' + '000,' * 1432 + '000.00) verdict=file 1099-K (card)', report)
        self.assertIn('gross_cents=' + large, report)

    def test_bad_payment_sample_cli_exits_2_with_file_and_line(self):
        self.assertTrue(self.cli(['--payments', 'samples/bad_payment.csv', '--tax-year', '2026'])[1].startswith('samples/bad_payment.csv:2:'))

    def test_csv_encoding_bom_nul_cr_quotes_blank_lines_rejected(self):
        cases = [(b'', 1), (b'\xff', 1), (P + b'\xff', 2), (b'\xef\xbb\xbf' + P, 1), (P + b'\x00', 2), (P + b'bad\rrow', 2), (P + b'"bad"', 2), (P + b'\n', 2)]
        for raw, line in cases:
            with self.subTest(raw=raw), self.assertRaises(InputError) as ctx:
                check_payments_bytes(raw, 'synthetic', 2026)
            self.assertEqual(ctx.exception.line, line)
            self.assertEqual(ctx.exception.source, 'synthetic')
        self.assertIn('payees=0', check_payments_bytes(P.replace(b'\n', b'\r\n'), 'x', 2026))
        with self.assertRaises(InputError) as ctx:
            check_payments_bytes(P.replace(b'\n', b'\r\n') + b'V,individual,2026-01-01,0,check,services\r\n\x00', 'x', 2026)
        self.assertEqual(ctx.exception.line, 3)

    def test_payments_bad_field_values_and_conflicting_payee_type(self):
        for row in ('!,individual,2026-01-01,0,check,services', 'V,other,2026-01-01,0,check,services', 'V,individual,2026-02-29,0,check,services', 'V,individual,2026-01-01,01,check,services', 'V,individual,2026-01-01,0,wire,services', 'V,individual,2026-01-01,0,check,other', 'V,individual'):
            with self.subTest(row=row), self.assertRaises(InputError):
                payment(row)
        with self.assertRaises(InputError) as ctx:
            payment('V,individual,2025-01-01,0,check,services\nV,corporation,2026-01-01,0,check,services')
        self.assertEqual((ctx.exception.line, ctx.exception.message), (3, 'conflicting payee_type'))
        with self.assertRaises(InputError):
            check_payments_bytes(b'bad,header\n', 'x', 2026)

    def test_settlements_bad_field_values(self):
        for row in ('!,card,0', 'K,check,0', 'K,card,01', 'K,card'):
            with self.subTest(row=row), self.assertRaises(InputError):
                settlement(row)
        self.assertIn('payees=0', settlement(''))
        with self.assertRaises(InputError):
            check_settlements_bytes(b'bad\n', 'x', 2026)
