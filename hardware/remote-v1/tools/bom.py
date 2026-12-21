"""bom.py : write the tracked BOM from the schematic source (tools/remote-v1.netlist.json).
  python tools/bom.py   ->  bom.csv (every part, sellers, order quantities, prices, A$ cost)
                            lcsc-cart.csv (upload at lcsc.com > Upload a BOM)
Keep PARTS current when a part, price or seller changes; the script fails if a schematic part has
no entry, so the BOM cannot drift from the schematic. Prices: sellers' pages, 21 December 2026."""
import json, os, csv, collections
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, '..')
USD_TO_AUD = 1 / 0.65          # rough rate used across REQUIREMENTS.md

# key: (description, seller, part no., MPN, order qty, unit price, currency, stock, link, note)
PARTS = {
 'U1':   ('nRF52840 SuperMini (nice!nano v2 compatible)', 'AliExpress: ICBbuy Shop Store', '1005006019812115',
          'QSZNTEC Supermini NRF52840', 1, 6.93, 'AUD', '', 'https://www.aliexpress.com/item/1005006019812115.html',
          'AU$6.58 each for 2+; new-customer deals can be cheaper; free shipping over AU$15'),
 'ENC1': ('Thumb dial encoder with push, 15 detents', 'LCSC', 'C41430892', 'SIQ-02FVS3',
          2, 1.8093, 'USD', 416, 'https://www.lcsc.com/product-detail/C41430892.html', 'One spare'),
 'K3':   ('Slide switch SP3T, 13 mm, 4 mm side lever (mode and power)', 'LCSC', 'C223853', 'K3-1346S-L1', 5, 0.1351,
          'USD', 685, 'https://www.lcsc.com/product-detail/C223853.html', 'Minimum order 5'),
 'B3U':  ('D-pad and reset button, 3 x 2.5 mm', 'LCSC', 'C231329', 'B3U-1000P', 10, 0.1178, 'USD', 78605,
          'https://www.lcsc.com/product-detail/C231329.html', 'Minimum order 5'),
 'TS1187': ('A and B button, 5.1 mm', 'LCSC', 'C318884', 'TS-1187A-B-A-B', 20, 0.0198, 'USD', 367980,
            'https://www.lcsc.com/product-detail/C318884.html', 'Minimum order 20'),
 'J2':   ('LiPo plug, JST-PH 2-pin SMD side entry', 'LCSC', 'C54582899', 'XY-S2B-PH-SM4-TB', 10, 0.0425, 'USD', 2750,
          'https://www.lcsc.com/product-detail/C54582899.html', 'Minimum order 10'),
 '1M':   ('Resistor 1 MOhm 1% 0603', 'LCSC', 'C22935', '0603WAF1004T5E', 100, 0.0016, 'USD', 2057000,
          'https://www.lcsc.com/product-detail/C22935.html', 'Minimum order 100'),
 '2.2k': ('Resistor 2.2 kOhm 1% 0603', 'LCSC', 'C4190', '0603WAF2201T5E', 100, 0.0015, 'USD', 2012700,
          'https://www.lcsc.com/product-detail/C4190.html', 'Minimum order 100'),
 '1k':   ('Resistor 1 kOhm 1% 0603', 'LCSC', 'C21190', '0603WAF1001T5E', 100, 0.0015, 'USD', 7832100,
          'https://www.lcsc.com/product-detail/C21190.html', 'Minimum order 100'),
 'LEDR': ('LED red 0603 (fault)', 'LCSC', 'C2286', 'KT-0603R', 100, 0.0077, 'USD', 6853700,
          'https://www.lcsc.com/product-detail/C2286.html', 'Minimum order 100'),
 'LEDB': ('LED blue 0603 (status)', 'LCSC', 'C965807', 'XL-1608UBC-04', 100, 0.0043, 'USD', 2301100,
          'https://www.lcsc.com/product-detail/C965807.html', 'Minimum order 100'),
 'Q1':   ('P-MOSFET 30 V SOT-23, reverse-battery guard', 'LCSC', 'C15127', 'AO3401A', 5, 0.0795, 'USD', 1173085,
          'https://www.lcsc.com/product-detail/C15127.html', 'Minimum order 5'),
 'PCB':  ('Bare PCB, 2-layer, 30 x 78 mm, 1.6 mm', 'JLCPCB', '', '', 5, 2 / 5, 'USD', '', 'https://jlcpcb.com', '5 boards for about US$2'),
 'BAT':  ('LiPo 500 mAh 503035 (5 x 30 x 35 mm), JST-PH (optional, later)', 'eBay AU', '237199137295', '',
          1, 6.53, 'USD', '', 'https://www.ebay.com.au/itm/237199137295',
          'Optional: start on the spare 160 mAh cell. Plus US$5.49 postage. A cell longer than 40 mm would cover the antenna'),
}
SHIPPING_AUD = {'LCSC': (10, 15), 'JLCPCB': (3, 5), 'AliExpress: ICBbuy Shop Store': (0, 0), 'eBay AU': (0, 0)}


