import math
import sys
sys.path.insert(0, 'MakeTeardrop')
from geometry import flip_angle, rotate_direction, tangent_points

for r, h in [(1.7, 1.7 * math.sqrt(2)), (1.7, 1.9)]:
    points = tangent_points(0, 0, r, h, 0, 1)
    for x, y in points:
        assert math.isclose(x*x + y*y, r*r, rel_tol=1e-12)
        assert abs(x*(-x) + y*(h-y)) < 1e-12
    assert math.isclose(points[0][1], r*r/h, rel_tol=1e-12)
assert math.isclose(1.7 * math.sqrt(2), 2.404163056, rel_tol=1e-9)
for degrees in (0, 45, 180, 270, -45, 765):
    angle = math.radians(degrees)
    opposite = flip_angle(angle)
    assert math.isclose(math.cos(opposite), -math.cos(angle), abs_tol=1e-12)
    assert math.isclose(math.sin(opposite), -math.sin(angle), abs_tol=1e-12)
    assert math.isclose(math.cos(flip_angle(opposite)), math.cos(angle), abs_tol=1e-12)
assert math.isclose(math.degrees(flip_angle(0)), 180)
for degrees in (0, 45, 90, 180, 270, 360, -45, -90, 765):
    dx, dy = rotate_direction(0, 1, math.radians(degrees))
    assert math.isclose(dx, -math.sin(math.radians(degrees)), abs_tol=1e-12)
    assert math.isclose(dy, math.cos(math.radians(degrees)), abs_tol=1e-12)
    for x, y in tangent_points(0, 0, 1.7, 1.9, dx, dy):
        assert math.isclose(x*x + y*y, 1.7**2, rel_tol=1e-12)
        assert abs(x*(1.9*dx-x) + y*(1.9*dy-y)) < 1e-12
for h in [0, 1.7, -1]:
    try:
        tangent_points(0, 0, 1.7, h, 0, 1)
        raise AssertionError('invalid height accepted')
    except ValueError:
        pass
print('Geometry checks passed')
