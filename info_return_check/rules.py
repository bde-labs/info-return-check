PAYMENT_SOURCE = 'Instructions for Forms 1099-MISC and 1099-NEC (Rev. 12/2026)'
K_SOURCE = 'Instructions for Form 1099-K (Rev. 12/2026)'
YEAR_RULES = {2026: (200000, PAYMENT_SOURCE), 2027: (210000, 'Rev. Proc. 2026-35 section 3.52')}
BOXES = ('1099-NEC box 1a', '1099-MISC box 1', '1099-MISC box 2', '1099-MISC box 3', '1099-MISC box 6', '1099-MISC box 10')
KINDS = {'services': BOXES[0], 'attorney-fees': BOXES[0], 'rent': BOXES[1], 'royalty': BOXES[2], 'other-income': BOXES[3], 'medical': BOXES[4], 'attorney-gross-proceeds': BOXES[5]}
EXCLUSIONS = ('reported on 1099-K by the settlement entity', 'exempt: tax-exempt-or-government', 'excluded: merchandise', 'exempt: corporation')
