"""Pure geometry helpers. Coordinates and lengths can use any consistent unit."""
import math


def flip_angle(angle):
    """Return the opposite direction in the range [0, 2π)."""
    return (angle + math.pi) % (2 * math.pi)


def rotate_direction(dx, dy, angle):
    """Rotate counterclockwise in sketch coordinates, with angle in radians."""
    c, s = math.cos(angle), math.sin(angle)
    return dx * c - dy * s, dx * s + dy * c


def tangent_points(cx, cy, radius, height, dx, dy):
    if radius <= 0 or height <= radius:
        raise ValueError('Peak height must be greater than the circle radius.')
    norm = math.hypot(dx, dy)
    if norm == 0:
        raise ValueError('Peak direction must be nonzero.')
    dx, dy = dx / norm, dy / norm
    along = radius * radius / height
    side = radius * math.sqrt((height - radius) * (height + radius)) / height
    return ((cx + along * dx - side * dy, cy + along * dy + side * dx),
            (cx + along * dx + side * dy, cy + along * dy - side * dx))
