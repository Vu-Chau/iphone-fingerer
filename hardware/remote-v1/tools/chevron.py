"""Chevron touch-slider segment: four of these nest into a strip of up-arrows."""
W2, H2, D = 2.3, 2.85, 1.2   # half width, half height at the sides, chevron depth
PITCH = 5.0                  # segment pitch along the strip (0.5 mm copper gap)
def pad_pts():
    return [(-W2, -H2 + D), (0, -H2), (W2, -H2 + D), (W2, H2), (0, H2 - D), (-W2, H2)]
def crt_pts(e=0.2):
    return [(-W2 - .2, -H2 + D - e), (0, -H2 - e), (W2 + .2, -H2 + D - e),
            (W2 + .2, H2 + e), (0, H2 - D + e), (-W2 - .2, H2 + e)]
def xy(pts): return ' '.join(f'(xy {x:g} {y:g})' for x, y in pts)
def body(uid=lambda: ''):
    """Footprint children shared by the library file and the board copy."""
    return f'''(descr "Chevron segment of a 4-segment capacitive touch slider, 5 mm pitch, covered by solder mask")
	(tags "touch slider capacitive chevron")
	(attr smd exclude_from_pos_files exclude_from_bom)
	(fp_poly (pts {xy(crt_pts())}) (stroke (width 0.05) (type solid)) (fill no) (layer "F.CrtYd"){uid()})
	(fp_poly (pts {xy(pad_pts())}) (stroke (width 0.1) (type solid)) (fill no) (layer "F.Fab"){uid()})
	(pad "1" smd custom (at 0 0) (size 0.5 0.5) (layers "F.Cu"){{NET}}
		(options (clearance outline) (anchor circle))
		(primitives (gr_poly (pts {xy(pad_pts())}) (width 0) (fill yes)))
	{uid()})'''
if __name__ == '__main__':
    import sys
    src = f'''(footprint "TouchSlider_Chevron_Segment"
	(version 20260206)
	(generator "swiper-tools")
	(layer "F.Cu")
	(property "Reference" "TS**" (at 0 -4 0) (layer "F.SilkS") (hide yes) (effects (font (size 1 1) (thickness 0.15))))
	(property "Value" "TouchSlider_Chevron_Segment" (at 0 4 0) (layer "F.Fab") (effects (font (size 1 1) (thickness 0.15))))
	{body().replace('{NET}', '')}
)
'''
    open(sys.argv[1], 'w', encoding='utf-8', newline='\n').write(src)