def key(p):
    r, v, fp = p['ref'], p['comment'], p.get('footprint') or ''
    if r in PARTS: return r
    if 'K3-1346S' in fp: return 'K3'
    if 'B3U' in fp: return 'B3U'
    if 'TS-1187A' in fp: return 'TS1187'
    if fp.startswith('Resistor'): return v
    if r.startswith('D'): return 'LEDR' if 'red' in v else 'LEDB'
    return None


spec = json.load(open(os.path.join(HERE, 'remote-v1.netlist.json'), encoding='utf-8'))
groups = collections.OrderedDict()
for p in spec['parts']:
    if p['ref'].startswith('TS') and 'Touch' in p['comment'] or p['ref'] == 'J4':
        continue                                   # PCB copper, nothing to buy
    k = key(p)
    if k not in PARTS:
        raise SystemExit(f'no BOM entry for {p["ref"]} ({p["comment"]}, {p.get("footprint")})')
    groups.setdefault(k, []).append(p)

rows, cart, lo, hi = [], [], collections.Counter(), collections.Counter()
for k, ps in list(groups.items()) + [('PCB', []), ('BAT', [])]:
    d, seller, pn, mpn, oq, unit, cur, stock, link, note = PARTS[k]
    line = oq * unit
    aud = line * (USD_TO_AUD if cur == 'USD' else 1)
    refs = ' '.join(sorted((p['ref'] for p in ps), key=lambda r: (r.rstrip('0123456789'), int(r[len(r.rstrip('0123456789')):] or 0))))
    fp = ps[0].get('footprint', '').split(':')[-1] if ps else ''
    vals = {p['comment'] for p in ps}
    rows.append([refs, d, vals.pop() if len(vals) == 1 else '', fp, len(ps) or 1, oq, seller, pn, mpn, stock,
                 f'{unit:.4f}', cur, f'{line:.2f}', f'{aud:.2f}', link, note])
    if k != 'BAT':
        lo[seller] += aud; hi[seller] += aud
    if seller == 'LCSC':
        cart.append([oq, mpn, pn, d])
with open(os.path.join(ROOT, 'bom.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f)
    w.writerow(['References', 'Description', 'Value', 'Footprint', 'Qty per board', 'Order qty', 'Seller',
                'Seller part no.', 'MPN', 'Stock 2026-12-21', 'Unit price', 'Currency', 'Line total',
                'Line total A$', 'Link', 'Note'])
    w.writerows(rows)
with open(os.path.join(ROOT, 'lcsc-cart.csv'), 'w', newline='', encoding='utf-8') as f:
    w = csv.writer(f); w.writerow(['Quantity', 'Manufacture Part Number', 'LCSC Part Number', 'Description']); w.writerows(cart)
parts = sum(lo.values())
BATAUD = (6.53 + 5.49) * USD_TO_AUD   # cell plus postage
ship = [sum(v[0] for v in SHIPPING_AUD.values()), sum(v[1] for v in SHIPPING_AUD.values())]
print('parts and boards by seller (A$):', {k: round(v, 2) for k, v in lo.items()})
print(f'parts and boards A${parts:.2f}; shipping A${ship[0]}-{ship[1]} (est.); total A${parts + ship[0]:.0f}-{parts + ship[1]:.0f}'
      f' without the 500 mAh cell, A${parts + ship[0] + BATAUD:.0f}-{parts + ship[1] + BATAUD:.0f} with it')
