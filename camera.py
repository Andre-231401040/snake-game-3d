# camera.py
# Simple look-at camera + projection.

import math
from config import WIDTH, HEIGHT
from utils import vec_sub, norm, dot, cross

class Camera:
    def __init__(self, pos=(0,3,-6), target=(0,0,0), fov=60):
        self.pos = pos
        self.target = target
        self.fov = math.radians(fov)
        self.aspect = WIDTH / HEIGHT
        self._update_basis()

    def _update_basis(self):
        forward = norm(vec_sub(self.target, self.pos))
        world_up = (0,1,0)
        right = norm(cross(world_up, forward))
        up = cross(forward, right)
        self.forward, self.right, self.up = forward, right, up

    def look_at(self, pos, target):
        self.pos, self.target = pos, target
        self._update_basis()

    def project_point(self, p):
        v = vec_sub(p, self.pos)
        x_cam = dot(v, self.right)
        y_cam = dot(v, self.up)
        z_cam = dot(v, self.forward)
        if z_cam <= 1e-5:
            return None
        
        f = 1.0 / math.tan(self.fov / 2)
        ndc_x = (x_cam * f) / (z_cam * self.aspect)
        ndc_y = (y_cam * f) / z_cam
        sx = int((ndc_x * 0.5 + 0.5) * WIDTH)
        sy = int((1 - (ndc_y * 0.5 + 0.5)) * HEIGHT)
        return (sx, sy, z_cam)